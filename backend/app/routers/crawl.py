from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.orm import Session
from app.database import get_db
from app.services.crawler import fetch_page_text, search_usc_site
from app.services.pdf_parser import split_into_chunks
from app.services.vector_store import add_chunks

router = APIRouter(prefix="/api/crawl")

class CrawlReq(BaseModel):
    url: str
    domain_tag: str = "网页采集"

class CrawlSearchReq(BaseModel):
    question: str
    limit: int = 3

@router.post("/url")
def crawl_url(req: CrawlReq, db: Session = Depends(get_db)):
    data = fetch_page_text(req.url)
    if "error" in data:
        return data
    pages = [{"page": 1, "text": data["text"]}]
    chunks = split_into_chunks(pages)

    result = db.execute(text("""
        INSERT INTO documents (filename, file_path, file_size, domain_tag, source_type, source_url, parse_status, chunk_count)
        VALUES (:fn, :fp, :fs, :dt, 'crawl', :url, 'done', :cc)
    """), {
        "fn": req.url.split("/")[-1] or "webpage",
        "fp": req.url,
        "fs": len(data["text"]),
        "dt": req.domain_tag,
        "url": req.url,
        "cc": len(chunks)
    })
    db.commit()
    doc_id = result.lastrowid

    chroma_ids = add_chunks(chunks, doc_id, req.url)
    for c, cid in zip(chunks, chroma_ids):
        db.execute(text("""
            INSERT INTO document_chunks (doc_id, chunk_index, page_no, content, chroma_id)
            VALUES (:d, :i, :p, :c, :cid)
        """), {"d": doc_id, "i": c["chunk_index"], "p": c["page"], "c": c["content"], "cid": cid})
    db.commit()
    return {"doc_id": doc_id, "url": req.url, "chunks": len(chunks)}

@router.post("/search")
def crawl_by_question(req: CrawlSearchReq, db: Session = Depends(get_db)):
    """根据用户问题，自动搜索南华大学官网公开通知页并抓取入库"""
    urls = search_usc_site(req.question, limit=req.limit)
    if not urls:
        return {"crawled": 0, "urls": [], "message": "未找到匹配的公开网页"}

    crawled = []
    for url in urls:
        data = fetch_page_text(url)
        if "error" in data or len(data.get("text", "")) < 50:
            continue

        # 防重复：按 source_url 查
        exists = db.execute(text("SELECT id FROM documents WHERE source_url=:u"), {"u": url}).fetchone()
        if exists:
            crawled.append({"url": url, "status": "exists", "doc_id": exists[0]})
            continue

        chunks = split_into_chunks([{"page": 1, "text": data["text"]}])
        if not chunks:
            continue

        filename = url.rstrip("/").split("/")[-1] or "webpage.htm"
        result = db.execute(text("""
            INSERT INTO documents (filename, file_path, file_size, domain_tag, source_type, source_url, parse_status, chunk_count)
            VALUES (:fn, :fp, :fs, '自动爬取', 'crawl', :url, 'done', :cc)
        """), {"fn": filename, "fp": url, "fs": len(data["text"]), "url": url, "cc": len(chunks)})
        db.commit()
        doc_id = result.lastrowid

        chroma_ids = add_chunks(chunks, doc_id, filename)
        for c, cid in zip(chunks, chroma_ids):
            db.execute(text("""
                INSERT INTO document_chunks (doc_id, chunk_index, page_no, content, chroma_id)
                VALUES (:d, :i, :p, :c, :cid)
            """), {"d": doc_id, "i": c["chunk_index"], "p": c["page"], "c": c["content"], "cid": cid})
        db.commit()

        crawled.append({"url": url, "status": "crawled", "doc_id": doc_id, "chunks": len(chunks)})

    return {"crawled": len([c for c in crawled if c["status"] == "crawled"]), "urls": crawled}