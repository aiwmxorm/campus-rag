import re
import httpx
import pymysql
from bs4 import BeautifulSoup
from urllib.parse import urljoin
from app.services.crawler import fetch_page_text
from app.services.pdf_parser import split_into_chunks
from app.services.vector_store import add_chunks

# 你截图里的学工部通知公告入口
LIST_URLS = [
    "https://xgb.usc.edu.cn/ssgl/tzgg.htm",
]

# 你截图里左下角那一条具体通知（也可以手动加更多）
DIRECT_URLS = [
    "https://xgb.usc.edu.cn/info/1019/5650.htm",
]

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120.0.0.0 Safari/537.36"
}

def collect_detail_urls(list_url: str, limit=5):
    """从列表页提取前 limit 条详情页链接"""
    try:
        resp = httpx.get(list_url, timeout=15, follow_redirects=True, headers=HEADERS)
        resp.raise_for_status()
        resp.encoding = resp.charset_encoding or "utf-8"
        soup = BeautifulSoup(resp.text, "html.parser")
        links = []
        for a in soup.find_all("a", href=True):
            href = a["href"]
            if "/info/" in href and href.endswith(".htm"):
                full = urljoin(list_url, href)
                if full not in links:
                    links.append(full)
            if len(links) >= limit:
                break
        return links
    except Exception as e:
        print(f"[列表抓取失败] {list_url}: {e}")
        return []

def save_to_db_and_chroma(url: str, tag: str = "学工通知"):
    data = fetch_page_text(url)
    if "error" in data:
        print(f"[失败] {url} -> {data['error']}")
        return
    text = data["text"]
    if len(text) < 50:
        print(f"[跳过] 正文太短: {url}")
        return

    pages = [{"page": 1, "text": text}]
    chunks = split_into_chunks(pages, chunk_size=400, overlap=80)
    if not chunks:
        print(f"[跳过] 无分块: {url}")
        return

    conn = pymysql.connect(
        host="127.0.0.1", port=3307, user="root",
        password="root123", database="campus_rag", charset="utf8mb4"
    )
    cursor = conn.cursor()

    # 防重复：按 source_url 查是否已入库
    cursor.execute("SELECT id FROM documents WHERE source_url=%s", (url,))
    if cursor.fetchone():
        print(f"[跳过] 已抓取过: {url}")
        cursor.close()
        conn.close()
        return

    filename = url.rstrip("/").split("/")[-1] or "webpage.htm"
    cursor.execute("""
        INSERT INTO documents (filename, file_path, file_size, domain_tag, source_type, source_url, parse_status, chunk_count)
        VALUES (%s, %s, %s, %s, 'crawl', %s, 'done', %s)
    """, (filename, url, len(text), tag, url, len(chunks)))
    conn.commit()
    doc_id = cursor.lastrowid

    chroma_ids = add_chunks(chunks, doc_id, filename)
    for c, cid in zip(chunks, chroma_ids):
        cursor.execute("""
            INSERT INTO document_chunks (doc_id, chunk_index, page_no, content, chroma_id)
            VALUES (%s, %s, %s, %s, %s)
        """, (doc_id, c["chunk_index"], c["page"], c["content"], cid))
    conn.commit()

    cursor.close()
    conn.close()
    print(f"[完成] {url} -> doc_id={doc_id}, chunks={len(chunks)}, tag={tag}")

def main():
    detail_urls = list(DIRECT_URLS)
    for list_url in LIST_URLS:
        found = collect_detail_urls(list_url, limit=5)
        print(f"[列表] {list_url} 找到 {len(found)} 条详情")
        detail_urls.extend(found)

    # 去重
    detail_urls = list(dict.fromkeys(detail_urls))
    print(f"共准备抓取 {len(detail_urls)} 个页面")

    for url in detail_urls:
        save_to_db_and_chroma(url, tag="学工通知")

    print("网页爬虫采集全部完成")

if __name__ == "__main__":
    main()