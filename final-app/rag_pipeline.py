from pathlib import Path
import chromadb
from pypdf import PdfReader
from sentence_transformers import SentenceTransformer

DB_DIR = Path(__file__).resolve().parent / "chroma_pdf_db"
COLLECTION_NAME = "pdf_policies"
EMBED_MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"

_embed_model = None


def get_embed_model() -> SentenceTransformer:
    global _embed_model
    if _embed_model is None:
        _embed_model = SentenceTransformer(EMBED_MODEL_NAME)
    return _embed_model


def get_collection():
    client = chromadb.PersistentClient(path=str(DB_DIR))
    return client.get_or_create_collection(name=COLLECTION_NAME)


def chunk_text(text: str, chunk_size: int = 700, overlap: int = 120) -> list[str]:
    cleaned = " ".join(text.split())
    if not cleaned:
        return []
    chunks = []
    start = 0
    while start < len(cleaned):
        end = start + chunk_size
        chunks.append(cleaned[start:end])
        if end >= len(cleaned):
            break
        start = max(0, end - overlap)
    return chunks


def ingest_pdfs(uploaded_files) -> int:
    if not (2 <= len(uploaded_files) <= 5):
        raise ValueError("Please upload between 2 and 5 PDF files.")

    collection = get_collection()
    model = get_embed_model()

    ids, documents, metadatas = [], [], []
    for file in uploaded_files:
        reader = PdfReader(file)
        source_name = file.name
        for page_idx, page in enumerate(reader.pages, start=1):
            page_text = page.extract_text() or ""
            for chunk_idx, chunk in enumerate(chunk_text(page_text)):
                doc_id = f"{source_name}::p{page_idx}::c{chunk_idx}"
                ids.append(doc_id)
                documents.append(f"[{source_name} - Page {page_idx}] {chunk}")
                metadatas.append({"source": source_name, "page": page_idx})

    if not documents:
        return 0

    embeddings = model.encode(documents, show_progress_bar=False).tolist()
    collection.upsert(
        ids=ids,
        documents=documents,
        embeddings=embeddings,
        metadatas=metadatas,
    )
    return len(documents)


def retrieve_context(question: str, n_results: int = 4) -> list[dict]:
    collection = get_collection()
    if collection.count() == 0:
        return []
    model = get_embed_model()
    q_emb = model.encode([question], show_progress_bar=False).tolist()
    res = collection.query(query_embeddings=q_emb, n_results=n_results)

    matches = []
    docs = res.get("documents", [[]])[0]
    metas = res.get("metadatas", [[]])[0]
    for doc, meta in zip(docs, metas):
        matches.append(
            {
                "source": meta.get("source", "unknown.pdf"),
                "page": meta.get("page", "?"),
                "text": doc,
            }
        )
    return matches