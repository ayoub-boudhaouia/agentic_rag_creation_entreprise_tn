"""Tests de l'outil SQL : securite (lecture seule), jointures, agregations, generation avec LLM factice."""
import sqlite3
from src.sql_tool import validate_select, run_sql_readonly, ask_sql, DB_PATH


def test_requetes_interdites():
    for q in ["DROP TABLE etapes", "DELETE FROM etapes", "INSERT INTO organismes VALUES (1)",
              "UPDATE etapes SET ordre = 9", "SELECT 1; DROP TABLE etapes", "PRAGMA table_info(etapes)",
              "ATTACH DATABASE 'x.db' AS x", "SELECT * FROM etapes; SELECT 1"]:
        ok, raison = validate_select(q)
        assert not ok, f"devrait etre refusee : {q}"
        print("refusee :", q, "->", raison)


def test_ecriture_impossible_meme_si_la_validation_est_contournee():
    con = sqlite3.connect(f"file:{DB_PATH.as_posix()}?mode=ro", uri=True)
    try:
        con.execute("DELETE FROM etapes")
        raise AssertionError("l'ecriture aurait du echouer")
    except sqlite3.OperationalError as e:
        print("ecriture bloquee par la base :", e)
    con.close()


def test_filtre_et_aggregation():
    r = run_sql_readonly("SELECT SUM(duree_jours) AS total FROM etapes WHERE procedure_id = 1")
    assert r["ok"] and r["rows"] == [(23,)], r
    r = run_sql_readonly("SELECT duree_totale_jours FROM procedures WHERE id = 1")
    assert r["rows"] == [(23,)]          # coherent avec la somme des etapes


def test_jointure_et_groupement():
    r = run_sql_readonly("""SELECT o.sigle, COUNT(*) AS nb_etapes
                            FROM etapes e JOIN organismes o ON o.id = e.organisme_id
                            GROUP BY o.sigle ORDER BY nb_etapes DESC, o.sigle""")
    assert r["ok"] and r["rows"][0][0] in ("APII", "CNSS", "Douane", "RNE")
    print(r["rows"])
    r = run_sql_readonly("""SELECT e.libelle, e.duree_jours FROM etapes e
                            JOIN procedures p ON p.id = e.procedure_id
                            WHERE p.annee_source = 2026 AND e.duree_jours >= 5 ORDER BY e.ordre""")
    assert r["rows"] == [("Publication au JORT", 10), ("Officialisation du compte bancaire", 5)], r


def test_generation_avec_llm_factice_et_correction():
    reponses = iter(["```sql\nSELECT SUM(duree_jour) FROM etapes WHERE procedure_id = 1;\n```",   # colonne fausse
                     "SELECT SUM(duree_jours) FROM etapes WHERE procedure_id = 1"])               # corrigee
    r = ask_sql("Quelle est la duree totale du parcours Idaraty ?", llm=lambda p: next(reponses))
    assert r["ok"] and r["rows"] == [(23,)], r


def test_limite_de_lignes():
    r = run_sql_readonly("SELECT * FROM etapes")
    assert r["ok"] and len(r["rows"]) == 22


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn(); print("OK ", name)
