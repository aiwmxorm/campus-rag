import os
import uuid
import chromadb

BASE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
CHROMA_PATH = os.path.join(BASE, "chroma_data")

client = chromadb.PersistentClient(path=CHROMA_PATH)

def get_collection():
    return client.get_or_create_collection(name="campus_docs")

def add_chunks(chunks, doc_id, filename):
    if not chunks:
        return []
    collection = get_collection()
    ids = [str(uuid.uuid4()) for _ in chunks]
    documents = [c["content"] for c in chunks]
    metadatas = [
        {"doc_id": int(doc_id), "page": int(c["page"]), "filename": str(filename), "chunk_index": int(c["chunk_index"])}
        for c in chunks
    ]
    collection.add(ids=ids, documents=documents, metadatas=metadatas)
    return ids

def search(query, top_k=8):
    collection = get_collection()
    total = collection.count()
    if total == 0:
        return {"documents": [[]], "metadatas": [[]], "distances": [[]]}
    k = min(max(top_k, 8), total)
    return collection.query(query_texts=[query], n_results=k)

def delete_by_doc(doc_id):
    collection = get_collection()
    collection.delete(where={"doc_id": int(doc_id)})