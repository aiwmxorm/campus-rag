from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.routers import docs, chat, analytics, auth, crawl

app = FastAPI(title="校园教务智能问答系统")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(docs.router)
app.include_router(chat.router)
app.include_router(analytics.router)
app.include_router(auth.router)
app.include_router(crawl.router)

@app.get("/api/health")
def health():
    return {"status": "ok"}