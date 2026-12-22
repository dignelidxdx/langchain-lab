from __future__ import annotations

import argparse
import os
import re
import sqlite3
from pathlib import Path
from typing import TypedDict

from dotenv import load_dotenv
from langchain_openai import ChatOpenAI
from langgraph.graph import END, START, StateGraph


DB_PATH = Path(".data/knowledge.db")


class AgentState(TypedDict, total=False):
    question: str
    documents: list[tuple[int, str, str]]
    answer: str


def connect() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(DB_PATH)
    db.execute("CREATE VIRTUAL TABLE IF NOT EXISTS chunks USING fts5(source, content)")
    return db


def ingest(folder: Path) -> int:
    db = connect()
    added = 0
    for path in folder.rglob("*"):
        if path.is_file() and path.suffix.lower() in {".txt", ".md"}:
            text = path.read_text(encoding="utf-8", errors="ignore")
            chunks = [part.strip() for part in re.split(r"\n\s*\n", text) if part.strip()]
            for chunk in chunks:
                db.execute("INSERT INTO chunks(source, content) VALUES (?, ?)", (str(path), chunk))
                added += 1
    db.commit()
    db.close()
    return added


def build_agent():
    model = ChatOpenAI(model=os.getenv("OPENAI_MODEL", "gpt-4o-mini"), temperature=0)

    def validate(state: AgentState) -> AgentState:
        question = state.get("question", "").strip()
        if not question or len(question) > 2000:
            raise ValueError("La pregunta debe tener entre 1 y 2000 caracteres.")
        return {"question": question}

    def retrieve(state: AgentState) -> AgentState:
        db = connect()
        terms = re.findall(r"[\wÀ-ÿ]+", state["question"])
        query = " OR ".join(f'"{term.replace(chr(34), "")}"' for term in terms)
        rows = db.execute(
            "SELECT rowid, source, content FROM chunks WHERE chunks MATCH ? LIMIT 5", (query,)
        ).fetchall() if query else []
        db.close()
        return {"documents": rows}

    def answer(state: AgentState) -> AgentState:
        docs = state.get("documents", [])
        if not docs:
            return {"answer": "No encontré información relevante en los documentos cargados."}
        context = "\n\n".join(f"[Fuente {i}] {source}: {content}" for i, source, content in docs)
        result = model.invoke(
            "Responde en español usando solo el contexto. Si no alcanza, dilo. "
            "Incluye las fuentes como [Fuente N].\n\n"
            f"Contexto:\n{context}\n\nPregunta: {state['question']}"
        )
        text = str(result.content).strip()
        valid_ids = {str(i) for i, _, _ in docs}
        cited_ids = set(re.findall(r"\[Fuente\s+(\d+)\]", text))
        if not cited_ids or not cited_ids.issubset(valid_ids):
            text += "\n\nFuentes consultadas: " + ", ".join(f"[Fuente {i}] {src}" for i, src, _ in docs)
        return {"answer": text}

    graph = StateGraph(AgentState)
    graph.add_node("validate", validate)
    graph.add_node("retrieve", retrieve)
    graph.add_node("answer", answer)
    graph.add_edge(START, "validate")
    graph.add_edge("validate", "retrieve")
    graph.add_edge("retrieve", "answer")
    graph.add_edge("answer", END)
    return graph.compile()


def main() -> None:
    load_dotenv()
    parser = argparse.ArgumentParser(description="Agente RAG local (SQLite FTS5 + LangGraph)")
    commands = parser.add_subparsers(dest="command", required=True)
    add = commands.add_parser("ingest", help="Indexa archivos .txt y .md de una carpeta")
    add.add_argument("folder", type=Path)
    ask = commands.add_parser("ask", help="Pregunta sobre los documentos indexados")
    ask.add_argument("question")
    args = parser.parse_args()

    if args.command == "ingest":
        if not args.folder.is_dir():
            parser.error(f"No existe la carpeta: {args.folder}")
        print(f"Fragmentos indexados: {ingest(args.folder)}")
    else:
        if not os.getenv("OPENAI_API_KEY"):
            parser.error("Configura OPENAI_API_KEY en .env")
        result = build_agent().invoke({"question": args.question})
        print(result["answer"])
