"""Converts uploaded resume files (PDF or DOCX) to plain text."""

from pathlib import Path


def parse_resume_file(file_path: str) -> str:
    path = Path(file_path)
    suffix = path.suffix.lower()

    if suffix == ".pdf":
        return _parse_pdf(file_path)
    if suffix in {".docx", ".doc"}:
        return _parse_docx(file_path)
    raise ValueError(f"Unsupported file type: {suffix}. Please upload a PDF or DOCX.")


def _parse_pdf(file_path: str) -> str:
    try:
        import pdfplumber

        text_parts = []
        with pdfplumber.open(file_path) as pdf:
            for page in pdf.pages:
                text = page.extract_text()
                if text and text.strip():
                    text_parts.append(text.strip())
        return "\n\n".join(text_parts)
    except ImportError:
        try:
            from pypdf import PdfReader

            reader = PdfReader(file_path)
            text_parts = []
            for page in reader.pages:
                text = page.extract_text()
                if text and text.strip():
                    text_parts.append(text.strip())
            return "\n\n".join(text_parts)
        except ImportError as exc:
            raise ImportError(
                "PDF parsing requires pdfplumber or pypdf. Run: pip install pdfplumber"
            ) from exc


def _parse_docx(file_path: str) -> str:
    from docx import Document

    doc = Document(file_path)
    lines: list[str] = []
    seen: set[str] = set()

    def add_text(text: str) -> None:
        cleaned = text.strip()
        if cleaned and cleaned not in seen:
            seen.add(cleaned)
            lines.append(cleaned)

    for paragraph in doc.paragraphs:
        add_text(paragraph.text)

    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                for paragraph in cell.paragraphs:
                    add_text(paragraph.text)

    return "\n".join(lines)
