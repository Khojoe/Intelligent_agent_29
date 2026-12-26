"""Lab 5, Steps 1 and 2: load, split, embed and store the clinic documents.

Run from inside lab05/:
  python ingest.py                 # chunk size 500, overlap 100
  python ingest.py 250 50          # chunk size 250, overlap 50 (for the tuning task)
"""
import os
import re
import sys
from pathlib import Path

import chromadb

HERE = Path(__file__).parent
DOCS_DIR = HERE / "docs"
DB_PATH = str(HERE / "db")
COLLECTION = "clinic"


def load_docs(docs_dir: Path = DOCS_DIR) -> list:
    """Read every .md and .txt file. Returns [{'source': file name, 'text': contents}]."""
    docs = []
    for path in sorted(docs_dir.iterdir()):
        if path.suffix.lower() in (".md", ".txt"):
            docs.append({"source": path.name, "text": path.read_text(encoding="utf-8")})
    return docs


def split(text: str, size: int = 500, overlap: int = 100) -> list:
    """Cut text into chunks of `size` characters, each sharing `overlap` characters with the next."""
    if overlap >= size:
        raise ValueError("overlap must be smaller than size")
    chunks, start = [], 0
    while start < len(text):
        chunk = text[start:start + size].strip()
        if chunk:
            chunks.append(chunk)
        start += size - overlap
    return chunks


def split_with_headers(text: str, size: int = 500, overlap: int = 100) -> list:
    """Split on '## ' sections first, then by size. Every chunk starts with the document
    title and its section heading, so a chunk never loses what it is about."""
    lines = text.splitlines()
    title = lines[0].lstrip("# ").strip() if lines else ""
    sections = re.split(r"(?m)^## ", text)[1:]              # text before the first '## ' is the intro
    pieces = []
    for sec in sections:
        heading, _, body = sec.partition("\n")
        for part in split(body.strip(), size, overlap):
            pieces.append(f"{title} | {heading.strip()}\n{part}")
    return pieces or split(text, size, overlap)


def make_chunks(docs: list, size: int = 500, overlap: int = 100, headers: bool = None) -> list:
    """Split every document and keep the source file name with each chunk.
    headers=True (or CHUNK_HEADERS=1) adds the title and section heading to every chunk."""
    if headers is None:
        headers = os.getenv("CHUNK_HEADERS", "0") == "1"
    chunks = []
    for doc in docs:
        pieces = split_with_headers(doc["text"], size, overlap) if headers else split(doc["text"], size, overlap)
        for number, piece in enumerate(pieces):
            chunks.append({"source": doc["source"], "text": piece, "number": number})
    return chunks


def get_collection(path: str = DB_PATH, reset: bool = False, embedding_function=None):
    """Open (or recreate) the Chroma collection. The default embedder runs locally."""
    client = chromadb.PersistentClient(path=path)
    if reset:
        try:
            client.delete_collection(COLLECTION)
        except Exception:                                  # noqa: BLE001  (did not exist yet)
            pass
    kwargs = {"embedding_function": embedding_function} if embedding_function else {}
    return client.get_or_create_collection(COLLECTION, **kwargs)


def ingest(size: int = 500, overlap: int = 100, path: str = DB_PATH, embedding_function=None) -> int:
    docs = load_docs()
    chunks = make_chunks(docs, size, overlap)
    for doc in docs:
        count = sum(1 for c in chunks if c["source"] == doc["source"])
        print(f"{doc['source']}: {count} chunks")
    col = get_collection(path, reset=True, embedding_function=embedding_function)   # reset: no stale chunks
    col.upsert(
        ids=[f"{c['source']}-{c['number']}" for c in chunks],
        documents=[c["text"] for c in chunks],
        metadatas=[{"source": c["source"]} for c in chunks],
    )
    print(col.count(), "chunks stored")
    return col.count()


if __name__ == "__main__":
    size = int(sys.argv[1]) if len(sys.argv) > 1 else 500
    overlap = int(sys.argv[2]) if len(sys.argv) > 2 else 100
    ingest(size, overlap)