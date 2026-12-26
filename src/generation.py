"""Etapes 7 et 8 du RAG simple - prompt et generation avec sources (reutilise aussi par l'outil SQL)."""
import re
import requests
from src.config import (OLLAMA_URL, LLM_PROVIDER, LLM_MODEL, GROQ_API_KEY, GEMINI_API_KEY, MIN_SCORE, OLLAMA_OPTIONS)
from src import usage
from src.net import post_with_retry

NO_INFO_TOKEN = "INFORMATION_INSUFFISANTE"
NO_INFO_MESSAGE = ("Information insuffisante : les documents du corpus ne permettent pas de "
                   "repondre a cette question.")

PROMPT_TEMPLATE = """Tu es un assistant sur la creation d'entreprise en Tunisie.
Reponds a la QUESTION uniquement a partir des EXTRAITS ci-dessous, en francais, par des phrases completes.
Regles :
- Ne commence jamais par "Selon [S1]" : place la reference [S1], [S2]... entre crochets a la fin de la phrase concernee.
- N'ajoute aucun detail absent des extraits (pas de nom developpe d'un sigle, pas de chiffre invente).
- Si un extrait liste plusieurs lieux, organismes ou options, cite-les TOUS : ne choisis jamais l'un d'eux a la place de l'utilisateur.
- Quand la question donne un chiffre et qu'un extrait fixe des seuils, compare-les soigneusement (inferieur ou superieur) avant de conclure.
- Ne cite jamais le nom du document ni la page dans la phrase : utilise seulement [S1], [S2]...
- Pour une procedure, recopie les etapes dans l'ordre du texte (avant, pendant, apres la constitution), sans ajouter d'etape qui ne figure pas dans les extraits.
- Prefere l'extrait le plus recent quand plusieurs documents decrivent la meme procedure, et signale une difference seulement si deux extraits se contredisent sur le meme point.
- Si les extraits ne contiennent pas l'information, reponds exactement : {no_info}
N'utilise jamais tes connaissances generales.

EXTRAITS :
{context}

QUESTION : {question}
REPONSE :"""


def build_prompt(question, hits):
    """Etape 7 : construit le prompt a partir de la question et des chunks recuperes."""
    blocks = []
    for i, h in enumerate(hits, start=1):
        m = h["metadata"]
        blocks.append(f"[S{i}] ({m['source']}, {m['year']}, p.{m['page_origine']})\n{h['text']}")
    return PROMPT_TEMPLATE.format(no_info=NO_INFO_TOKEN, context="\n\n".join(blocks), question=question)


def call_llm(prompt):
    """Appelle le LLM choisi (Ollama local, Groq ou Gemini). Les appels et tokens Gemini sont comptes."""
    messages = [{"role": "user", "content": prompt}]

    if LLM_PROVIDER == "gemini":
        r = post_with_retry(
            f"https://generativelanguage.googleapis.com/v1beta/models/{LLM_MODEL}:generateContent",
            headers={"x-goog-api-key": GEMINI_API_KEY, "Content-Type": "application/json"},
            json={"contents": [{"parts": [{"text": prompt}]}]}, timeout=180)
        r.raise_for_status()
        data = r.json()
        meta = data.get("usageMetadata", {})
        usage.record(1, meta.get("promptTokenCount", 0), meta.get("candidatesTokenCount", 0))
        cand = data["candidates"][0]
        parts = cand.get("content", {}).get("parts", [])
        text = "".join(p.get("text", "") for p in parts if not p.get("thought")).strip()
        if not text:
            raise RuntimeError(f"Reponse Gemini vide : {cand.get('finishReason')}")
        return text

    if LLM_PROVIDER == "groq":
        from groq import Groq
        r = Groq(api_key=GROQ_API_KEY).chat.completions.create(
            model=LLM_MODEL, messages=messages, temperature=0.1)
        u = getattr(r, "usage", None)
        usage.record(1, getattr(u, "prompt_tokens", 0), getattr(u, "completion_tokens", 0))
        return r.choices[0].message.content.strip()

    r = requests.post(f"{OLLAMA_URL}/api/chat",
                      json={"model": LLM_MODEL, "messages": messages, "stream": False,
                            "options": {"temperature": 0.1, **OLLAMA_OPTIONS}}, timeout=600)
    r.raise_for_status()
    d = r.json()
    usage.record(1, d.get("prompt_eval_count", 0), d.get("eval_count", 0))
    return d["message"]["content"].strip()


def normalize_answer(raw):
    """Uniformise les references ((S4) -> [S4]) et retire un 'Selon [S2],' en debut de reponse."""
    raw = re.sub(r"\(\s*S(\d+)\s*\)", r"[S\1]", raw)
    raw = re.sub(r"^\s*(Selon|D'apr(?:e|è)s)\s+\[S\d+\]\s*,?\s*", "", raw)
    return raw[:1].upper() + raw[1:] if raw else raw


def generate_answer(question, hits):
    """Etape 8 : genere la reponse. Renvoie {answer, sources, insufficient, prompt}."""
    # Garde-fou 1 : aucun chunk assez proche -> on ne sollicite meme pas le LLM
    if not hits or max(h["score"] for h in hits) < MIN_SCORE:
        return {"answer": NO_INFO_MESSAGE, "sources": [], "insufficient": True, "prompt": None}
    prompt = build_prompt(question, hits)
    raw = call_llm(prompt)
    # Garde-fou 2 : le LLM juge lui-meme que le contexte ne suffit pas
    if NO_INFO_TOKEN in raw:
        return {"answer": NO_INFO_MESSAGE, "sources": [], "insufficient": True, "prompt": prompt}
    answer = normalize_answer(raw)
    cited = sorted({int(n) for n in re.findall(r"\[S(\d+)\]", answer) if 1 <= int(n) <= len(hits)})
    used = [(n, hits[n - 1]) for n in cited] or list(enumerate(hits, start=1))
    sources, vus = [], set()
    for n, h in used:                                 # une seule ligne par (document, page)
        cle = (h["metadata"]["source"], h["metadata"]["page_origine"])
        if cle not in vus:
            vus.add(cle)
            sources.append({"ref": f"S{n}", "source": cle[0], "page": cle[1],
                            "url": h["metadata"]["url"], "score": h["score"]})
    return {"answer": answer, "sources": sources, "insufficient": False, "prompt": prompt}
