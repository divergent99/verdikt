"""
rag.py
──────
RAG layer: document ingestion, vector store management, and retrieval.
Depends only on config.
"""

import os
import re
import pandas as pd
from langchain_community.document_loaders import PyPDFLoader, Docx2txtLoader
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain.schema import Document

from .config import chroma_client, embedding_fn


# ── Helpers ───────────────────────────────────────────────────

def sanitize_name(name: str) -> str:
    """Convert an arbitrary company name into a valid ChromaDB collection name."""
    n = re.sub(r"[^a-zA-Z0-9_-]", "_", name.lower())
    n = re.sub(r"^[^a-zA-Z0-9]+", "", n)
    n = re.sub(r"[^a-zA-Z0-9]+$", "", n)
    return f"dd_{n}"[:512] if n else "dd_company"


# ── Document loading ──────────────────────────────────────────

def load_documents(file_paths: list[str]) -> list[Document]:
    """Load PDF, DOCX, and XLSX files into LangChain Document objects."""
    docs = []
    for path in file_paths:
        ext = os.path.splitext(path)[-1].lower()
        try:
            if ext == ".pdf":
                docs.extend(PyPDFLoader(path).load())
            elif ext in (".docx", ".doc"):
                docs.extend(Docx2txtLoader(path).load())
            elif ext in (".xlsx", ".xls"):
                xl    = pd.ExcelFile(path)
                parts = [
                    f"Sheet:{s}\n{xl.parse(s).dropna(how='all').fillna('').to_string(index=False)}"
                    for s in xl.sheet_names
                ]
                docs.append(Document(
                    page_content="\n\n".join(parts),
                    metadata={"source": path},
                ))
        except Exception as e:
            print(f"[RAG] {os.path.basename(path)}: {e}")
    return docs


# ── Vector store ──────────────────────────────────────────────

def build_vectorstore(file_paths: list[str], company: str, fingerprint: str | None = None):
    """
    Build (or reuse) a ChromaDB collection for the given file set.

    If a collection with the same fingerprint already exists and is non-empty,
    it is reused to avoid redundant embedding work.
    """
    docs = load_documents(file_paths)
    if not docs:
        return None

    chunks = RecursiveCharacterTextSplitter(
        chunk_size=512, chunk_overlap=64
    ).split_documents(docs)

    cname = sanitize_name(company)
    if fingerprint:
        cname = f"{cname}_{fingerprint}"[:60]

    # Reuse existing collection if already populated
    try:
        existing = chroma_client.get_collection(name=cname, embedding_function=embedding_fn)
        if existing.count() > 0:
            print(f"[ChromaDB] Reusing '{cname}' ({existing.count()} chunks)")
            return existing
    except Exception:
        pass

    # Fresh collection
    try:
        chroma_client.delete_collection(cname)
    except Exception:
        pass

    col = chroma_client.create_collection(name=cname, embedding_function=embedding_fn)
    for i in range(0, len(chunks), 100):
        batch = chunks[i : i + 100]
        col.add(
            documents=[c.page_content for c in batch],
            ids=[f"c_{i + j}" for j in range(len(batch))],
        )

    print(f"[ChromaDB] Created '{cname}' with {col.count()} chunks")
    return col


def query_docs(col, query: str, n: int = 5) -> str:
    """Return top-n relevant chunks as a single string, or a fallback message."""
    if not col:
        return "No documents. Use general knowledge."
    try:
        results = col.query(query_texts=[query], n_results=min(n, col.count()))
        return "\n\n".join(results["documents"][0])
    except Exception:
        return "Query failed."
