"""Etape 6 - Retrieval : vectorise la question et recupere les Top-k chunks."""
from src.config import TOP_K
from src.indexing import embed_texts, get_collection


def retrieve(question, k=TOP_K):
    """Renvoie les k chunks les plus proches : [{id, text, metadata, score}], score = similarite cosinus."""
    col = get_collection()
    if col.count() == 0:
        return []
    q_vec = embed_texts([question])[0]
    res = col.query(query_embeddings=[q_vec], n_results=k,
                    include=["documents", "metadatas", "distances"])
    hits = []
    for i in range(len(res["ids"][0])):
        hits.append({"id": res["ids"][0][i], "text": res["documents"][0][i],
                     "metadata": res["metadatas"][0][i],
                     "score": round(1 - res["distances"][0][i], 4)})
    return hits


if __name__ == "__main__":
    import sys
    q = " ".join(sys.argv[1:]) or "Quel est le capital minimum d'une societe anonyme ?"
    for h in retrieve(q):
        m = h["metadata"]
        print(f"[{h['score']:.3f}] {m['source']} - p.{m['page_origine']}\n   {h['text'][:200]}\n")
