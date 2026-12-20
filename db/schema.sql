-- Base SQL du projet Agentic RAG : creation d'entreprise en Tunisie
-- 3 tables liees par cles etrangeres. Les donnees viennent des 3 documents du corpus.
PRAGMA foreign_keys = ON;

DROP TABLE IF EXISTS etapes;
DROP TABLE IF EXISTS procedures;
DROP TABLE IF EXISTS organismes;

-- Organismes et institutions qui interviennent dans la creation d'entreprise
CREATE TABLE organismes (
    id          INTEGER PRIMARY KEY,
    sigle       TEXT NOT NULL UNIQUE,   -- ex. APII, TIA, RNE, CNSS
    role        TEXT NOT NULL,          -- role decrit dans les documents
    source_doc  TEXT NOT NULL,          -- document d'ou vient l'information
    source_page INTEGER                 -- page du PDF du corpus
);

-- Procedures decrites dans les documents (une par parcours)
CREATE TABLE procedures (
    id                  INTEGER PRIMARY KEY,
    nom                 TEXT NOT NULL,
    annee_source        INTEGER NOT NULL,   -- annee du document (2014, 2022, 2026)
    duree_totale_jours  INTEGER,            -- NULL si le document n'en donne pas
    precision_duree     TEXT,               -- sens de la duree (somme des etapes, delai maximal...)
    source_doc          TEXT NOT NULL
);

-- Etapes de chaque procedure, rattachees a un organisme quand le document le precise
CREATE TABLE etapes (
    id            INTEGER PRIMARY KEY,
    procedure_id  INTEGER NOT NULL REFERENCES procedures(id),
    ordre         INTEGER NOT NULL,         -- numero de l'etape dans la procedure
    libelle       TEXT NOT NULL,
    organisme_id  INTEGER REFERENCES organismes(id),  -- NULL si non precise
    duree_jours   INTEGER,                  -- NULL si le document ne donne pas de duree
    source_page   INTEGER,
    UNIQUE (procedure_id, ordre)
);
