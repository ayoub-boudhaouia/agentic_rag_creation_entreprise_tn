"""Compteur global des appels au LLM et des tokens faits HORS du graphe de l'agent
(generation du SQL, recherche web via Gemini, RAG simple). Sert a l'etude comparative."""
USAGE = {"calls": 0, "input": 0, "output": 0}


def record(calls=1, tokens_in=0, tokens_out=0):
    USAGE["calls"] += calls
    USAGE["input"] += tokens_in
    USAGE["output"] += tokens_out


def snapshot():
    return dict(USAGE)


def delta(since):
    return {k: USAGE[k] - since[k] for k in USAGE}
