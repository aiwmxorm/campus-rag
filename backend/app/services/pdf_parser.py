import fitz  # PyMuPDF
from docx import Document

def parse_pdf(file_path: str):
    doc = fitz.open(file_path)
    pages = []
    for page_num, page in enumerate(doc, start=1):
        text = page.get_text("text")
        if text.strip():
            pages.append({"page": page_num, "text": text})
    doc.close()
    return pages

def parse_docx(file_path: str):
    doc = Document(file_path)
    # 把段落按每约 20 段当作一“页”保留页码位置
    texts = [p.text.strip() for p in doc.paragraphs if p.text.strip()]
    pages = []
    step = 20
    for i in range(0, len(texts), step):
        page_no = i // step + 1
        pages.append({"page": page_no, "text": "\n".join(texts[i:i+step])})
    return pages

def parse_document(file_path: str):
    lower = file_path.lower()
    if lower.endswith(".pdf"):
        return parse_pdf(file_path)
    elif lower.endswith(".docx"):
        return parse_docx(file_path)
    else:
        raise ValueError("目前仅支持 .pdf 和 .docx 文件")

def split_into_chunks(pages, chunk_size=400, overlap=80):
    chunks = []
    for p in pages:
        text = p["text"]
        start = 0
        while start < len(text):
            end = start + chunk_size
            chunk_text = text[start:end]
            if chunk_text.strip():
                chunks.append({
                    "page": p["page"],
                    "content": chunk_text,
                    "chunk_index": len(chunks)
                })
            start = end - overlap
    return chunks