"""Genera y comprueba el ejemplo sin tocar la biblioteca del autor."""
import os
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from pypdf import PdfReader
from exports import extras, pdf


def main():
    dest = Path("descargas").resolve()
    dest.mkdir(exist_ok=True)
    sample = Path(__file__).with_name("ejemplo.md").read_bytes()
    original = Path.cwd()
    with TemporaryDirectory() as tmp:
        os.chdir(tmp)
        from library import db, ingest, retrieve
        from research import investigate
        conn = db()
        ingest(conn, "Biblioteca.md", sample)
        ingest(conn, "Biblioteca.md", sample)
        keys = [row[0] for row in conn.execute("SELECT id FROM sources")]
        assert len(keys) == 1
        assert len(retrieve(conn, keys, "renovar", "Léxica")) == 2
        assert not retrieve(conn, keys, "astronomía", "Léxica")
        result = investigate(conn, keys, "Introducción a RAG", "Completa", False, lambda _: None)
        lessons = result["lessons"]
        assert len(lessons) == 3
        for demo, filename in [(True, "demo.pdf"), (False, "curso.pdf")]:
            data = pdf("Introducción a RAG", lessons, demo)
            pages = PdfReader(BytesIO(data)).pages
            assert len(pages) == (1 if demo else 3)
            assert ("RESPUESTA ORIENTATIVA" in pages[0].extract_text()) != demo
            assert all("Fuente" in page.extract_text() for page in pages)
            (dest / filename).write_bytes(data)
        ingest(conn, "curso.pdf", data)
        assert len(retrieve(conn, keys, "RAG", "Completa")) == 3
        package = extras(lessons)
        with ZipFile(BytesIO(package)) as z:
            assert z.testzip() is None and len(z.namelist()) == 6
        (dest / "practicas.zip").write_bytes(package)
        conn.close()
        os.chdir(original)
    print("OK: demo 1 página, curso 3 páginas y kit de 6 archivos.")


if __name__ == "__main__":
    main()
