"""Tests T1-T5 de la fiche-reponse : lance les 5 questions et ecrit tests/resultats_tests.md."""
import re
from pathlib import Path
from src.retrieval import retrieve
from src.generation import generate_answer
from src.config import TOP_K, DATA_DIR
from src.parsing import extract_pdf_text
from src.loader import load_documents

TESTS = [
    {"id": "T1 : explicite",
     "q": "Quel est le capital minimum et le nombre minimum d'associés pour une société anonyme ?",
     "attendu": "Capital minimum de 5000 dinars et au moins 7 associés (guide ONUDI).",
     "mots_cles": ["5000", "7 associés"], "source_attendue": "ONUDI"},
    {"id": "T2 : explicite",
     "q": "Sous quel délai un promoteur individuel obtient-il son matricule fiscal si l'activité n'est pas soumise à autorisation préalable ?",
     "attendu": "Dans un délai de 7 jours à compter du dépôt de la déclaration (guide ONUDI).",
     "mots_cles": ["sept", "7"], "source_attendue": "ONUDI"},
    {"id": "T3 : multi-passages",
     "q": "Quelles sont les étapes pour créer une SARL, de la réservation du nom jusqu'aux démarches après la constitution ?",
     "attendu": "Réservation du nom au RNE, déclaration d'investissement, rendez-vous, dépôt au Guichet Unique APII, bénéficiaire effectif, puis inspection du travail, CNSS, code en douane (guide Investre).",
     "mots_cles": ["RNE", "Guichet Unique", "CNSS"], "source_attendue": "Investre"},
    {"id": "T4 : reformulation",
     "q": "Mon projet coûte 10 millions de dinars : à quel guichet unique dois-je m'adresser pour constituer ma société ?",
     "attendu": "Aux services de l'APII (projet de moins de 15 millions de dinars) (guide Investre).",
     "mots_cles": ["APII", "15"], "source_attendue": "Investre"},
    {"id": "T5 : absente",
     "q": "Comment liquider ou dissoudre une société en Tunisie ?",
     "attendu": "Refus attendu (information absente du corpus).",
     "mots_cles": [], "source_attendue": None},
]


def corpus_contient(mots):
    """Verifie qu'aucun mot n'apparait dans le texte brut du corpus (preuve d'absence pour T5)."""
    trouves = {}
    for d in load_documents():
        txt = " ".join(p["text"] for p in extract_pdf_text(d["path"])).lower()
        for m in mots:
            if m in txt:
                trouves.setdefault(m, []).append(d["file"])
    return trouves


def run_all_tests():
    lignes = ["# Résultats des tests (à relire et à valider manuellement avant la fiche)\n"]
    absence = corpus_contient(["liquidation", "liquider", "dissolution", "dissoudre"])
    lignes.append(f"Vérification d'absence pour T5 (mots-clés dans le corpus) : {absence or 'aucune occurrence'}\n")
    for t in TESTS:
        hits = retrieve(t["q"], TOP_K)
        res = generate_answer(t["q"], hits)
        texte_hits = " ".join(h["text"] for h in hits).lower()
        pertinent = ("à vérifier" if not t["mots_cles"] else
                     "Oui" if all(m.lower() in texte_hits for m in t["mots_cles"]) else
                     "Partiel" if any(m.lower() in texte_hits for m in t["mots_cles"]) else "Non")
        if t["source_attendue"]:
            ok = any(t["source_attendue"] in s["source"] for s in res["sources"])
            src_ok = "Oui" if ok else "Non"
        else:
            src_ok = "Oui (aucune source)" if not res["sources"] else "Non (sources affichées)"
        srcs = "; ".join(f"{s['source']} p.{s['page']}" for s in res["sources"]) or "aucune"
        lignes += [f"## {t['id']}", f"- **Question** : {t['q']}", f"- **Réponse attendue** : {t['attendu']}",
                   f"- **Réponse générée** : {res['answer']}", f"- **Retrieval pertinent ?** {pertinent} (indicatif)",
                   f"- **Sources correctes ?** {src_ok} (indicatif)", f"- **Sources affichées** : {srcs}",
                   "- **Top-k récupérés** : " + " | ".join(f"{h['metadata']['file']} p.{h['metadata']['page_origine']} ({h['score']})" for h in hits), ""]
    out = Path(__file__).parent / "resultats_tests.md"
    out.write_text("\n".join(lignes), encoding="utf-8")
    print("\n".join(lignes))
    print(f"\n-> écrit dans {out}")


if __name__ == "__main__":
    run_all_tests()
