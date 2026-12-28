# Rapport de la campagne de tests SQL — MiniShop

> **Recette jouée par Chahd Gouiaa le 07/12/2026** sur le serveur de l'IUT (`linserv-info-01`), avec un compte étudiant.
>
> - Code testé : branche `pj509414/dev`, commit `7f59879`
> - SGBD : MariaDB 11.8.6 (Debian 13)
> - Base : `gc507405_minishop_test`, créée pour cette recette (aucune base de démonstration ou de production touchée)
> - Commandes : `bash scripts/load_db.sh` puis `bash scripts/run_sql_tests.sh`
> - Résultat : **29 / 29 conformes**. Confirme sur linserv la validation sur VM du 17/11 (voir `tests/sql/rapport_tests_sql.md`).

*Genere automatiquement par `tests/sql/run_tests.sh` le 2026-12-07 10:49:46*

| Conforme(s) | Echec(s) | Total | Base |
|---:|---:|---:|---|
| 29 | 0 | 29 | `gc507405_minishop_test` @ `linserv-info-01.campus.unice.fr` |

| # | Regle | Description | Attendu | Resultat | Commentaire |
|---|---|---|---|---|---|
| T-01 | RB-02 | prix HT = 0 refuse par le CHECK ck_produit_prix | ERREUR:ck_produit_prix | ✅ PASS | ERREUR:ck_produit_prix |
| T-02 | RB-03 | stock negatif refuse (CHECK) en ecriture directe | ERREUR:ck_produit_stock | ✅ PASS | ERREUR:ck_produit_stock |
| T-03 | RB-03 | stock negatif refuse par trg_produit_regles | ERREUR:RB03_STOCK_NE_PEUT_PAS_ETRE_NEGATIF | ✅ PASS | ERREUR:RB03_STOCK_NE_PEUT_PAS_ETRE_NEGATIF |
| T-04 | RB-01 | email client duplique (contrainte unique) | ERREUR:uk_client_email | ✅ PASS | ERREUR:uk_client_email |
| T-05 | RB-12 | sp_create_account refuse un mot de passe non hashe | ERREUR:HASH_MOT_DE_PASSE_INVALIDE | ✅ PASS | ERREUR:HASH_MOT_DE_PASSE_INVALIDE |
| T-06 | RB-05 | quantite = 0 refusee par sp_add_order_line | ERREUR:RB05_QUANTITE_DOIT_ETRE_SUPERIEURE_A_ZERO | ✅ PASS | ERREUR:RB05_QUANTITE_DOIT_ETRE_SUPERIEURE_A_ZERO |
| T-07 | RB-05 | quantite = 0 refusee par le CHECK ck_ligne_quantite | ERREUR:ck_ligne_quantite | ✅ PASS | ERREUR:ck_ligne_quantite |
| T-08 | RB-18 | stock insuffisant : le trigger trg_ligne_controle_insert bloque | ERREUR:STOCK_INSUFFISANT | ✅ PASS | ERREUR:STOCK_INSUFFISANT |
| T-09 | RB-18 | stock insuffisant : code de retour de la procedure | OK | ✅ PASS | OK |
| T-10 | RB-15 | montant_total non saisissable (trigger) | ERREUR:RB15_MONTANT_CALCULE_INTERDIT | ✅ PASS | ERREUR:RB15_MONTANT_CALCULE_INTERDIT |
| T-11 | RB-06 | prix unitaire non modifiable (immutabilite) | ERREUR:RB06_PRIX_ET_QUANTITE_NON_MODIFIABLE | ✅ PASS | ERREUR:RB06_PRIX_ET_QUANTITE_NON_MODIFIABLE |
| T-12 | RB-11 | transition EN_PREPARATION -> BROUILLON interdite | ERREUR:RB11_TRANSITION_STATUT_INTERDITE | ✅ PASS | ERREUR:RB11_TRANSITION_STATUT_INTERDITE |
| T-13 | RB-11 | transition EXPEDIEE -> BROUILLON interdite | ERREUR:RB11_TRANSITION_STATUT_INTERDITE | ✅ PASS | ERREUR:RB11_TRANSITION_STATUT_INTERDITE |
| T-14 | RB-14 | suppression d'une categorie non vide | ERREUR:CATEGORIE_NON_VIDE | ✅ PASS | ERREUR:CATEGORIE_NON_VIDE |
| T-15 | RB-14 | suppression d'un produit deja commande | ERREUR:PRODUIT_REFERENCE_INTERDIT_DE_SUPPRIMER | ✅ PASS | ERREUR:PRODUIT_REFERENCE_INTERDIT_DE_SUPPRIMER |
| T-16 | RB-04 | validation d'une commande sans ligne | ERREUR:RB04_COMMANDE_DOIT_CONTENIR_AU_MOINS_UNE_LIGNE | ✅ PASS | ERREUR:RB04_COMMANDE_DOIT_CONTENIR_AU_MOINS_UNE_LIGNE |
| T-17 | RB-10 | commande rattachee a un client inexistant (trigger + FK) | ERREUR:RB10_COMMANDE_SANS_CLIENT | ✅ PASS | ERREUR:RB10_COMMANDE_SANS_CLIENT |
| T-18 | SEC-08 | sp_confirm_order refuse l'acces a la commande d'un autre client | ERREUR:ACCES_NON_AUTORISE | ✅ PASS | ERREUR:ACCES_NON_AUTORISE |
| T-19 | RB-03 | sp_adjust_stock refuse le passage en negatif (OUT) | OK | ✅ PASS | OK |
| T-20 | RB-21 | produit deja commande : bascule visible=0 (pas de suppression) | OK | ✅ PASS | OK |
| T-21 | RB-18 | annulation : stock restaure ligne par ligne | OK | ✅ PASS | OK |
| T-22 | RB-11 | historique des statuts ecrit automatiquement par le trigger | OK | ✅ PASS | OK |
| T-23 | RB-06 | le prix de la ligne survit a une hausse tarifaire ulterieure | OK | ✅ PASS | OK |
| T-24 | RB-04 | suppression d'une commande BROUILLON vide autorisee | OK | ✅ PASS | OK |
| T-25 | EF-VIS-02 | recherche + filtres + produits masques exclus | OK | ✅ PASS | OK |
| T-26 | EF-ADM-05 | alerte stock (RUPTURE / TRES_BAS) calculee par la procedure | OK | ✅ PASS | OK |
| T-27 | EF-VIS-01 | les 3 vues (catalogue, etat de stock, commandes client) existent et sont coherentes avec les tables | OK | ✅ PASS | OK |
| T-28 | ENF-14 | frais de port calcules avant validation, figurés a la validation, non saisissables | ERREUR:RB15_MONTANT_CALCULE_INTERDIT | ✅ PASS | ERREUR:RB15_MONTANT_CALCULE_INTERDIT |
| T-29 | ENF-16 | erreur en cours de commande : rollback integral, aucune donnee partielle | OK | ✅ PASS | OK |
