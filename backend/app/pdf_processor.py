import hashlib
import fitz
from dataclasses import dataclass


@dataclass
class Chunk:
    text: str
    filename: str
    page_number: int
    chunk_id: str


def split_page_into_paragraphs(text: str) -> list[str]:
    paragraphs = []
    for block in text.split("\n\n"):
        normalized = " ".join(block.split())
        if normalized:
            paragraphs.append(normalized)
    return paragraphs


def chunk_text(text: str, max_tokens: int = 500, overlap_tokens: int = 100) -> list[str]:
    words = text.split()
    if not words:
        return []
    chunks = []
    start = 0
    while start < len(words):
        end = min(start + max_tokens, len(words))
        chunks.append(" ".join(words[start:end]))
        if end == len(words):
            break
        start = end - overlap_tokens
    return chunks


def extract_pdf_chunks(path: str, filename: str) -> list[Chunk]:
    chunks: list[Chunk] = []
    try:
        document = fitz.open(path)
    except Exception as exc:
        raise ValueError(f"Could not read '{filename}' as a PDF: {exc}") from exc

    for page_index in range(document.page_count):
        page = document.load_page(page_index)
        text = page.get_text("text")
        for paragraph in split_page_into_paragraphs(text):
            for piece in chunk_text(paragraph):
                chunk_hash = hashlib.sha256(
                    f"{filename}|{page_index + 1}|{piece}".encode("utf-8")
                ).hexdigest()[:16]
                chunks.append(
                    Chunk(
                        text=piece,
                        filename=filename,
                        page_number=page_index + 1,
                        chunk_id=chunk_hash,
                    )
                )
    document.close()
    return chunks
