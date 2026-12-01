from pathlib import Path
from pypdf import PdfReader

from app.models import Chunk


def _split_md_sections(text: str) -> list[tuple[str, str]]:
    sections: list[tuple[str, str]] = []
    heading = "Intro"
    buf: list[str] = []
    for line in text.splitlines():
        if line.startswith("## "):
            body = "\n".join(buf).strip()
            if body:
                sections.append((heading, body))
            heading = line[3:].strip() or "Intro"
            buf = []
        else:
            buf.append(line)
    body = "\n".join(buf).strip()
    if body:
        sections.append((heading, body))
    return sections


def load_documents(folder: Path) -> list[tuple[str, str, str]]:
    out: list[tuple[str, str, str]] = []
    for path in sorted(folder.iterdir()):
        if not path.is_file():
            continue
        suffix = path.suffix.lower()
        doc_name = path.stem
        if suffix in {".md", ".txt"}:
            text = path.read_text(encoding="utf-8")
            for section, body in _split_md_sections(text):
                out.append((doc_name, section, body))
        elif suffix == ".pdf":
            reader = PdfReader(str(path))
            for i, page in enumerate(reader.pages, start=1):
                body = (page.extract_text() or "").strip()
                if body:
                    out.append((doc_name, f"Page {i}", body))
    return out


def chunk_documents(
    sections: list[tuple[str, str, str]],
    size: int = 220,
    overlap: int = 40,
) -> list[Chunk]:
    chunks: list[Chunk] = []
    counters: dict[str, int] = {}
    step = max(1, size - overlap)
    for doc_name, section, text in sections:
        words = text.split()
        if not words:
            continue
        idx = 0
        while idx < len(words):
            window = " ".join(words[idx : idx + size])
            n = counters.get(doc_name, 0)
            counters[doc_name] = n + 1
            chunks.append(Chunk(id=f"{doc_name}#{n}", doc=doc_name, section=section, text=window))
            if idx + size >= len(words):
                break
            idx += step
    return chunks
