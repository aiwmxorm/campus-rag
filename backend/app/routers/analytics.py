import json
import subprocess
import sys
from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session
from app.database import get_db

router = APIRouter(prefix="/api/analytics")

@router.get("/latest")
def latest(db: Session = Depends(get_db)):
    rows = db.execute(text("""
        SELECT job_type, result_json, run_at FROM analytics_results
        WHERE id IN (SELECT MAX(id) FROM analytics_results GROUP BY job_type)
    """)).fetchall()
    result = {}
    for r in rows:
        data = json.loads(r[1])
        data["_run_at"] = str(r[2])
        result.update(data)
    return result

@router.post("/run")
def run_batch():
    root = "D:/web-homework/campus-doc-rag"
    subprocess.Popen([sys.executable, f"{root}/batch/doc_analysis.py"])
    subprocess.Popen([sys.executable, f"{root}/batch/qa_analysis.py"])
    return {"status": "batch triggered"}