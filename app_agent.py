"""Interface Streamlit de l'Agentic RAG : conversation avec memoire, sources citees, trace de l'agent,
mesures (appels LLM, tokens, temps) et bascule vers le RAG simple pour comparer."""
import time
import uuid

import streamlit as st

from src import usage
from src.agent import ALL_TOOL_NAMES, run_agent

st.set_page_config(page_title="Agentic RAG - création d'entreprise en Tunisie", page_icon="🤖", layout="wide")

OUTILS = {"search_documents": "Documents (RAG)", "query_database": "Base SQL", "search_web": "Recherche Web"}
MODES = ["Agentic RAG (agent + outils)", "RAG simple (référence)"]


def nouvelle_conversation():
    st.session_state.thread_id = str(uuid.uuid4())      # nouvelle memoire de conversation
    st.session_state.history = []


if "thread_id" not in st.session_state:
    nouvelle_conversation()


def run_simple(question, k=6):
    """RAG simple (projet precedent) : une recherche, un appel LLM, pas de decision."""
    from src.generation import generate_answer
    from src.retrieval import retrieve
    u0, t0 = usage.snapshot(), time.time()
    hits = retrieve(question, k)
    res = generate_answer(question, hits)
    d = usage.delta(u0)
    cites = [f"{s['source']}, p.{s['page']} (similarité {s['score']})" for s in res["sources"]]
    return {"answer": res["answer"], "sources_cited": cites, "sources": [], "trace": [],
            "total_llm_calls": d["calls"], "total_tokens": d["input"] + d["output"],
            "seconds": round(time.time() - t0, 2), "tools_used": ["retrieve"], "error": False}


with st.sidebar:
    st.header("Paramètres")
    mode = st.radio("Mode", MODES)
    agentique = mode == MODES[0]
    outils = st.multiselect("Sources autorisées", ALL_TOOL_NAMES, default=ALL_TOOL_NAMES,
                            format_func=lambda n: OUTILS[n], disabled=not agentique)
    reflection = st.toggle("Reflection (vérification de la réponse)", value=True, disabled=not agentique)
    trace_ouverte = st.toggle("Afficher la trace de l'agent", value=True, disabled=not agentique)
    st.caption("La mémoire de conversation est active : posez des questions de suivi.")
    if st.button("Nouvelle conversation"):
        nouvelle_conversation()
        st.rerun()

st.title("🤖 Agentic RAG : créer une entreprise en Tunisie")
st.caption("Un agent choisit entre trois sources : documents officiels, base SQL et recherche Web.")


def render(e):
    st.markdown(e["answer"])
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Appels LLM", e["total_llm_calls"])
    c2.metric("Tokens", e["total_tokens"])
    c3.metric("Temps (s)", e["seconds"])
    c4.metric("Outils", len(e["tools_used"]))
    if e["sources_cited"]:
        st.markdown("**Sources citées :**")
        for s in e["sources_cited"]:
            st.markdown(f"- {s}")
    if e["trace"]:
        with st.expander("Trace de l'agent (décisions, outils, observations)", expanded=e.get("trace_ouverte", False)):
            for i, t in enumerate(e["trace"], start=1):
                if t["type"] == "decision":
                    st.markdown(f"**{i}. Décision du LLM** ({t['seconds']} s) : `{t['action']}`")
                elif t["type"] == "outil":
                    st.markdown(f"**{i}. Outil `{t['tool']}`** ({t['seconds']} s) : arguments `{t['args']}`")
                    st.code(t["observation"], language=None)
                elif t["type"] == "reflection":
                    st.markdown(f"**{i}. Reflection** ({t['seconds']} s) : {t['action']}")
                    for c in t.get("unsupported_claims", []):
                        st.markdown(f"   - non appuyé : {c}")
                else:
                    st.markdown(f"**{i}. {t['type'].capitalize()}** : {t['action']}")
    autres = [s for s in dict.fromkeys(e["sources"]) if s not in e["sources_cited"]]
    if autres:
        with st.expander(f"Autres sources consultées, non citées ({len(autres)})"):
            for s in autres:
                st.markdown(f"- {s}")


for e in st.session_state.history:
    with st.chat_message("user"):
        st.write(e["question"])
    with st.chat_message("assistant"):
        st.caption(e["mode"])
        render(e)

question = st.chat_input("Posez votre question sur la création d'entreprise en Tunisie...")
if question:
    with st.chat_message("user"):
        st.write(question)
    with st.chat_message("assistant"):
        with st.spinner("Réflexion de l'agent..." if agentique else "Recherche et génération..."):
            if agentique:
                res = run_agent(question, thread_id=st.session_state.thread_id, reflection=reflection,
                                tools=outils or None)
            else:
                res = run_simple(question)
        entry = {"question": question, "mode": mode, "trace_ouverte": trace_ouverte, **res}
        st.caption(mode)
        render(entry)
    st.session_state.history.append(entry)
