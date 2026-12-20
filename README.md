# Assistant RAG : créer une entreprise en Tunisie

Mini-projet RAG (module Prompt Engineering & Agentic IA). Application de question-réponse
fondée sur 3 documents officiels, qui répond avec ses sources (document + page).

## Corpus (`data/`, 27 pages)
| Fichier | Source | Année |
|---|---|---|
| `guide_investre_chapitre2.pdf` | Guide Investre, ch. 2 : https://ote.nat.tn/wp-content/uploads/2026/05/guide-investre-chapitre-2.pdf | 2022 |
| `guide_onudi_mashrou3i_extrait.pdf` | Guide ONUDI Mashrou3i, pages 10-13, 16-19 et 44-46 du PDF d'origine (69 p.) : https://downloads.unido.org/ot/46/73/4673937/WENITZKY_AGR_RJH_TUN_2014_120357_001.pdf | 2014 |
| `idaraty_creer_entreprise.pdf` | Fiche Idaraty, consultée le 10/12/2026 : https://idaraty.tn/fr/procedures/creer-mon-entreprise-en-tunisie (texte recomposé, la page imprimée ne contenait que des images) | 2026 |

Le fichier `data/corpus.json` relie chaque PDF à son URL et, pour l'extrait ONUDI, aux numéros de page d'origine (affichés dans les sources).

## Installation
1. Python 3.10+ et [Ollama](https://ollama.com) installé.
2. `ollama pull <modèle d'embedding>` (ex. `nomic-embed-text`) et `ollama pull <modèle LLM>` (ex. `llama3.2`).
3. ```
   python -m venv .venv
   .venv\Scripts\activate        # Windows  (Linux/Mac : source .venv/bin/activate)
   pip install -r requirements.txt
   ```
4. Copier `.env.example` en `.env` et mettre les vrais noms de modèles (`ollama list`). Pour Groq : `LLM_PROVIDER=groq` et `GROQ_API_KEY=...` (jamais sur GitHub).

## Lancement
```
python -m src.loader      # étape 1 : documents et pages
python -m src.parsing     # étape 2 : texte extrait / nettoyé
python -m src.chunking    # étape 3 : chunks + métadonnées
python -m src.indexing    # étapes 4-5 : embeddings + Chroma
python -m src.retrieval "Quel est le capital minimum d'une SA ?"   # étape 6
streamlit run app.py      # interface (étapes 7-8)
python -m tests.run_tests # tests T1-T5 -> tests/resultats_tests.md
```

## Choix techniques
- **PyMuPDF** : extraction rapide du texte avec numéro de page.
- **LangChain RecursiveCharacterTextSplitter** : 800 caractères, chevauchement 120, par page (un chunk ne mélange jamais deux pages, donc la page citée est exacte).
- **Embeddings Ollama** et **Chroma** (distance cosinus, stockage persistant) : tout fonctionne en local.
- **LLM** : Ollama (local) ou Groq. Température 0,1, réponse limitée aux extraits et sources citées `[S1]`, `[S2]`.
- **Information insuffisante** : double garde-fou (score de similarité < `MIN_SCORE`, ou refus du LLM).
- **Historique** : conservé dans la session Streamlit (non utilisé comme contexte du LLM : RAG simple).

## Limites
- Les guides de 2014 et 2022 peuvent se contredire (procédures qui évoluent) ; les sources affichent l'année.
- Le seuil `MIN_SCORE` dépend du modèle d'embedding : à ajuster avec le mode diagnostic.
