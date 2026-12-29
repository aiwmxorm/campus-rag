import httpx
from bs4 import BeautifulSoup
from urllib.robotparser import RobotFileParser
from urllib.parse import urlparse, urljoin
import re

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
}

ALLOWED_DOMAINS = ["usc.edu.cn", "xgb.usc.edu.cn", "jwc.usc.edu.cn", "www.usc.edu.cn"]

def is_allowed(url: str):
    try:
        parsed = urlparse(url)
        robots_url = f"{parsed.scheme}://{parsed.netloc}/robots.txt"
        rp = RobotFileParser()
        rp.set_url(robots_url)
        rp.read()
        return rp.can_fetch("*", url)
    except Exception:
        return True

def _decode(resp):
    raw = resp.content
    for enc in ["utf-8", "gbk", "gb2312", "gb18030"]:
        try:
            html = raw.decode(enc)
            if "南华大学" in html or "通知" in html or "学生" in html:
                return html
        except Exception:
            continue
    return raw.decode("utf-8", errors="ignore")

def fetch_page_text(url: str):
    if not is_allowed(url):
        return {"error": "robots.txt 不允许抓取该页面"}
    try:
        resp = httpx.get(url, timeout=15, follow_redirects=True, headers=HEADERS)
        resp.raise_for_status()
        html = _decode(resp)
        soup = BeautifulSoup(html, "html.parser")
        for tag in soup(["script", "style"]):
            tag.decompose()

        candidates = [
            soup.find("div", id="vsb_content"),
            soup.find("div", class_="v_news_content"),
            soup.find("div", class_=lambda c: c and "content" in c.lower()),
            soup.find("div", class_=lambda c: c and "article" in c.lower()),
            soup.find("article"),
            soup.find("td", class_=lambda c: c and "content" in c.lower()),
        ]
        node = next((n for n in candidates if n and len(n.get_text(strip=True)) > 50), None)
        if node is None:
            divs = soup.find_all(["div", "td", "article"])
            node = max(divs, key=lambda d: len(d.get_text(strip=True)), default=soup.body or soup)

        text = node.get_text(separator="\n", strip=True)
        lines = [line.strip() for line in text.splitlines() if line.strip()]
        return {"url": url, "text": "\n".join(lines)}
    except Exception as e:
        return {"error": str(e)}

def _same_school(url: str):
    host = urlparse(url).netloc.lower()
    return any(d in host for d in ALLOWED_DOMAINS)

def extract_links_from_list(list_url: str, keyword: str = "", limit: int = 5):
    try:
        resp = httpx.get(list_url, timeout=15, follow_redirects=True, headers=HEADERS)
        resp.raise_for_status()
        html = _decode(resp)
        soup = BeautifulSoup(html, "html.parser")
        links = []
        for a in soup.find_all("a", href=True):
            href = a["href"]
            title = a.get_text(strip=True)
            full = urljoin(list_url, href)
            if not _same_school(full):
                continue
            if "/info/" in href and href.endswith(".htm"):
                if keyword and keyword not in title:
                    continue
                if full not in links:
                    links.append(full)
            if len(links) >= limit:
                break
        return links
    except Exception as e:
        print("extract_links error:", e)
        return []

def deep_search_usc(question: str, limit: int = 3, max_pages: int = 30):
    """
    从南华大学官网首页出发，自动一层层收集校内导航链接，
    找到与问题关键词相关的栏目/详情页，再抓正文。
    限制 max_pages，防止爬全站。
    """
    stop = set("的了是在和与及或什么怎么如何请问南华大学？?，。！!、")
    words = [ch for ch in question if '\u4e00' <= ch <= '\u9fff' and ch not in stop]
    keyword = "".join(words[:2]) if len(words) >= 2 else (words[0] if words else "")
    print(f"[deep_search] keyword={keyword}")

    seeds = [
        "https://www.usc.edu.cn/",
        "https://xgb.usc.edu.cn/",
        "https://jwc.usc.edu.cn/",
    ]

    visited = set()
    queue = list(seeds)
    found_details = []

    while queue and len(visited) < max_pages:
        url = queue.pop(0)
        if url in visited:
            continue
        visited.add(url)

        try:
            resp = httpx.get(url, timeout=12, follow_redirects=True, headers=HEADERS)
            resp.raise_for_status()
            html = _decode(resp)
            soup = BeautifulSoup(html, "html.parser")
            for a in soup.find_all("a", href=True):
                href = a["href"]
                title = a.get_text(strip=True)
                full = urljoin(url, href)
                if not _same_school(full):
                    continue

                # 详情页或含关键词的栏目页直接收集
                if ("/info/" in full or "/tzgg" in full or "/ssgl" in full) and keyword and keyword in title:
                    if full not in found_details:
                        found_details.append(full)

                # 把校内栏目页加入队列（排除图片/附件/外链）
                if any(full.endswith(ext) for ext in [".pdf", ".doc", ".docx", ".xls", ".jpg", ".png", ".zip"]):
                    continue
                if full not in visited and len(queue) < max_pages * 2:
                    if keyword and keyword in title:
                        found_details.append(full)
                    queue.append(full)

                if len(found_details) >= limit:
                    break
            if len(found_details) >= limit:
                break
        except Exception as e:
            print("deep_search fetch error:", url, e)
            continue

    # 去重并裁剪
    return list(dict.fromkeys(found_details))[:limit]

def search_usc_site(question: str, limit: int = 3):
    """兼容原接口：先用固定列表，再深度首页搜索"""
    found = []
    for u in ["https://xgb.usc.edu.cn/ssgl/tzgg.htm", "https://jwc.usc.edu.cn/tzgg.htm"]:
        found.extend(extract_links_from_list(u, keyword="", limit=2))

    deep = deep_search_usc(question, limit=limit)
    found.extend(deep)
    return list(dict.fromkeys(found))[:limit]