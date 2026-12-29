import json
import time
from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.orm import Session
from app.database import get_db
from app.services.rag import answer_question

router = APIRouter(prefix="/api/chat")

class QuestionRequest(BaseModel):
    question: str
    user_id: int = 1

@router.post("/ask")
def ask(req: QuestionRequest, db: Session = Depends(get_db)):
    start = time.time()
    result = answer_question(req.question)
    latency = int((time.time() - start) * 1000)

    db.execute(text("""
        INSERT INTO qa_logs (user_id, question, answer, citations, latency_ms, low_recall)
        VALUES (:u, :q, :a, :c, :l, :lr)
    """), {
        "u": req.user_id,
        "q": req.question,
        "a": result["answer"],
        "c": json.dumps(result["citations"], ensure_ascii=False),
        "l": latency,
        "lr": result["low_recall"]
    })
    db.commit()
    result["latency_ms"] = latency
    return result

@router.get("/history")
def history(user_id: int = 1, db: Session = Depends(get_db)):
    rows = db.execute(text("""
        SELECT id, question, answer, citations, latency_ms, low_recall, created_at
        FROM qa_logs WHERE user_id=:u ORDER BY id DESC LIMIT 50
    """), {"u": user_id}).fetchall()
    return [dict(r._mapping) for r in rows]