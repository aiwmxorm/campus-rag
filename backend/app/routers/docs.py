import os
import uuid
from fastapi import APIRouter, UploadFile, File, Form, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session
from app.database import get_db
from app.services.pdf_parser import parse_document, split_into_chunks
from app.services.vector_store import add_chunks, search, delete_by_doc

router = APIRouter(prefix="/api/docs")
UPLOAD_DIR = "uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)

@router.post("/upload")
async def upload_pdf(
    file: UploadFile = File(...),
    domain_tag: str = Form("通用"),
    db: Session = Depends(get_db)
):
    file_id = str(uuid.uuid4())
    file_path = os.path.join(UPLOAD_DIR, f"{file_id}_{file.filename}")
    content = await file.read()
    with open(file_path, "wb") as f:
        f.write(content)

    pages = parse_document(file_path)
    chunks = split_into_chunks(pages)

    result = db.execute(text("""
        INSERT INTO documents (filename, file_path, file_size, domain_tag, source_type, parse_status, chunk_count)
        VALUES (:fn, :fp, :fs, :dt, 'upload', 'done', :cc)
    """), {"fn": file.filename, "fp": file_path, "fs": len(content), "dt": domain_tag, "cc": len(chunks)})
    db.commit()
    doc_id = result.lastrowid

    chroma_ids = add_chunks(chunks, doc_id, file.filename)

    for c, cid in zip(chunks, chroma_ids):
        db.execute(text("""
            INSERT INTO document_chunks (doc_id, chunk_index, page_no, content, chroma_id)
            VALUES (:d, :i, :p, :c, :cid)
        """), {"d": doc_id, "i": c["chunk_index"], "p": c["page"], "c": c["content"], "cid": cid})
    db.commit()

    return {"doc_id": doc_id, "filename": file.filename, "pages": len(pages), "chunks": len(chunks)}

@router.get("/list")
def list_docs(db: Session = Depends(get_db)):
    rows = db.execute(text("""
        SELECT id, filename, file_size, domain_tag, source_type, parse_status, chunk_count, created_at
        FROM documents ORDER BY id DESC
    """)).fetchall()
    return [dict(r._mapping) for r in rows]

@router.get("/search")
def search_docs(q: str):
    return search(q)

@router.delete("/{doc_id}")
def delete_doc(doc_id: int, db: Session = Depends(get_db)):
    delete_by_doc(doc_id)
    db.execute(text("DELETE FROM document_chunks WHERE doc_id=:d"), {"d": doc_id})
    db.execute(text("DELETE FROM documents WHERE id=:d"), {"d": doc_id})
    db.commit()
    return {"deleted": doc_id}