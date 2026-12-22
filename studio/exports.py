from html import escape
from io import BytesIO
from zipfile import ZipFile, ZIP_DEFLATED

from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, PageBreak, Spacer


def pdf(title, lessons, demo=False):
    stream = BytesIO()
    book = SimpleDocTemplate(stream, pagesize=A4, title=title, leftMargin=54, rightMargin=54)
    story = []
    navy, teal = "#142E47", "#007666"

    def line(value, size=12, bold=False, color=navy):
        style = ParagraphStyle("line", fontName="Helvetica-Bold" if bold else "Helvetica",
                               fontSize=size, leading=size*1.4, spaceAfter=14, textColor=color)
        story.append(Paragraph(escape(value).replace("\n", "<br/>"), style))

    def footer(canvas, doc):
        canvas.setFillColor(navy)
        canvas.rect(0, 810, 596, 32, fill=1, stroke=0)
        canvas.setFillColorRGB(1, 1, 1)
        canvas.setFont("Helvetica-Bold", 9)
        canvas.drawString(54, 822, "AULA    /    LABORATORIO DE APRENDIZAJE")
        canvas.setFillColor(teal)
        canvas.drawString(54, 38, "MUESTRA" if demo else "EDICIÓN COMPLETA")
        canvas.drawRightString(540, 38, str(doc.page))

    selection = lessons[:1] if demo else lessons
    for i, item in enumerate(selection, 1):
        if i > 1:
            story.append(PageBreak())
        line(f"{title}    /    LECCIÓN {i:02}", 11, True, teal)
        line(item["title"], 23, True)
        line(item["body"])
        story.append(Spacer(1, 12))
        line("PRÁCTICA", 11, True, teal)
        line(item["task"])
        if not demo:
            line("RESPUESTA ORIENTATIVA", 11, True, teal)
            line(item["solution"])
        line("Fuente · " + item["ref"], 9, False, teal)
    book.build(story, onFirstPage=footer, onLaterPages=footer)
    return stream.getvalue()


def extras(lessons):
    buf = BytesIO()
    with ZipFile(buf, "w", ZIP_DEFLATED) as z:
        z.writestr("LEEME.txt", "Abre practica.md e intenta cada reto antes de consultar soluciones.md.\n"
                   "Con Python 3 ejecuta python repaso.py desde esta carpeta para practicar sin internet.")
        for file, field in [("practica.md", "task"), ("soluciones.md", "solution"), ("referencias.md", "ref")]:
            z.writestr(file, "\n\n".join(f"## {i}. {r['title']}\n\n{r[field]}"
                                         for i, r in enumerate(lessons, 1)))
        import json
        z.writestr("retos.json", json.dumps([[r["task"], r["solution"]] for r in lessons], ensure_ascii=False))
        z.writestr("repaso.py", """import json
from pathlib import Path

for reto, respuesta in json.loads(Path(__file__).with_name("retos.json").read_text(encoding="utf-8")):
    print(reto)
    input("Tu respuesta: ")
    print("Compara con esta orientación:", respuesta)
""")
    return buf.getvalue()
