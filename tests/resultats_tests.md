# Résultats des tests (à relire et à valider manuellement avant la fiche)

Vérification d'absence pour T5 (mots-clés dans le corpus) : aucune occurrence

## T1 : explicite
- **Question** : Quel est le capital minimum et le nombre minimum d'associés pour une société anonyme ?
- **Réponse attendue** : Capital minimum de 5000 dinars et au moins 7 associés (guide ONUDI).
- **Réponse générée** : Le capital minimum pour une société anonyme est de 5000 Dinars et le nombre d'associés est de 7 associés au moins [S1].
- **Retrieval pertinent ?** Oui (indicatif)
- **Sources correctes ?** Oui (indicatif)
- **Sources affichées** : Guide ONUDI Mashrou3i - Mon projet d'entreprise pas a pas (extrait) p.11
- **Top-k récupérés** : guide_onudi_mashrou3i_extrait.pdf p.11 (0.8529) | guide_onudi_mashrou3i_extrait.pdf p.11 (0.7977) | guide_onudi_mashrou3i_extrait.pdf p.12 (0.6491) | guide_onudi_mashrou3i_extrait.pdf p.16 (0.6457) | guide_onudi_mashrou3i_extrait.pdf p.18 (0.6375) | guide_onudi_mashrou3i_extrait.pdf p.11 (0.6365)

## T2 : explicite
- **Question** : Sous quel délai un promoteur individuel obtient-il son matricule fiscal si l'activité n'est pas soumise à autorisation préalable ?
- **Réponse attendue** : Dans un délai de 7 jours à compter du dépôt de la déclaration (guide ONUDI).
- **Réponse générée** : Si l'activité n'est pas soumise à une autorisation préalable, le promoteur individuel obtient son matricule fiscal dans un délai de sept (7) jours à compter de la date de dépôt de la déclaration [S1].
- **Retrieval pertinent ?** Oui (indicatif)
- **Sources correctes ?** Oui (indicatif)
- **Sources affichées** : Guide ONUDI Mashrou3i - Mon projet d'entreprise pas a pas (extrait) p.16
- **Top-k récupérés** : guide_onudi_mashrou3i_extrait.pdf p.16 (0.7634) | guide_onudi_mashrou3i_extrait.pdf p.16 (0.7066) | guide_onudi_mashrou3i_extrait.pdf p.16 (0.7038) | guide_investre_chapitre2.pdf p.8 (0.6952) | guide_onudi_mashrou3i_extrait.pdf p.19 (0.6943) | guide_onudi_mashrou3i_extrait.pdf p.10 (0.6891)

## T3 : multi-passages
- **Question** : Quelles sont les étapes pour créer une SARL, de la réservation du nom jusqu'aux démarches après la constitution ?
- **Réponse attendue** : Réservation du nom au RNE, déclaration d'investissement, rendez-vous, dépôt au Guichet Unique APII, bénéficiaire effectif, puis inspection du travail, CNSS, code en douane (guide Investre).
- **Réponse générée** : Avant de procéder à la constitution juridique, le promoteur doit accomplir la réservation en ligne de la raison ou le nom commercial auprès du RNE, la demande de l'attestation de déclaration d'investissement par dépôt direct ou en ligne, le service en ligne d'examen de recevabilité de dossier et prise de rendez-vous, ainsi que le dépôt physique des dossiers de constitution juridique au bureau du Guichet Unique de l'APII [S4, S5]. Après la constitution juridique, il existe des documents à obtenir, et les check-lists des pièces à fournir sont régulièrement mises à jour et disponibles au box d'accueil au Guichet Unique de l'APII ou aux bureaux intervenants [S2].
- **Retrieval pertinent ?** Partiel (indicatif)
- **Sources correctes ?** Oui (indicatif)
- **Sources affichées** : Guide Investre - Chapitre 2 : Les etapes de creation d'une entreprise p.10
- **Top-k récupérés** : guide_onudi_mashrou3i_extrait.pdf p.18 (0.6951) | guide_investre_chapitre2.pdf p.10 (0.6884) | guide_onudi_mashrou3i_extrait.pdf p.17 (0.6868) | guide_investre_chapitre2.pdf p.10 (0.6846) | guide_investre_chapitre2.pdf p.10 (0.664) | guide_onudi_mashrou3i_extrait.pdf p.18 (0.6622)

## T4 : reformulation
- **Question** : Mon projet coûte 10 millions de dinars : à quel guichet unique dois-je m'adresser pour constituer ma société ?
- **Réponse attendue** : Aux services de l'APII (projet de moins de 15 millions de dinars) (guide Investre).
- **Réponse générée** : Pour un projet dont le montant est inférieur à 15 millions de dinars tunisiens (MDT), il faut s'adresser aux services de l'APII qui comprennent l'interlocuteur unique à l'APII centrale à Tunis ainsi que le guichet unique à Sousse [S2].
- **Retrieval pertinent ?** Oui (indicatif)
- **Sources correctes ?** Oui (indicatif)
- **Sources affichées** : Guide Investre - Chapitre 2 : Les etapes de creation d'une entreprise p.9
- **Top-k récupérés** : guide_onudi_mashrou3i_extrait.pdf p.10 (0.7453) | guide_investre_chapitre2.pdf p.9 (0.7423) | guide_investre_chapitre2.pdf p.8 (0.7247) | guide_onudi_mashrou3i_extrait.pdf p.16 (0.7072) | guide_onudi_mashrou3i_extrait.pdf p.45 (0.7037) | guide_onudi_mashrou3i_extrait.pdf p.11 (0.6975)

## T5 : absente
- **Question** : Comment liquider ou dissoudre une société en Tunisie ?
- **Réponse attendue** : Refus attendu (information absente du corpus).
- **Réponse générée** : Information insuffisante : les documents du corpus ne permettent pas de repondre a cette question.
- **Retrieval pertinent ?** à vérifier (indicatif)
- **Sources correctes ?** Oui (aucune source) (indicatif)
- **Sources affichées** : aucune
- **Top-k récupérés** : guide_investre_chapitre2.pdf p.9 (0.697) | guide_onudi_mashrou3i_extrait.pdf p.11 (0.6632) | guide_onudi_mashrou3i_extrait.pdf p.11 (0.6629) | guide_onudi_mashrou3i_extrait.pdf p.12 (0.6615) | guide_onudi_mashrou3i_extrait.pdf p.18 (0.6585) | guide_onudi_mashrou3i_extrait.pdf p.16 (0.6513)
