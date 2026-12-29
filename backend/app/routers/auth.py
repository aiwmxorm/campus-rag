from datetime import datetime, timedelta
from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.orm import Session
from jose import jwt
from app.database import get_db

router = APIRouter(prefix="/api/auth")
SECRET = "campus-rag-secret"

class LoginReq(BaseModel):
    username: str
    password: str

@router.post("/login")
def login(req: LoginReq, db: Session = Depends(get_db)):
    row = db.execute(
        text("SELECT id, role FROM users WHERE username=:u AND password_hash=:p"),
        {"u": req.username, "p": req.password}
    ).fetchone()
    if not row:
        return {"error": "用户名或密码错误"}
    token = jwt.encode(
        {"sub": str(row[0]), "role": row[1], "exp": datetime.utcnow() + timedelta(hours=24)},
        SECRET, algorithm="HS256"
    )
    return {"token": token, "role": row[1], "user_id": row[0]}