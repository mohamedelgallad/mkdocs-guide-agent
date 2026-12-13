"""Embed the chunks with Gemini and store them in Chroma (deliverables 3 and 4).

Run:  python vectorstore.py      -> builds data/chroma from data/chunks.json (re-run after changing chunks)
"""
import json
import os
import time
from pathlib import Path

import chromadb
from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv(".env")

EMBED_MODEL = os.getenv("GEMINI_EMBED_MODEL", "gemini-embedding-001")
EMBED_DIM = 768                 # Matryoshka embedding: 768 of the 3072 dims, ~same retrieval quality, 4x smaller
CHROMA_DIR = "data/chroma"
COLLECTION = "mkdocs_user_guide"
BATCH = 50                      # texts per embedding request

_client = None


def gemini():
    global _client
    if _client is None:
        _client = genai.Client(api_key=os.environ["GOOGLE_API_KEY"])
    return _client


def embed(texts, task_type):
    """Embed a list of texts. task_type is RETRIEVAL_DOCUMENT for chunks, RETRIEVAL_QUERY for questions."""
    vectors = []
    for start in range(0, len(texts), BATCH):
        batch = texts[start:start + BATCH]
        for attempt in range(6):            # free tier has per-minute limits: back off and retry on 429
            try:
                result = gemini().models.embed_content(
                    model=EMBED_MODEL, contents=batch,
                    config=types.EmbedContentConfig(task_type=task_type, output_dimensionality=EMBED_DIM))
                vectors += [e.values for e in result.embeddings]
                break
            except Exception as err:
                if "429" in str(err) or "RESOURCE_EXHAUSTED" in str(err):
                    time.sleep(15 * (attempt + 1))
                else:
                    raise
        else:
            raise RuntimeError("embedding failed after retries (rate limit)")
    return vectors


def collection():
    db = chromadb.PersistentClient(path=CHROMA_DIR)
    # cosine distance = 1 - cosine similarity: compares the direction of the vectors, not their length
    return db.get_or_create_collection(COLLECTION, metadata={"hnsw:space": "cosine"})


def build_index(chunks_file="data/chunks.json"):
    chunks = json.loads(Path(chunks_file).read_text(encoding="utf-8"))
    db = chromadb.PersistentClient(path=CHROMA_DIR)
    if COLLECTION in [c.name for c in db.list_collections()]:
        db.delete_collection(COLLECTION)          # rebuild from scratch so the index matches the chunks
    col = collection()
    vectors = embed([c["text"] for c in chunks], "RETRIEVAL_DOCUMENT")
    col.add(ids=[c["id"] for c in chunks], embeddings=vectors, documents=[c["text"] for c in chunks],
            metadatas=[{"source": c["source"], "section": c["section"]} for c in chunks])
    return col.count()


def search(query, k=4):
    """Return the k chunks closest to the query: [{section, source, distance, text}]."""
    res = collection().query(query_embeddings=embed([query], "RETRIEVAL_QUERY"), n_results=k)
    return [{"section": m["section"], "source": m["source"], "distance": round(d, 4), "text": doc}
            for doc, m, d in zip(res["documents"][0], res["metadatas"][0], res["distances"][0])]


if __name__ == "__main__":
    n = build_index()
    print(f"indexed {n} chunks into {CHROMA_DIR} ({EMBED_MODEL}, {EMBED_DIM} dims, cosine)")
