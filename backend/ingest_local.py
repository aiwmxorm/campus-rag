import os
import uuid
import pymysql
from app.services.pdf_parser import parse_document, split_into_chunks
from app.services.vector_store import add_chunks

UPLOAD_DIR = os.path.join(os.path.dirname(__file__), "uploads")

TAG_MAP = {
    "学生手册": "学生手册",
    "学业分段": "学业管理",
    "学士学位": "学位",
    "转专业": "学籍转专业",
    "教学差错": "教学质量",
}

def guess_tag(filename):
    for k, v in TAG_MAP.items():
        if k in filename:
            return v
    return "通用"

def main():
    conn = pymysql.connect(
        host="127.0.0.1", port=3307, user="root",
        password="root123", database="campus_rag", charset="utf8mb4"
    )
    cursor = conn.cursor()

    files = sorted(os.listdir(UPLOAD_DIR))
    for fn in files:
        path = os.path.join(UPLOAD_DIR, fn)
        if not os.path.isfile(path):
            continue
        lower = fn.lower()
        # 跳过临时文件和之前 uuid 开头的重复文件
        if not (lower.endswith(".pdf") or lower.endswith(".docx")):
            continue
        if fn[0:8].count("-") == 0 and len(fn.split("_")[0]) == 36:
            continue

        # 检查数据库是否已导入同名文件
        cursor.execute("SELECT id FROM documents WHERE filename=%s", (fn,))
        if cursor.fetchone():
            print(f"[跳过] 已入库: {fn}")
            continue

        print(f"[解析] {fn} ...")
        try:
            pages = parse_document(path)
            chunks = split_into_chunks(pages)
            if not chunks:
                print(f"[警告] 无有效文本: {fn}")
                continue

            tag = guess_tag(fn)
            size = os.path.getsize(path)

            cursor.execute("""
                INSERT INTO documents (filename, file_path, file_size, domain_tag, source_type, parse_status, chunk_count)
                VALUES (%s, %s, %s, %s, 'upload', 'done', %s)
            """, (fn, path, size, tag, len(chunks)))
            conn.commit()
            doc_id = cursor.lastrowid

            chroma_ids = add_chunks(chunks, doc_id, fn)

            for c, cid in zip(chunks, chroma_ids):
                cursor.execute("""
                    INSERT INTO document_chunks (doc_id, chunk_index, page_no, content, chroma_id)
                    VALUES (%s, %s, %s, %s, %s)
                """, (doc_id, c["chunk_index"], c["page"], c["content"], cid))
            conn.commit()
            print(f"[完成] {fn} -> doc_id={doc_id}, chunks={len(chunks)}, tag={tag}")
        except Exception as e:
            print(f"[失败] {fn}: {e}")

    cursor.close()
    conn.close()
    print("全部完成")

if __name__ == "__main__":
    main()