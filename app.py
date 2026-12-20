"""Interface Streamlit : question, reponse, sources, mode diagnostic, historique de session."""
import streamlit as st
from src.config import TOP_K, MIN_SCORE, EMBED_MODEL, LLM_PROVIDER, LLM_MODEL
from src.indexing import get_collection, build_index
from src.retrieval import retrieve
from src.generation import generate_answer

st.set_page_config(page_title="Assistant creation d'entreprise - Tunisie", page_icon="📄")
st.title("📄 Assistant : créer une entreprise en Tunisie")
st.caption("RAG sur 3 documents officiels : guide Investre (2022), guide ONUDI (2014), fiche Idaraty (2026).")

if "history" not in st.session_state:
    st.session_state.history = []

with st.sidebar:
    st.header("Paramètres")
    k = st.slider("Top-k (chunks récupérés)", 1, 8, TOP_K)
    diag = st.toggle("Mode diagnostic (afficher les chunks)", value=False)
    st.caption(f"Embeddings : {EMBED_MODEL}\n\nLLM : {LLM_PROVIDER} / {LLM_MODEL}\n\nSeuil de similarité : {MIN_SCORE}")
    n = get_collection().count()
    st.metric("Vecteurs indexés", n)
    if st.button("(Ré)indexer le corpus"):
        with st.spinner("Calcul des embeddings..."):
            st.success(build_index())
        st.rerun()
    if st.button("Effacer l'historique"):
        st.session_state.history = []
        st.rerun()


def render(entry):
    st.markdown(entry["answer"])
    if entry["sources"]:
        st.markdown("**Sources :**")
        for s in entry["sources"]:
            st.markdown(f"- [{s['ref']}] {s['source']}, page {s['page']} (similarité {s['score']}) - [lien]({s['url']})")
    if entry.get("diag"):
        with st.expander("Diagnostic : chunks récupérés"):
            for h in entry["diag"]:
                m = h["metadata"]
                st.markdown(f"**{m['source']} - p.{m['page_origine']}** - score {h['score']}")
                st.text(h["text"])


for e in st.session_state.history:
    with st.chat_message("user"):
        st.write(e["question"])
    with st.chat_message("assistant"):
        render(e)

question = st.chat_input("Posez votre question sur la création d'entreprise...")
if question:
    if get_collection().count() == 0:
        st.error("Index vide : cliquez d'abord sur « (Ré)indexer le corpus » dans la barre latérale.")
    else:
        with st.chat_message("user"):
            st.write(question)
        with st.chat_message("assistant"):
            with st.spinner("Recherche et génération..."):
                hits = retrieve(question, k)
                result = generate_answer(question, hits)
            entry = {"question": question, **result, "diag": hits if diag else None}
            render(entry)
        st.session_state.history.append(entry)
