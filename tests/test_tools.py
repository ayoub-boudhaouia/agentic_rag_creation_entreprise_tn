"""Tests des outils avec des fonctions factices (sans Ollama ni acces Internet)."""
from src.tools import (search_documents, format_docs, search_web, format_web,
                       query_database, format_sql, TOOL_DESCRIPTIONS)


def faux_retriever(q, k):
    return [{"text": "SA : 5000 Dinars, 7 associes au moins.", "score": 0.85,
             "metadata": {"source": "Guide ONUDI", "page_origine": 11, "year": 2014, "url": "http://x"}}]


def test_documents_ok():
    r = search_documents("capital SA", retriever=faux_retriever)
    assert r["ok"] and r["results"][0]["page"] == 11
    print(format_docs(r))


def test_documents_erreur_ollama_arrete():
    def casse(q, k): raise ConnectionError("Ollama arrete")
    r = search_documents("x", retriever=casse)
    assert not r["ok"] and "ConnectionError" in r["error"]
    assert format_docs(r).startswith("ERREUR")


def test_web_ok_et_sources():
    faux = lambda q, n: [{"title": "APII", "href": "https://tunisieindustrie.nat.tn", "body": "Guichet unique"}]
    r = search_web("guichet unique APII", searcher=faux)
    assert r["ok"] and r["results"][0]["url"].startswith("https://")
    print(format_web(r))


def test_web_erreur_reseau():
    def casse(q, n): raise TimeoutError("pas de reseau")
    r = search_web("x", searcher=casse)
    assert not r["ok"] and "TimeoutError" in r["error"]


class FausseReponse:
    def __init__(self, data): self._d = data
    def raise_for_status(self): pass
    def json(self): return self._d


def test_web_gemini_synthese_et_sources():
    data = {"candidates": [{"content": {"parts": [{"text": "Le RNE permet la creation en ligne."}]},
                            "groundingMetadata": {"webSearchQueries": ["rne creation en ligne"],
                                "groundingChunks": [{"web": {"uri": "https://exemple.tn/a", "title": "exemple.tn"}},
                                                    {"web": {"uri": "https://exemple.tn/a", "title": "exemple.tn"}},
                                                    {"web": {"uri": "https://rne.tn/b", "title": "rne.tn"}}]}}]}
    import src.config as _c  # noqa: F401  (fournit GEMINI_API_KEY et LLM_MODEL)
    r = search_web("rne en ligne", provider="gemini", gemini_post=lambda *a, **k: FausseReponse(data))
    assert r["ok"] and len(r["results"]) == 2 and r["answer"].startswith("Le RNE")   # doublon retire
    assert r["provider"] == "gemini"
    print(format_web(r))


def test_web_repli_vers_ddgs_si_gemini_echoue():
    def gemini_casse(*a, **k): raise TimeoutError("gemini indisponible")
    faux = lambda q, n: [{"title": "APII", "href": "https://tunisieindustrie.nat.tn", "body": "x"}]
    import src.tools as T
    res_g = T._web_gemini("q", post=gemini_casse)
    assert not res_g["ok"] and "TimeoutError" in res_g["error"]
    r = search_web("q", provider="ddgs", searcher=faux)
    assert r["ok"] and r["provider"] == "ddgs"


def test_web_urls_relatives_ecartees():
    faux = lambda q, n: [{"title": "Redirection", "href": "/go/v1/AbCdEf", "body": "x"},
                         {"title": "APII", "href": "https://tunisieindustrie.nat.tn", "body": "y"}]
    r = search_web("q", provider="ddgs", searcher=faux)
    assert [x["url"] for x in r["results"]] == ["https://tunisieindustrie.nat.tn"]


def test_web_bruit_ecarte():
    faux = lambda q, n: [{"title": "Letter to Jensen Huang - banking.senate.gov", "href": "https://senate.gov/x", "body": "NVIDIA 2026"},
                         {"title": "Past rates: 2026 VA pension rates", "href": "https://va.gov/y", "body": "veterans"},
                         {"title": "SA | Societe Anonyme Tunisie - Proservy", "href": "https://proservy.com/sa", "body": "capital minimum"}]
    r = search_web("capital minimum societe anonyme tunisie 2024 OR 2025 OR 2026", provider="ddgs", searcher=faux)
    assert [x["url"] for x in r["results"]] == ["https://proservy.com/sa"]


def test_nouvelle_tentative_apres_429():
    from src.net import post_with_retry
    import src.net as N
    N.time.sleep = lambda s: None                         # pas d'attente reelle dans les tests
    class R:
        def __init__(self, code): self.status_code = code
    reponses = iter([R(429), R(429), R(200)])
    r = post_with_retry("http://x", post=lambda url, **kw: next(reponses))
    assert r.status_code == 200
    reponses = iter([R(429)] * 5)
    assert post_with_retry("http://x", retries=1, post=lambda url, **kw: next(reponses)).status_code == 429


def test_sql_via_outil():
    r = query_database("duree Idaraty", llm=lambda p: "SELECT duree_totale_jours FROM procedures WHERE id = 1")
    assert r["ok"] and r["rows"] == [(23,)]
    print(format_sql(r))


def test_descriptions_des_trois_outils():
    assert set(TOOL_DESCRIPTIONS) == {"search_documents", "query_database", "search_web"}


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn(); print("OK ", name)
