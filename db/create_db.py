"""Cree et alimente la base SQLite (db/creation_entreprise.sqlite) a partir de schema.sql et seed.sql."""
import sqlite3
from pathlib import Path

DB_DIR = Path(__file__).resolve().parent
DB_PATH = DB_DIR / "creation_entreprise.sqlite"


def create_database(path=DB_PATH):
    if path.exists():
        path.unlink()
    con = sqlite3.connect(path)
    con.executescript((DB_DIR / "schema.sql").read_text(encoding="utf-8"))
    con.executescript((DB_DIR / "seed.sql").read_text(encoding="utf-8"))
    con.commit()
    counts = {t: con.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
              for t in ("organismes", "procedures", "etapes")}
    ok = con.execute("PRAGMA foreign_key_check").fetchall()
    con.close()
    return counts, ok


if __name__ == "__main__":
    counts, fk_errors = create_database()
    print("Base creee :", DB_PATH)
    print("Lignes par table :", counts)
    print("Violations de cles etrangeres :", fk_errors or "aucune")
