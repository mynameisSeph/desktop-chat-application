import re, unicodedata
from collections import Counter
import pypdfium2 as pdfium
from .config import CHUNK_SIZE, OVERLAP

def clean(text: str) -> str:
    text = re.sub("[\ufffe\uffff]", "", text)  # glyphs the PDF could not map
    text = unicodedata.normalize("NFC", text).replace("\u0e4d\u0e32", "\u0e33")
    text = re.sub(r"[.\u2026]{3,}", " ", text)  # dotted answer lines
    return re.sub(r"[ \t]+", " ", text.replace("\r", "")).strip()

def drop_repeated_lines(pages):
    """Remove headers and footers that repeat on many pages."""
    key = lambda line: re.sub(r"\d+", "", line).strip()
    counts = Counter(k for p in pages for k in {key(l) for l in p.split("\n")} if k)
    limit = max(3, len(pages) * 0.4)
    return ["\n".join(l for l in p.split("\n") if not key(l) or counts[key(l)] < limit)
            for p in pages]

def split(text: str):
    start = 0
    while start < len(text):
        end = min(start + CHUNK_SIZE, len(text))
        if end < len(text):
            cut = max(text.rfind("\n", start, end), text.rfind(" ", start, end))
            if cut > start + CHUNK_SIZE // 2:
                end = cut
        yield text[start:end].strip()
        if end == len(text):
            break
        start = end - OVERLAP

def load_pdf(data: bytes):
    """Return [(page_number, chunk)]. Scanned pages have no text and need OCR."""
    pdf = pdfium.PdfDocument(data)
    try:
        pages = [clean(p.get_textpage().get_text_range()) for p in pdf]
    finally:
        pdf.close()
    pages = drop_repeated_lines(pages)
    return [(n, c) for n, text in enumerate(pages, 1) for c in split(text) if c]