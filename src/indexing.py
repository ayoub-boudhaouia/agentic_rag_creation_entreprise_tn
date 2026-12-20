"""Etapes 4 et 5 - Embeddings (Ollama) et indexation/stockage dans Chroma."""
import requests
import chromadb
from src.config import OLLAMA_URL, EMBED_MODEL, CHROMA_DIR, COLLECTION, OLLAMA_OPTIONS
from src.chunking import split_documents


def embed_texts(texts, batch_size=16):
    """Calcule les embeddings via l'API Ollama. Repli : un texte à la fois si le lot échoue."""
    vectors = []
    for i in range(0, len(texts), batch_size):
        batch = texts[i:i + batch_size]
        r = requests.post(f"{OLLAMA_URL}/api/embed",
                          json={"model": EMBED_MODEL, "input": batch, "options": OLLAMA_OPTIONS}, timeout=300)
        if r.ok:
            vectors.extend(r.json()["embeddings"])
            continue
        print("Erreur Ollama /api/embed :", r.status_code, r.text[:300])
        for t in batch:
            r2 = requests.post(f"{OLLAMA_URL}/api/embeddings",
                               json={"model": EMBED_MODEL, "prompt": t, "options": OLLAMA_OPTIONS}, timeout=300)
            if not r2.ok:
                raise RuntimeError(f"Ollama refuse le texte : {r2.status_code} {r2.text[:300]}")
            vectors.append(r2.json()["embedding"])
    return vectors


def get_collection(create=False):
    """Ouvre (ou recree) la collection Chroma persistante, distance cosinus."""
    client = chromadb.PersistentClient(path=str(CHROMA_DIR))
    if create:
        try:
            client.delete_collection(COLLECTION)
        except Exception:
            pass
        return client.create_collection(COLLECTION, metadata={"hnsw:space": "cosine"})
    return client.get_or_create_collection(COLLECTION, metadata={"hnsw:space": "cosine"})


def build_index():
    """Decoupe le corpus, calcule les embeddings et indexe les vecteurs. Renvoie un resume."""
    chunks = split_documents()
    vectors = embed_texts([c["text"] for c in chunks])
    col = get_collection(create=True)
    col.add(ids=[c["id"] for c in chunks],
            documents=[c["text"] for c in chunks],
            metadatas=[c["metadata"] for c in chunks],
            embeddings=vectors)
    return {"n_chunks": len(chunks), "n_vectors": col.count(),
            "dimension": len(vectors[0]), "model": EMBED_MODEL,
            "store": "Chroma (index HNSW, distance cosinus)"}


if __name__ == "__main__":
    print(build_index())
