import os
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "mysql+pymysql://root:root123@127.0.0.1:3307/campus_rag?charset=utf8mb4"
)

connect_args = {}
if "rlwy.net" in DATABASE_URL:
    connect_args = {"ssl": {"ssl_mode": "DISABLED"}, "allow_public_key_retrieval": True}

engine = create_engine(DATABASE_URL, pool_pre_ping=True, connect_args=connect_args)
SessionLocal = sessionmaker(bind=engine, autoflush=False)
Base = declarative_base()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()