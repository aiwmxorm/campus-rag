import json
import pandas as pd
from sqlalchemy import create_engine

engine = create_engine("mysql+pymysql://root:root123@127.0.0.1:3307/campus_rag?charset=utf8mb4")

def run():
    df = pd.read_sql("SELECT * FROM qa_logs", engine)
    if df.empty:
        print("无问答日志")
        return

    df["created_at"] = pd.to_datetime(df["created_at"])
    trend = df.groupby(df["created_at"].dt.date).size().astype(int).to_dict()
    trend = {str(k): int(v) for k, v in trend.items()}

    low_recall = df[df["low_recall"] == 1]["question"].tolist() if "low_recall" in df else []
    total = len(df)
    cited = 0
    for c in df["citations"]:
        try:
            if c and len(json.loads(c)) > 0:
                cited += 1
        except Exception:
            pass

    result = {
        "total_questions": int(total),
        "avg_latency_ms": float(df["latency_ms"].mean()),
        "low_recall_count": int(df["low_recall"].sum()) if "low_recall" in df else 0,
        "low_recall_questions": low_recall,
        "citation_hit_rate": round(cited / total, 4) if total else 0,
        "daily_trend": trend,
    }
    pd.DataFrame([{"job_type": "qa_analysis", "result_json": json.dumps(result, ensure_ascii=False)}]).to_sql(
        "analytics_results", engine, if_exists="append", index=False
    )
    print("问答分析完成")

if __name__ == "__main__":
    run()