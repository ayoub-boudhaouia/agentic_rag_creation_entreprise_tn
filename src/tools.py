"""Les trois outils de l'agent : Documents (RAG), SQL (lecture seule) et Web. Chaque outil renvoie
un dictionnaire {ok, ..., error} et un texte compact (format_*) que l'agent peut lire et citer."""

# --- Descriptions lues par le LLM pour choisir l'outil (a garder precises) ---
TOOL_DESCRIPTIONS = {
    "search_documents": (
        "Cherche dans les 3 documents officiels (guide Investre 2022, guide ONUDI 2014, fiche Idaraty 2026) "
        ": etapes de creation, formes juridiques, capital minimum, nombre d'associes, pieces a fournir, "
        "guichets uniques, explications detaillees. Renvoie des extraits avec document et page."),
    "query_database": (
        "Interroge la base SQL (organismes, procedures, etapes) pour des chiffres et des comptages : "
        "durees des etapes, duree totale d'une procedure, nombre d'etapes par organisme, comparaisons. "
        "Accepte une question en francais, genere et execute un SELECT en lecture seule."),
    "search_web": (
        "Recherche sur le Web des informations externes ou recentes (changements de procedure, actualites, "
        "sites officiels) absentes des documents. Renvoie des resultats avec titre et URL."),
}


# --- Outil 1 : Documents ---------------------------------------------------------------
def search_documents(query, k=6, retriever=None):
    """Recherche vectorielle dans le corpus (reutilise retrieve() du RAG simple)."""
    try:
        if retriever is None:
            from src.retrieval import retrieve as retriever
        hits = retriever(query, k)
    except Exception as e:                                   # Ollama arrete, index vide...
        return {"ok": False, "query": query, "results": [], "error": f"{type(e).__name__}: {e}"}
    results = [{"text": h["text"], "source": h["metadata"]["source"], "page": h["metadata"]["page_origine"],
                "year": h["metadata"]["year"], "url": h["metadata"]["url"], "score": h["score"]}
               for h in hits]
    return {"ok": True, "query": query, "results": results, "error": None}


def format_docs(res, start=1):
    """start : premier numero de reference (les numeros restent uniques pendant toute une question)."""
    if not res["ok"]:
        return f"ERREUR outil documents : {res['error']}"
    if not res["results"]:
        return "Aucun extrait trouve dans les documents."
    return "\n\n".join(f"[D{i}] ({r['source']}, {r['year']}, p.{r['page']}, score {r['score']})\n{r['text']}"
                       for i, r in enumerate(res["results"], start=start))


# --- Outil 2 : SQL (voir src/sql_tool.py) ------------------------------------------------
def query_database(question, llm=None):
    from src.sql_tool import ask_sql
    return ask_sql(question, llm=llm)


def format_sql(res):
    if not res["ok"]:
        return f"ERREUR outil SQL : {res['error']} | requete : {res['sql']}"
    if not res["rows"]:
        return f"Requete executee, aucune ligne. SQL : {res['sql']}"
    lignes = [" | ".join(res["columns"])] + [" | ".join("NULL" if v is None else str(v) for v in row)
                                              for row in res["rows"]]
    return f"SQL : {res['sql']}\n" + "\n".join(lignes)


# --- Outil 3 : Web -----------------------------------------------------------------------
# Deux fournisseurs : "gemini" (Google Search via l'API Gemini, memes acces reseau que le LLM) et
# "ddgs" (DuckDuckGo, sans cle). WEB_PROVIDER dans .env : auto (defaut, gemini puis ddgs) | gemini | ddgs.
import os
import requests


import re as _re
import unicodedata as _ud

_STOP = {"dans", "pour", "avec", "quel", "quelle", "quels", "quelles", "sont", "comment", "entre", "cette",
         "plus", "moins", "combien", "dont", "leur", "leurs", "chez", "vers", "sans", "sous", "aussi"}


def _norm(text):
    return "".join(c for c in _ud.normalize("NFD", text.lower()) if _ud.category(c) != "Mn")


def _relevant(query, result):
    """Ecarte les resultats sans aucun mot de la requete (les moteurs renvoient parfois du bruit)."""
    mots = [m for m in _re.findall(r"[a-z]{4,}", _norm(query)) if m not in _STOP]
    if not mots:
        return True
    texte = _norm(f"{result['title']} {result['snippet']} {result['url']}")
    return any(m in texte for m in mots)


def _valid_url(u):
    """Les resultats web doivent avoir une URL absolue (http/https), sinon la source n'est pas identifiable."""
    return bool(u) and u.startswith(("http://", "https://"))


def _web_gemini(query, post=None):
    """Recherche Web via l'outil google_search de Gemini. Renvoie une synthese et les sources consultees."""
    from src.config import GEMINI_API_KEY, LLM_MODEL
    model = os.getenv("WEB_MODEL", LLM_MODEL)
    from src.net import post_with_retry
    try:
        r = post_with_retry(f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
                            post=post, headers={"x-goog-api-key": GEMINI_API_KEY, "Content-Type": "application/json"},
                            json={"contents": [{"parts": [{"text": query}]}],
                                  "tools": [{"google_search": {}}],
                                  "generationConfig": {"temperature": 0.1}}, timeout=60)
        r.raise_for_status()
        data = r.json()
        from src import usage
        meta = data.get("usageMetadata", {})
        usage.record(1, meta.get("promptTokenCount", 0), meta.get("candidatesTokenCount", 0))
        cand = data["candidates"][0]
        parts = cand.get("content", {}).get("parts", [])
        answer = "".join(p.get("text", "") for p in parts if not p.get("thought")).strip()
        meta = cand.get("groundingMetadata", {})
        sources, vus = [], set()
        for ch in meta.get("groundingChunks", []):
            web = ch.get("web", {})
            if _valid_url(web.get("uri", "")) and web["uri"] not in vus:
                vus.add(web["uri"])
                sources.append({"title": web.get("title", ""), "url": web["uri"], "snippet": ""})
        return {"ok": True, "query": query, "answer": answer, "results": sources,
                "web_queries": meta.get("webSearchQueries", []), "error": None}
    except Exception as e:
        return {"ok": False, "query": query, "answer": "", "results": [], "error": f"{type(e).__name__}: {e}"}


def _web_ddgs(query, max_results=5, searcher=None):
    try:
        if searcher is None:
            from ddgs import DDGS
            try:
                client = DDGS(timeout=20)
            except TypeError:
                client = DDGS()
            searcher = lambda q, n: client.text(q, region="fr-fr", max_results=n)
        raw = searcher(query, max_results)
    except Exception as e:                                   # reseau, limite de requetes...
        return {"ok": False, "query": query, "answer": "", "results": [], "error": f"{type(e).__name__}: {e}"}
    results = [{"title": r.get("title", ""), "url": r.get("href") or r.get("url", ""),
                "snippet": r.get("body") or r.get("snippet", "")} for r in (raw or [])]
    results = [r for r in results if _valid_url(r["url"]) and _relevant(query, r)]   # liens relatifs et bruit ecartes
    return {"ok": True, "query": query, "answer": "", "results": results, "error": None}


def search_web(query, max_results=5, provider=None, searcher=None, gemini_post=None):
    """Recherche Web avec repli automatique d'un fournisseur a l'autre. Renvoie toujours les URL consultees."""
    provider = provider or os.getenv("WEB_PROVIDER", "auto")
    ordre = ["gemini", "ddgs"] if provider == "auto" else [provider]
    if searcher is not None:                                 # fonction de recherche injectee (tests)
        ordre = ["ddgs"]
    erreurs = []
    for p in ordre:
        res = _web_gemini(query, gemini_post) if p == "gemini" else _web_ddgs(query, max_results, searcher)
        if res["ok"] and (res["results"] or res["answer"]):
            res["provider"] = p
            return res
        erreurs.append(f"{p} : {res['error'] or 'aucun resultat'}")
    return {"ok": False, "query": query, "answer": "", "results": [], "error": " | ".join(erreurs)}


def format_web(res, start=1):
    if not res["ok"]:
        return f"ERREUR outil web : {res['error']}"
    if not res["results"] and not res["answer"]:
        return "Aucun resultat web."
    texte = f"(source : recherche web, fournisseur {res.get('provider', '?')})\n"
    if res["answer"]:
        texte += f"Synthese web : {res['answer']}\n"
    texte += "\n".join(f"[W{i}] {r['title']} - {r['url']}" + (f"\n{r['snippet']}" if r["snippet"] else "")
                       for i, r in enumerate(res["results"], start=start))
    return texte.strip()


if __name__ == "__main__":
    import sys
    outil = sys.argv[1] if len(sys.argv) > 1 else "docs"
    q = " ".join(sys.argv[2:]) or "Quel est le capital minimum d'une societe anonyme ?"
    if outil == "docs":
        print(format_docs(search_documents(q)))
    elif outil == "sql":
        print(format_sql(query_database(q)))
    elif outil == "web":
        print(format_web(search_web(q)))
    else:
        print("Usage : python -m src.tools [docs|sql|web] \"question\"")
