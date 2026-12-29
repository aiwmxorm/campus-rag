import pymysql
import chromadb
import uuid

# 连本地 MySQL 读分块
conn = pymysql.connect(
    host="127.0.0.1", port=3307, user="root",
    password="root123", database="campus_rag", charset="utf8mb4"
)
cursor = conn.cursor()

# 嵌入式 Chroma
client = chromadb.PersistentClient(path="./chroma_data")
collection = client.get_or_create_collection(name="campus_docs")

# 若已有数据，先清空，防止重复
existing = collection.get()
if existing and existing.get("ids"):
    collection.delete(ids=existing["ids"])

cursor.execute("""
    SELECT c.chunk_index, c.page_no, c.content, c.chroma_id, d.id, d.filename
    FROM document_chunks c
    JOIN documents d ON c.doc_id = d.id
    ORDER BY c.id ASC
""")
rows = cursor.fetchall()
print("本地分块总数:", len(rows))

BATCH = 100
for i in range(0, len(rows), BATCH):
    batch = rows[i:i + BATCH]
    ids = []
    documents = []
    metadatas = []
    for chunk_index, page_no, content, chroma_id, doc_id, filename in batch:
        ids.append(chroma_id or str(uuid.uuid4()))
        documents.append(content)
        metadatas.append({
            "doc_id": int(doc_id),
            "page": int(page_no),
            "filename": str(filename),
            "chunk_index": int(chunk_index),
        })
    collection.add(ids=ids, documents=documents, metadatas=metadatas)
    print(f"已写入 {min(i + BATCH, len(rows))}/{len(rows)}")

print("chroma count =", collection.count())

cursor.close()
conn.close()