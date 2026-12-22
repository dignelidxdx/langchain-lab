import json
from pathlib import Path

import streamlit as st

from exports import extras, pdf
from library import ROOT, db, ingest
from research import investigate

st.set_page_config(page_title="Aula · Estudio local", layout="wide")
st.title("Aula · Estudio local")
st.caption("De la biblioteca a la primera lección  /  Espacio privado del autor")
conn = db()
state = st.session_state
with st.sidebar:
    st.header("Biblioteca")
    if st.button("Cargar ejemplo de RAG"):
        st.info(ingest(conn, "Biblioteca.md", Path(__file__).with_name("ejemplo.md").read_bytes()))
    with st.form("importar", clear_on_submit=True):
        files = st.file_uploader("Documentos", ["pdf", "md", "txt"], accept_multiple_files=True)
        name = st.text_input("Título del texto")
        pasted = st.text_area("O pega un texto")
        if st.form_submit_button("Guardar fuentes"):
            inputs = [(f.name, f.getvalue()) for f in files]
            if pasted.strip():
                inputs.append(((name.strip() or "Apuntes") + ".txt", pasted.encode()))
            for filename, content in inputs:
                try:
                    st.info(ingest(conn, filename, content))
                except Exception as exc:
                    st.error(f"{filename} · {exc}")
    labels = {}
    for key, title, skipped in conn.execute("SELECT * FROM sources"):
        labels[key] = f"{title} · {key[:8]}"
        if skipped:
            st.warning(f"{title} · Sin texto en páginas {skipped}")
    st.caption("Los documentos permanecen en el almacenamiento local.")

st.subheader("01   Proyecto")
sources = st.multiselect("Fuentes autorizadas", list(labels), format_func=labels.get,
                         default=list(labels) if len(labels) == 1 else [])
title = st.text_input("Nombre del curso", "Introducción a RAG", max_chars=100)
brief = st.text_area("Objetivo, audiencia y preguntas", "Explicar RAG a estudiantes principiantes con ejemplos prácticos.")
left, right = st.columns(2)
mode = left.selectbox("Lectura", ["Completa", "Léxica", "Vectorial", "Híbrida"])
ai = right.checkbox("Redactar con Ollama")
st.caption("Completa revisa todos los fragmentos. Los otros modos seleccionan hasta cinco. "
           "Vectorial e híbrida requieren bge-m3 en Ollama.")
if not ai:
    st.info("Modo extractivo · Reproduce pasajes originales y añade consignas generales. Usa material propio para distribuirlo.")
if st.button("Investigar y preparar borrador", type="primary", disabled=not sources or not title.strip()):
    bar = st.progress(0)
    try:
        result = investigate(conn, sources, brief, mode, ai, bar.progress)
        state.project = dict(title=title, lessons=result["lessons"], count=len(result["docs"]),
                             brief=brief, mode=mode, ai=ai, sources=sources)
        state.version = state.get("version", 0) + 1
    except Exception as exc:
        st.error(str(exc))
        st.stop()

archive = ROOT / "approved.json"
if "project" not in state and archive.exists() and st.button("Abrir última edición aprobada"):
    state.project = json.loads(archive.read_text(encoding="utf-8"))
    state.version = 1
if "project" in state:
    p = state.project
    st.subheader("02   Revisión · " + p["title"])
    st.write(p["brief"])
    st.caption(f"{p['mode']} · {'Ollama' if p['ai'] else 'Extractos'} · {p['count']} pasajes revisados · "
               f"{len(p['lessons'])} lecciones. Se exporta este borrador. Para aplicar cambios al proyecto vuelve a investigar.")
    lessons = p["lessons"]
    pick = st.number_input("Lección", 1, len(lessons), key=f"pick{state.version}")
    row = lessons[pick - 1]
    st.text(row["ref"])
    st.text(row["quote"])
    for field, label in [("title","Título"), ("body","Contenido"), ("task","Práctica"), ("solution","Solución")]:
        row[field] = st.text_area(label, row[field], key=f"{state.version}-{pick}-{field}")
    report = "# " + p["title"] + "\n\n" + p["brief"] + "\n\n" + "\n\n".join(
        f"## {r['title']}\n\n{r['body']}\n\n> {r['quote']}\n\n{r['ref']}" for r in lessons)
    st.download_button("Informe Markdown", report, "informe.md")
    if st.button("Aprobar y generar descargas", type="primary"):
        if all(v.strip() for r in lessons for v in r.values()):
            archive.write_text(json.dumps(p, ensure_ascii=False), encoding="utf-8")
        else:
            st.error("Completa los campos vacíos.")
    if archive.exists() and json.loads(archive.read_text(encoding="utf-8")) == p:
        st.subheader("03   Descargas del autor")
        st.caption("La muestra incluye la primera lección sin solución. Reserva el resto para tus estudiantes.")
        a, b, c = st.columns(3)
        a.download_button("Muestra PDF", pdf(p["title"], lessons, True), "demo.pdf", "application/pdf")
        b.download_button("Curso completo", pdf(p["title"], lessons), "curso.pdf", "application/pdf")
        c.download_button("Kit de prácticas", extras(lessons), "practicas.zip", "application/zip")
conn.close()
