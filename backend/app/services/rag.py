import os
import pymysql
from openai import OpenAI
from app.services.vector_store import search

client = OpenAI(
    api_key=os.getenv("DEEPSEEK_API_KEY"),
    base_url="https://api.deepseek.com/v1"
)

DISTANCE_THRESHOLD = 0.65

KEYWORD_DOC_MAP = {
    "转专业": "学籍转专业",
    "学位": "学位",
    "学业分段": "学业管理",
    "教学差错": "教学质量",
    "学生手册": "学生手册",
}

STOPWORDS = set("的了是在和与及或什么怎么如何请问一下南华大学？?，。！!、")

# 业务关键词：问题里出现这些词时，召回片段必须也包含，否则判低召回并自动爬
BIZ_WORDS = [
    "电话", "联系", "地址", "军训", "新生", "食堂",
    "宿舍", "奖助", "奖学金", "转专业", "学位", "考试"
]

def keyword_fallback(question: str):
    try:
        conn = pymysql.connect(
            host="127.0.0.1", port=3307, user="root",
            password="root123", database="campus_rag", charset="utf8mb4"
        )
        cursor = conn.cursor()
        matched_tags = []
        for kw, tag in KEYWORD_DOC_MAP.items():
            if kw in question:
                matched_tags.append(tag)

        if not matched_tags:
            cursor.close()
            conn.close()
            return [], []

        placeholders = ",".join(["%s"] * len(matched_tags))
        sql = f"""
            SELECT c.content, c.page_no, d.filename
            FROM document_chunks c
            JOIN documents d ON c.doc_id = d.id
            WHERE d.domain_tag IN ({placeholders})
            ORDER BY c.id ASC
            LIMIT 5
        """
        cursor.execute(sql, matched_tags)
        rows = cursor.fetchall()
        cursor.close()
        conn.close()

        docs, metas = [], []
        for content, page_no, filename in rows:
            docs.append(content)
            metas.append({
                "filename": filename,
                "page": int(page_no),
                "doc_id": 0,
                "chunk_index": 0,
            })
        return docs, metas
    except Exception as e:
        print("keyword_fallback error:", e)
        return [], []

def is_relevant(question: str, chunk: str):
    q_terms = [ch for ch in set(question) if ch not in STOPWORDS and '\u4e00' <= ch <= '\u9fff']
    if not q_terms:
        return False

    # 业务词强校验：问题含“电话/军训/食堂...”但片段完全不含该词 -> 不相关
    for w in BIZ_WORDS:
        if w in question and w not in chunk:
            return False

    hit = sum(1 for ch in q_terms if ch in chunk)
    return hit >= 2 or (hit / max(len(q_terms), 1)) >= 0.25

def auto_crawl_and_retry(question: str, top_k: int = 8):
    """低召回时自动去南华大学官网搜索并爬取，再重新检索"""
    try:
        from app.database import SessionLocal
        from app.routers.crawl import crawl_by_question, CrawlSearchReq

        db = SessionLocal()
        try:
            res = crawl_by_question(CrawlSearchReq(question=question, limit=3), db)
        finally:
            db.close()

        crawled_count = res.get("crawled", 0)
        print(f"[auto_crawl] question={question[:20]}... crawled={crawled_count}")

        if crawled_count > 0:
            results2 = search(question, top_k)
            docs2 = list(results2["documents"][0]) if results2.get("documents") else []
            metas2 = list(results2["metadatas"][0]) if results2.get("metadatas") else []
            dists2 = list(results2["distances"][0]) if results2.get("distances") else []

            items2 = []
            for d, m, dist in zip(docs2, metas2, dists2):
                dist = float(dist)
                if not is_relevant(question, d):
                    continue
                hit = sum(1 for w in set(question) if w.strip() and w in d)
                score = dist - hit * 0.04
                items2.append((score, dist, d, m))

            items2.sort(key=lambda x: x[0])
            return [(d, m) for score, dist, d, m in items2 if dist <= 1.0]
    except Exception as e:
        print("auto_crawl_and_retry error:", e)

    return []

def answer_question(question: str, top_k=8):
    # 1. 向量检索
    results = search(question, top_k)
    docs = list(results["documents"][0]) if results.get("documents") else []
    metas = list(results["metadatas"][0]) if results.get("metadatas") else []
    dists = list(results["distances"][0]) if results.get("distances") else []

    items = []
    for d, m, dist in zip(docs, metas, dists):
        dist = float(dist)
        if not is_relevant(question, d):
            continue
        hit = sum(1 for w in set(question) if w.strip() and w in d)
        score = dist - hit * 0.04
        items.append((score, dist, d, m))

    items.sort(key=lambda x: x[0])
    relevant = [(d, m) for score, dist, d, m in items if dist <= DISTANCE_THRESHOLD]

    # 2. 关键词兜底（保证指定领域必命中）
    kw_docs, kw_metas = keyword_fallback(question)
    if kw_docs:
        relevant = [(d, m) for d, m in zip(kw_docs, kw_metas)] + relevant

    # 3. 仍然没有召回 -> 自动去官网爬取并重试
    if not relevant:
        relevant = auto_crawl_and_retry(question, top_k)

    # 4. 最终低召回
    if not relevant:
        return {
            "answer": f"知识库和学校官网公开页面中暂未找到与“{question}”相关的内容。建议换一个教务类关键词（如转专业、学位、奖学金、学业分段）提问。",
            "citations": [],
            "low_recall": True
        }

    # 5. 去重
    seen = set()
    clean_rel = []
    for d, m in relevant:
        key = (m.get("filename"), m.get("page"), str(d)[:30])
        if key not in seen:
            seen.add(key)
            clean_rel.append((d, m))

    context = "\n\n".join([
        f"[来源：{m['filename']} 第{m['page']}页]\n{d}"
        for d, m in clean_rel[:6]
    ])

    messages = [
        {
            "role": "system",
            "content": "你是南华大学校园教务助手。只根据提供的资料回答，回答简洁准确。如果资料里没有答案，明确说明资料中没有相关内容，不要编造。回答末尾用 [1][2] 标注引用来源。"
        },
        {"role": "user", "content": f"资料：\n{context}\n\n问题：{question}"}
    ]

    resp = client.chat.completions.create(
        model="deepseek-chat",
        messages=messages,
        temperature=0.2
    )
    answer = resp.choices[0].message.content
    citations = [{"filename": m["filename"], "page": m["page"]} for _, m in clean_rel[:6]]
    return {"answer": answer, "citations": citations, "low_recall": False}