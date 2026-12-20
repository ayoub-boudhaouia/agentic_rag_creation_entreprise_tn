"""Etape 3 - Chunking & metadonnees : decoupage par page avec RecursiveCharacterTextSplitter."""
from langchain_text_splitters import RecursiveCharacterTextSplitter
from src.config import CHUNK_SIZE, CHUNK_OVERLAP, MIN_PAGE_CHARS
from src.loader import load_documents
from src.parsing import extract_pdf_text, clean_text


def split_documents(docs=None):
    """Decoupe chaque page en chunks (jamais a cheval sur deux pages) et attache les metadonnees."""
    docs = docs or load_documents()
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=CHUNK_SIZE, chunk_overlap=CHUNK_OVERLAP,
        separators=["\n\n", "\n", ". ", " ", ""])
    chunks = []
    for d in docs:
        origine = d.get("pages_origine")
        for page in extract_pdf_text(d["path"]):
            text = clean_text(page["text"])
            if len(text) < MIN_PAGE_CHARS:
                continue                      # couverture / page sans contenu
            for j, piece in enumerate(splitter.split_text(text)):
                chunks.append({
                    "id": f"{d['file']}::p{page['page']}::c{j}",
                    "text": piece,
                    "metadata": {
                        "source": d["title"],
                        "file": d["file"],
                        "page": page["page"],                                   # page dans le PDF du corpus
                        "page_origine": origine[page["page"] - 1] if origine else page["page"],
                        "chunk_index": j,
                        "year": d["year"],
                        "url": d["url"],
                    }})
    return chunks


if __name__ == "__main__":
    chunks = split_documents()
    print(f"chunk_size={CHUNK_SIZE} chunk_overlap={CHUNK_OVERLAP} (caracteres) -> {len(chunks)} chunks")
    for c in (chunks[5], chunks[len(chunks) // 2]):
        print("\n", c["id"], "\n", c["metadata"], "\n", c["text"][:400])
