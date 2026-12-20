"""Etape 2 - Parsing & preprocessing : extraction du texte page par page puis nettoyage."""
import re
import pymupdf as fitz
from src.loader import load_documents


def extract_pdf_text(path):
    """Extrait le texte brut de chaque page d'un PDF (PyMuPDF). Renvoie [{page, text}]."""
    pages = []
    with fitz.open(path) as pdf:
        for i, page in enumerate(pdf, start=1):
            pages.append({"page": i, "text": page.get_text()})
    return pages


def clean_text(text):
    """Nettoyage : cesures, puces, espaces multiples, sauts de ligne parasites."""
    text = text.replace("\u00ad", "").replace("\x0c", " ")
    text = text.replace("\u2022", "-").replace("\t", " ")
    text = re.sub(r"-\n(\w)", r"\1", text)          # mot coupe en fin de ligne
    text = re.sub(r"(?<![.:;!?\n])\n(?!\n|-|\d+\.)", " ", text)  # ligne coupee au milieu d'une phrase
    text = re.sub(r"[ ]{2,}", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


if __name__ == "__main__":
    for d in load_documents():
        pages = extract_pdf_text(d["path"])
        vides = [p["page"] for p in pages if len(p["text"].strip()) < 40]
        print(f"{d['file']} | pages : {len(pages)} | pages quasi vides : {vides}")
    d = load_documents()[0]
    p = extract_pdf_text(d["path"])[3]
    print("\n--- BRUT (500 car.) ---\n", p["text"][:500])
    print("\n--- NETTOYE (500 car.) ---\n", clean_text(p["text"])[:500])
