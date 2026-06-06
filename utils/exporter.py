"""Converts markdown strings to downloadable .docx files."""

import re
import tempfile
from pathlib import Path


def markdown_to_docx(markdown_text: str, filename: str = "document.docx") -> str:
    try:
        from docx import Document
    except ImportError as exc:
        raise ImportError(
            "Exporting to DOCX requires python-docx. Run: pip install python-docx"
        ) from exc

    doc = Document()

    if doc.paragraphs:
        p = doc.paragraphs[0]._element
        p.getparent().remove(p)

    lines = markdown_text.splitlines()

    for line in lines:
        stripped = line.strip()

        if not stripped:
            doc.add_paragraph("")
        elif stripped.startswith("### "):
            doc.add_heading(stripped[4:], level=3)
        elif stripped.startswith("## "):
            doc.add_heading(stripped[3:], level=2)
        elif stripped.startswith("# "):
            doc.add_heading(stripped[2:], level=1)
        elif stripped.startswith(("- ", "* ")):
            para = doc.add_paragraph(style="List Bullet")
            _add_inline_formatting(para, stripped[2:])
        elif re.match(r"^\d+\.\s", stripped):
            para = doc.add_paragraph(style="List Number")
            _add_inline_formatting(para, re.sub(r"^\d+\.\s", "", stripped))
        elif stripped in ("---", "***", "___"):
            doc.add_paragraph("─" * 50)
        else:
            para = doc.add_paragraph()
            _add_inline_formatting(para, stripped)

    tmp = tempfile.NamedTemporaryFile(
        delete=False,
        suffix=".docx",
        prefix=f"{Path(filename).stem}_",
    )
    doc.save(tmp.name)
    return tmp.name


def _add_inline_formatting(paragraph, text: str) -> None:
    pattern = re.compile(r"(\*\*[^*]+\*\*|\*[^*]+\*)")
    parts = pattern.split(text)

    for part in parts:
        if not part:
            continue
        if part.startswith("**") and part.endswith("**"):
            run = paragraph.add_run(part[2:-2])
            run.bold = True
        elif part.startswith("*") and part.endswith("*"):
            run = paragraph.add_run(part[1:-1])
            run.italic = True
        else:
            paragraph.add_run(part)
