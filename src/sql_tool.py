"""Outil SQL (lecture seule) : schema, validation, execution et generation de requetes SQL."""
import re
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DB_PATH = ROOT / "db" / "creation_entreprise.sqlite"
MAX_ROWS = 50

FORBIDDEN = ("insert", "update", "delete", "drop", "alter", "create", "replace", "attach",
             "detach", "pragma", "vacuum", "reindex", "truncate", "grant", "revoke")

SCHEMA_DESCRIPTION = """Base SQLite sur la creation d'entreprise en Tunisie (3 tables) :

organismes(id, sigle, role, source_doc, source_page)
  -- institutions : APII, TIA, APIA, RNE, CNSS, JORT, Inspection du travail, Douane, Banque

procedures(id, nom, annee_source, duree_totale_jours, precision_duree, source_doc)
  -- 4 procedures : 1 = parcours Idaraty (2026, 23 jours = somme des etapes),
     2 = constitution SARL/SUARL (Investre 2022, pas de duree),
     3 et 4 = promoteur individuel (ONUDI 2014, delai maximal de 7 ou 21 jours)

etapes(id, procedure_id -> procedures.id, ordre, libelle, organisme_id -> organismes.id,
       duree_jours, source_page)
  -- organisme_id et duree_jours peuvent etre NULL (information absente du document)
  -- ne jamais additionner duree_jours des procedures 3 et 4 (leurs etapes n'ont pas de duree)
"""


def _clean(sql):
    sql = re.sub(r"--[^\n]*", " ", sql)               # commentaires de ligne
    sql = re.sub(r"/\*.*?\*/", " ", sql, flags=re.S)  # commentaires de bloc
    return sql.strip().rstrip(";").strip()


def validate_select(sql):
    """Renvoie (True, requete_nettoyee) si la requete est un SELECT unique, sinon (False, raison)."""
    q = _clean(sql)
    if not q:
        return False, "requete vide"
    if ";" in q:
        return False, "une seule instruction SQL est autorisee"
    if not re.match(r"(?is)^(select|with)\b", q):
        return False, "seules les requetes SELECT sont autorisees (lecture seule)"
    sans_texte = re.sub(r"'[^']*'", "''", q)           # ignore le contenu des chaines
    for mot in FORBIDDEN:
        if re.search(rf"\b{mot}\b", sans_texte, flags=re.I):
            return False, f"mot-cle interdit : {mot.upper()}"
    return True, q


def run_sql_readonly(sql, db_path=DB_PATH):
    """Execute un SELECT en lecture seule. Renvoie {ok, sql, columns, rows, error}."""
    ok, q = validate_select(sql)
    if not ok:
        return {"ok": False, "sql": sql, "columns": [], "rows": [], "error": q}
    try:
        con = sqlite3.connect(f"file:{Path(db_path).as_posix()}?mode=ro", uri=True)
        con.execute("PRAGMA query_only = ON")
        cur = con.execute(q)
        columns = [c[0] for c in cur.description]
        rows = cur.fetchmany(MAX_ROWS)
        con.close()
        return {"ok": True, "sql": q, "columns": columns, "rows": rows, "error": None}
    except sqlite3.Error as e:
        return {"ok": False, "sql": q, "columns": [], "rows": [], "error": str(e)}


def _extract_sql(text):
    """Retire les balises ```sql ... ``` eventuelles."""
    m = re.search(r"```(?:sql)?\s*(.*?)```", text, flags=re.S | re.I)
    return (m.group(1) if m else text).strip()


def generate_sql(question, llm=None, error=None, previous_sql=None):
    """Genere une requete SQLite a partir d'une question en langage naturel (via le LLM)."""
    if llm is None:
        from src.generation import call_llm as llm
    prompt = (f"{SCHEMA_DESCRIPTION}\n"
              "Ecris UNE SEULE requete SQLite (SELECT uniquement) qui repond a la question. "
              "Utilise des jointures (JOIN) et des agregations (SUM, COUNT, AVG...) si necessaire. "
              "Reponds avec la requete SQL seule, sans explication ni balise.\n")
    if error:
        prompt += f"\nLa requete precedente a echoue :\n{previous_sql}\nErreur : {error}\nCorrige-la.\n"
    prompt += f"\nQuestion : {question}\nSQL :"
    return _extract_sql(llm(prompt))


def ask_sql(question, llm=None, max_retries=1):
    """Question -> SQL -> resultat. Retente une fois avec le message d'erreur en cas d'echec."""
    sql = generate_sql(question, llm)
    result = run_sql_readonly(sql)
    tries = 0
    while not result["ok"] and tries < max_retries:
        tries += 1
        sql = generate_sql(question, llm, error=result["error"], previous_sql=result["sql"])
        result = run_sql_readonly(sql)
    result["question"] = question
    return result


if __name__ == "__main__":
    import sys
    q = " ".join(sys.argv[1:]) or "Quelle est la duree totale du parcours Idaraty ?"
    r = ask_sql(q)
    print("SQL :", r["sql"])
    print("Erreur :", r["error"]) if not r["ok"] else print(r["columns"], *r["rows"], sep="\n")
