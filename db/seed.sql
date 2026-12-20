-- Donnees tirees des documents du corpus (aucune valeur inventee : NULL quand le document ne precise pas)
PRAGMA foreign_keys = ON;

INSERT INTO organismes (id, sigle, role, source_doc, source_page) VALUES
 (1, 'APII',  'Guichet unique de constitution juridique des societes pour les projets de moins de 15 millions de dinars ; depot de la declaration d''investissement ; service en ligne d''examen de recevabilite et de rendez-vous', 'Guide Investre chap. 2 (2022)', 9),
 (2, 'TIA',   'Guichet unique de constitution juridique des societes pour les projets de plus de 15 millions de dinars ; depot de la declaration d''investissement en ligne', 'Guide Investre chap. 2 (2022)', 9),
 (3, 'APIA',  'Depot de la declaration d''investissement (service en ligne)', 'Guide Investre chap. 2 (2022)', 7),
 (4, 'RNE',   'Registre national des entreprises : reservation en ligne du nom commercial, document beneficiaire effectif, immatriculation', 'Guide Investre chap. 2 (2022)', 10),
 (5, 'CNSS',  'Caisse nationale de securite sociale : affiliation et numero d''affiliation', 'Guide Investre chap. 2 (2022)', 11),
 (6, 'JORT',  'Journal officiel : publication de l''acte constitutif de la societe', 'Guide ONUDI Mashrou3i (2014)', 16),
 (7, 'Inspection du travail', 'Declaration de la societe apres la constitution juridique', 'Guide Investre chap. 2 (2022)', 11),
 (8, 'Douane', 'Obtention du code en douane', 'Guide Investre chap. 2 (2022)', 11),
 (9, 'Banque', 'Compte bancaire provisoire puis officialisation du compte bancaire', 'Fiche Idaraty (2026)', 1);

INSERT INTO procedures (id, nom, annee_source, duree_totale_jours, precision_duree, source_doc) VALUES
 (1, 'Creer mon entreprise en Tunisie (parcours Idaraty)', 2026, 23, 'somme des durees des 7 etapes', 'Fiche Idaraty (2026)'),
 (2, 'Constitution d''une SARL ou SUARL au guichet unique de l''APII', 2022, NULL, 'aucune duree donnee par le document', 'Guide Investre chap. 2 (2022)'),
 (3, 'Formalites du promoteur individuel, activite sans autorisation prealable', 2014, 7, 'delai maximal a compter du depot de la declaration', 'Guide ONUDI Mashrou3i (2014)'),
 (4, 'Formalites du promoteur individuel, activite soumise a autorisation prealable', 2014, 21, 'delai maximal a compter du depot de la declaration', 'Guide ONUDI Mashrou3i (2014)');

INSERT INTO etapes (id, procedure_id, ordre, libelle, organisme_id, duree_jours, source_page) VALUES
 -- Procedure 1 : Idaraty (durees par etape)
 (1, 1, 1, 'Reservation de la denomination RNE', 4, 1, 1),
 (2, 1, 2, 'Creation d''un compte bancaire provisoire', 9, 2, 1),
 (3, 1, 3, 'Preparation du statut provisoire signe', NULL, 2, 1),
 (4, 1, 4, 'Obtention de l''agrement APII', 1, 1, 1),
 (5, 1, 5, 'Declaration de l''existant et obtention de la patente', NULL, 2, 1),
 (6, 1, 6, 'Publication au JORT', 6, 10, 1),
 (7, 1, 7, 'Officialisation du compte bancaire', 9, 5, 1),
 -- Procedure 2 : Investre, SARL / SUARL (pas de durees dans le document)
 (8,  2, 1, 'Reservation en ligne de la raison ou du nom commercial aupres du RNE', 4, NULL, 10),
 (9,  2, 2, 'Demande de l''attestation de declaration d''investissement par depot direct ou en ligne', NULL, NULL, 10),
 (10, 2, 3, 'Examen de recevabilite du dossier en ligne et prise de rendez-vous', 1, NULL, 10),
 (11, 2, 4, 'Depot physique du dossier de constitution juridique au Guichet Unique de l''APII', 1, NULL, 10),
 (12, 2, 5, 'Traitement en ligne du document beneficiaire effectif du RNE', 4, NULL, 10),
 (13, 2, 6, 'Remise du document beneficiaire effectif au Guichet Unique pour l''immatriculation', 1, NULL, 11),
 (14, 2, 7, 'Declaration de la societe aupres de l''inspection du travail', 7, NULL, 11),
 (15, 2, 8, 'Affiliation a la CNSS', 5, NULL, 11),
 (16, 2, 9, 'Obtention du code en douane', 8, NULL, 11),
 -- Procedures 3 et 4 : ONUDI, promoteur individuel (delai global, pas de duree par etape)
 (17, 3, 1, 'Numero d''affiliation a la CNSS', 5, NULL, 16),
 (18, 3, 2, 'Matricule fiscal', NULL, NULL, 16),
 (19, 3, 3, 'Code en douane', 8, NULL, 16),
 (20, 4, 1, 'Numero d''affiliation a la CNSS', 5, NULL, 16),
 (21, 4, 2, 'Matricule fiscal', NULL, NULL, 16),
 (22, 4, 3, 'Code en douane', 8, NULL, 16);
