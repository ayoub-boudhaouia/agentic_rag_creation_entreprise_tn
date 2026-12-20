"""Etape 1 - Loading : charge la liste des documents du corpus."""
import json
import pymupdf as fitz
from src.config import DATA_DIR, MANIFEST


def load_documents():
    """Lit data/corpus.json et renvoie, pour chaque PDF, ses infos et son nombre de pages."""
    entries = json.loads(MANIFEST.read_text(encoding="utf-8"))
    docs = []
    for e in entries:
        path = DATA_DIR / e["file"]
        with fitz.open(path) as pdf:
            n_pages = len(pdf)
        docs.append({**e, "path": str(path), "pages": n_pages,
                     "size_ko": round(path.stat().st_size / 1024)})
    return docs


if __name__ == "__main__":
    docs = load_documents()
    for d in docs:
        print(f"{d['file']:40s} | {d['pages']:3d} pages | {d['size_ko']:6d} Ko | {d['url']}")
    print("TOTAL pages :", sum(d["pages"] for d in docs))
