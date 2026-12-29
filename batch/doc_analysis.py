import json
import jieba
import pandas as pd
from sqlalchemy import create_engine
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.cluster import KMeans

engine = create_engine("mysql+pymysql://root:root123@127.0.0.1:3307/campus_rag?charset=utf8mb4")

STOP = set("的了是在和与及或什么怎么如何请问南华大学应当根据第一章第一条本办法规定进行可以或者以及相关")

def cut_text(text):
    words = jieba.lcut(str(text))
    return " ".join([w for w in words if len(w) >= 2 and w not in STOP])

def run():
    df = pd.read_sql("SELECT content FROM document_chunks", engine)
    if len(df) < 2:
        print("chunks不足")
        return

    n_clusters = min(6, len(df))
    corpus = [cut_text(t) for t in df["content"]]

    vectorizer = TfidfVectorizer(max_features=2000, token_pattern=r"(?u)\b\w+\b")
    X = vectorizer.fit_transform(corpus)

    kmeans = KMeans(n_clusters=n_clusters, random_state=42, n_init=10)
    labels = kmeans.fit_predict(X)

    terms = vectorizer.get_feature_names_out()
    topics = {}
    for i in range(n_clusters):
        center = kmeans.cluster_centers_[i]
        top_idx = center.argsort()[-10:][::-1]
        topics[str(i)] = [terms[j] for j in top_idx]

    result = {
        "topics": topics,
        "cluster_counts": {str(k): int(v) for k, v in pd.Series(labels).value_counts().to_dict().items()},
        "total_chunks": int(len(df))
    }
    pd.DataFrame([{
        "job_type": "doc_topics",
        "result_json": json.dumps(result, ensure_ascii=False)
    }]).to_sql("analytics_results", engine, if_exists="append", index=False)
    print("文档聚类完成，主题数:", n_clusters)

if __name__ == "__main__":
    run()