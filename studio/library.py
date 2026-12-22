import hashlib
import io
import os
import re
import sqlite3
from pathlib import Path

import httpx
from langchain_core.documents import Document
from pypdf import PdfReader
from qdrant_client import QdrantClient, models

ROOT = Path(".data")
ROOT.mkdir(exist_ok=True)
URL = os.getenv("OLLAMA_URL", "http://localhost:11434")
EMBED = "bge-m3"


def db():
    conn = sqlite3.connect(ROOT / "library.db")
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS sources(id TEXT PRIMARY KEY, title TEXT, skipped TEXT);
        CREATE VIRTUAL TABLE IF NOT EXISTS parts USING fts5(source UNINDEXED, loc UNINDEXED, body);
        CREATE TABLE IF NOT EXISTS work(id TEXT PRIMARY KEY, content TEXT);
    """)
    return conn


def ingest(conn, name, data):
    key = hashlib.sha256(data).hexdigest()
    if conn.execute("SELECT 1 FROM sources WHERE id=?", (key,)).fetchone():
        return "Ya estaba en la biblioteca."
    pdf = name.lower().endswith(".pdf")
    pages = (p.extract_text() for p in PdfReader(io.BytesIO(data)).pages) if pdf else [data.decode("utf-8-sig")]
    skipped, parts = [], []
    for page, raw in enumerate(pages, 1):
        if not raw.strip():
            skipped.append(str(page))
        for i, block in enumerate(re.split(r"\n\s*\n", raw), 1):
            block = " ".join(block.split())
            while block:
                end = max(block.rfind(" ", 0, 1400), 1) if len(block) > 1400 else len(block)
                if end == 1:
                    end = 1400
                loc = f"p. {page}, bloque {i}" if pdf else f"párrafo {i}"
                parts.append((key, loc, block[:end]))
                block = block[end:].strip()
    if not parts:
        raise ValueError("Sin texto extraíble. Aplica OCR antes de importar.")
    with conn:
        conn.execute("INSERT INTO sources VALUES(?,?,?)", (key, name, ", ".join(skipped)))
        conn.executemany("INSERT INTO parts VALUES(?,?,?)", parts)
    return f"{len(parts)} fragmentos indexados."


def ollama(endpoint, **payload):
    try:
        response = httpx.post(f"{URL}/api/{endpoint}", json=payload, timeout=300, trust_env=False)
        response.raise_for_status()
        return response.json()
    except httpx.HTTPError as exc:
        raise ValueError("Ollama no respondió. Comprueba el perfil ia y los modelos instalados.") from exc


def semantic(docs, question):
    def embed(texts):
        return ollama("embed", model=EMBED, input=texts)["embeddings"]

    vector = embed([question])[0]
    client = QdrantClient(path=str(ROOT / "vectors"))
    try:
        if not client.collection_exists(EMBED):
            client.create_collection(EMBED, vectors_config=models.VectorParams(
                size=len(vector), distance=models.Distance.COSINE))
        ids = list(docs)
        for start in range(0, len(ids), 12):
            batch = ids[start:start + 12]
            known = {p.id for p in client.retrieve(EMBED, batch)}
            missing = [i for i in batch if i not in known]
            if missing:
                vectors = embed([docs[i].page_content for i in missing])
                client.upsert(EMBED, [models.PointStruct(id=i, vector=v)
                                      for i, v in zip(missing, vectors, strict=True)])
        hits = client.query_points(EMBED, query=vector, limit=5,
            query_filter=models.Filter(must=[models.HasIdCondition(has_id=ids)])).points
        return [p.id for p in hits]
    finally:
        client.close()


def retrieve(conn, sources, question, mode):
    marks = ",".join("?" for _ in sources)
    rows = conn.execute(f"""SELECT parts.rowid,title,source,loc,body FROM parts
        JOIN sources ON source=sources.id WHERE source IN ({marks}) ORDER BY parts.rowid""", sources)
    docs = {i: Document(page_content=body, metadata={"ref": f"{title} · {key[:8]} · {loc} · #{i}"})
            for i, title, key, loc, body in rows}
    if mode == "Completa":
        return docs
    terms = re.findall(r"\w{3,}", question.lower())
    query = " OR ".join(f'"{t}"' for t in terms if t not in "los las del para que con una como cómo por qué".split())
    lexical = []
    if query and mode != "Vectorial":
        lexical = [r[0] for r in conn.execute(f"""SELECT rowid FROM parts WHERE parts MATCH ?
            AND source IN ({marks}) ORDER BY rank LIMIT 5""", [query, *sources])]
    vector = semantic(docs, question) if mode in ("Vectorial", "Híbrida") else []
    scores = {}
    for ranking in (lexical, vector):
        for rank, i in enumerate(ranking):
            scores[i] = scores.get(i, 0) + 1 / (61 + rank)
    return {i: docs[i] for i in sorted(scores, key=scores.get, reverse=True)[:5]}
