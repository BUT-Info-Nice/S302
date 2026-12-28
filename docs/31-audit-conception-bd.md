# Audit du document d’analyse et de conception de base de données — barème ii (20 points)

**Date de l’audit :** 27 décembre 2026

**Périmètre examiné :** `docs/04-conception-bd-et-sql.md`, `sql/01_minishop_schema.sql` à `sql/04_minishop_demo.sql`, `scripts/load_db.sh`, `docs/diagrams/src/mcd_minishop.puml`, le MCD publié, le manifeste SQL et les preuves de recette associées.

**Référentiel contrôlé :** [`docs/sujetSAE.pdf`](sujetSAE.pdf), p. 6 à 8, SHA-256 `73fa78d71640227956d9215c947feab41b62879f47881152abb219773fa6bc2a`.

> **Conclusion prudente :** aucune des cinq pénalités du bloc ii) n’est constatable dans les sources versionnées : le projet livre un script de création et de données, 18 procédures stockées, 16 déclencheurs, ainsi qu’un MCD qui couvre les neuf tables du schéma et justifie ses cardinalités. Ce constat ne vaut ni note de 20/20 ni validation pédagogique : l’enseignant reste seul juge de la qualité, de l’exécution effective et de la soutenance.

## 1. Méthode et exigences vérifiées

Le sujet demande, en p. 6, un MCD qui « **identifie les entités et associations** » et dont les cardinalités et attributs sont « **déterminés et justifiés** » par les étudiants. Il exige aussi la traduction du MLD en SQL « **avec l’insertion de données** ». En p. 7, il impose au moins **cinq procédures stockées** et au moins **cinq triggers** ; les exemples explicitent la baisse du stock à la création d’une ligne de commande et l’historique automatique des changements de statut. La p. 8 fixe les pénalités contrôlées ci-dessous.

L’audit croise quatre niveaux de preuve :

1. le document de conception et le MCD rendu ;
2. les déclarations SQL canoniques (`CREATE DATABASE`, tables, routines et triggers) ;
3. le chargeur reproductible `scripts/load_db.sh`, qui applique les fichiers `01` à `04` dans cet ordre ;
4. les scénarios versionnés `T-01` à `T-29` et le compte rendu historique de recette SQL.

L’environnement de cet audit ne fournit ni client MySQL/MariaDB, ni PHP CLI natif. Les résultats d’exécution consignés pour la VM Debian du 17 novembre 2026 sont donc cités comme **preuves historiques** ; ils ne sont pas présentés comme un rejeu du checkout courant. Les constats de cette page sont, eux, statiques et reproductibles à partir des sources versionnées.

| Contrôle statique | Résultat constaté | Source de vérification |
|---|---|---|
| Schéma et données | `sql/01` crée la base `minishop`, sélectionne la base, définit 9 tables et insère des données initiales. | `sql/01_minishop_schema.sql` ; partie A.4 de `docs/04` |
| Chaîne de génération | Le chargeur applique `01` (schéma/données), `02` (routines), `03` (triggers), puis `04` (données de démonstration par appels de procédures). | `scripts/load_db.sh` ; `scripts/load_db.php` |
| Procédures | 18 déclarations `CREATE PROCEDURE`, plus la fonction `fn_param` qui ne gonfle pas le minimum demandé. | `sql/02_minishop_procedures.sql` ; partie B de `docs/04` |
| Déclencheurs | 16 déclarations `CREATE TRIGGER`, dont le contrôle/décrément de stock et l’écriture automatique de l’historique. | `sql/03_minishop_triggers.sql` ; partie C de `docs/04` |
| Modèle conceptuel | 9 entités de `sql/01` sont présentes dans le MCD, avec les associations et dépendances de configuration expliquées. | `docs/diagrams/src/mcd_minishop.puml`, `docs/diagrams/mcd_minishop.png`, A.1 de `docs/04` |
| Tests documentés | Le manifeste couvre les contraintes, stock, commandes, statuts, historique et transaction ; `docs/02` rapporte historiquement 29/29 scénarios SQL sur VM dédiée. | `tests/sql/manifest.txt`, `tests/sql/rapport_tests_sql.md`, `docs/02-document-tests-validation.md`, `docs/pv-recette.md` |

## 2. Pointage des pénalités officielles

| Pénalité du sujet (p. 8) | Seuil ou défaut à rechercher | Éléments contrôlés | Verdict documentaire et statique | Retrait constatable |
|---|---|---|---|---:|
| Manque une procédure stockée (`−1`, maximum `−5`) | Au moins 5 procédures (p. 7) | 18 procédures distinctes sont déclarées dans `sql/02` et inventoriées en B.1 de `docs/04`. | **Couvert** : déficit `max(0, 5 − 18) = 0`. Le plafond ne s’applique pas. | `0` |
| Manque un déclencheur (`−1`, maximum `−5`) | Au moins 5 triggers (p. 7–8) | 16 déclencheurs sont déclarés dans `sql/03`, dont `trg_ligne_decrement_stock` et `trg_history_statut`. | **Couvert** : déficit `max(0, 5 − 16) = 0`. Les deux exemples du sujet sont explicitement couverts. | `0` |
| Manque le script SQL pour générer la base (`−3`) | DDL traduisant le MLD avec insertion de données (p. 6) | `sql/01` est autonome pour créer et peupler le socle ; `scripts/load_db.sh` fournit le rejeu ordonné des quatre fichiers SQL. | **Couvert** : DDL, contraintes, vues et données initiales sont versionnés ; les routines et la démonstration complètent le script. | `0` |
| MCD : manque une entité (`−2` par entité) | Toutes les entités du schéma métier/documenté doivent être représentées. | Les 9 tables de `sql/01` correspondent aux 9 entités du MCD (tableau §3.1). | **Couvert** : aucune table du schéma n’est absente du MCD. | `0` |
| MCD : mauvaise cardinalité (`−1`) | Les minima/maxima doivent concorder avec les règles et FKs. | Les cinq associations référentielles et la trace sans FK sont confrontées au DDL, aux règles `RB-04`, `RB-06` à `RB-11` et aux scénarios SQL. | **Couvert**, avec la nuance explicite sur le brouillon et la trace de création (§3.2). | `0` |

## 3. Vérification détaillée du MCD

### 3.1 Couverture des entités

Le contrôle compare les entités du MCD au `CREATE TABLE` canonique, et non seulement aux noms cités dans la documentation.

| Table du schéma `sql/01` | Entité dans le MCD | Rôle et observation d’audit |
|---|---|---|
| `administrateur` | `ADMINISTRATEUR` | Personnel du back-office. L’absence de FK polymorphe vers les pistes d’audit est expliquée : `changed_by` est interprété avec `changed_by_role`. |
| `client` | `CLIENT` | Client inscrit, auteur obligatoire de toute commande. |
| `categorie` | `CATEGORIE` | Classement obligatoire d’un produit ; une catégorie peut être vide. |
| `produit` | `PRODUIT` | Article vendu, relié à sa catégorie et aux lignes de commande. |
| `commande` | `COMMANDE` | Agrégat d’achat, rattaché à un client et porteur des statuts. |
| `ligne_commande` | `LIGNE_COMMANDE` | Détail dépendant d’une commande et d’un produit, avec snapshot de prix. |
| `order_status_history` | `ORDER_STATUS_HISTORY` | Historique des états, rattaché à une commande par `order_id`. |
| `parametre` | `PARAMETRE` | Configuration métier lue par les routines (`tva_defaut`, port, franchise) ; dépendances pointillées, sans FK. |
| `stock_movement_history` | `STOCK_MOVEMENT_HISTORY` | Piste d’audit par snapshot ; l’absence volontaire de FK permet de conserver la trace après suppression d’un produit non référencé. |

Le MCD source a été réaligné pendant cet audit avec le rendu publié : les deux dépendances pointillées de `PARAMETRE` (`tva_defaut` vers le produit, paramètres de port vers la commande) sont désormais présentes dans `mcd_minishop.puml`. Elles ne sont pas présentées à tort comme des associations métier ou des clés étrangères. Le libellé du livrable BD emploie également **SAÉ**, pour « Situation d’Apprentissage et d’Évaluation ».

### 3.2 Cardinalités et traduction relationnelle

| Association | Cardinalité métier lue dans le MCD | Traduction et preuve | Conclusion |
|---|---|---|---|
| `PASSER` : CLIENT — COMMANDE | Un client peut passer `0..N` commandes ; une commande appartient à `1..1` client. | `commande.id_client NOT NULL`, `fk_commande_client`, règle `RB-09`/`RB-10`, scénario `T-17`. | Conforme. |
| `CLASSER` : CATEGORIE — PRODUIT | Une catégorie porte `0..N` produits ; un produit appartient à `1..1` catégorie. | `produit.id_categorie NOT NULL`, `fk_produit_categorie`, règles `RB-07`/`RB-08`, scénario `T-14`. | Conforme. |
| `COMPORTER` : COMMANDE — LIGNE_COMMANDE | Une commande **validée** comporte `1..N` lignes ; une ligne porte `1..1` commande. | `ligne_commande.id_commande NOT NULL`, FK `CASCADE`, `sp_confirm_order` refuse une commande sans ligne, scénario `T-16`. | Conforme. Un brouillon vide est un état technique transitoire nécessaire à la création progressive : il ne contredit pas le minimum métier à la validation. |
| `ETRE VENDU DANS` : PRODUIT — LIGNE_COMMANDE | Un produit peut apparaître dans `0..N` lignes ; une ligne référence `1..1` produit. | `ligne_commande.id_produit NOT NULL`, FK `RESTRICT`, prix snapshot et scénario `T-15`. | Conforme. |
| `ETRE TRACÉE DANS` : COMMANDE — ORDER_STATUS_HISTORY | Le MCD exprime `0..N` **changements de statut** par commande ; toute trace porte `1..1` commande. | `order_status_history.order_id NOT NULL`, FK `CASCADE`, `trg_history_statut` et scénario `T-22`. | Conforme au niveau métier. `trg_history_creation` ajoute en plus une ligne d’audit initiale à l’insertion : cette trace technique supplémentaire ne doit pas être décrite comme l’absence de changement de statut. |
| `AUDITER` : PRODUIT — STOCK_MOVEMENT_HISTORY | Dépendance par snapshot, sans FK persistante. | Champs `id_produit`, référence et nom recopiés dans la table d’historique ; choix expliqué dans A.1/A.3. | Conforme au choix d’archivage documenté ; ce n’est pas une relation référentielle à cardinalité FK. |

La notation est lue du point de vue de chaque entité : par exemple, `CLIENT (0,N) — COMMANDE (1,1)` correspond au rendu PlantUML `CLI ||--o{ COM`. Les tableaux de `docs/04` qui présentent l’ordre inverse explicitent la même relation en indiquant, d’abord, le nombre de clients associés à une commande puis le nombre de commandes associées à un client ; l’interprétation métier ci-dessus lève toute ambiguïté pour la soutenance.

## 4. Inventaire des objets contrôlés

### 4.1 Procédures stockées

Les 18 procédures suivantes sont présentes dans `sql/02_minishop_procedures.sql` :

`sp_compute_shipping`, `sp_create_account`, `sp_get_credentials`, `sp_update_client`, `sp_search_products`, `sp_save_product`, `sp_delete_product`, `sp_adjust_stock`, `sp_save_category`, `sp_delete_category`, `sp_create_order`, `sp_add_order_line`, `sp_create_order_from_basket`, `sp_confirm_order`, `sp_update_order_status`, `sp_cancel_order`, `sp_cancel_order_admin` et `sp_revenue_report`.

Les trois exemples du sujet sont couverts fonctionnellement : création de commande (`sp_create_order`), ajout de ligne (`sp_add_order_line`, correspondant à l’exemple `sp_add_order_item`) et changement de statut (`sp_update_order_status`). La question pédagogique demandée est traitée dans `docs/04` B.2 : centralisation, sécurité, transactions, réutilisabilité et contrôle des accès sont distingués des limites de cette décision.

### 4.2 Déclencheurs

Les 16 déclencheurs de `sql/03_minishop_triggers.sql` sont :

`trg_ligne_controle_insert`, `trg_ligne_decrement_stock`, `trg_ligne_restore_stock`, `trg_ligne_immutable`, `trg_ligne_prix_snapshot`, `trg_produit_ttc`, `trg_produit_ttc_update`, `trg_produit_regles`, `trg_produit_delete`, `trg_categorie_slug`, `trg_categorie_delete`, `trg_commande_transition_statut`, `trg_commande_controle_insert`, `trg_commande_delete`, `trg_history_statut` et `trg_history_creation`.

Le mécanisme de stock demandé est couvert par le contrôle puis le décrément à l’ajout d’une ligne, et par la restitution à l’annulation. Le mécanisme d’historique demandé est couvert par `trg_history_statut`, qui écrit automatiquement dans `order_status_history` ; `trg_history_creation` complète la traçabilité de l’état initial.

## 5. Limites de l’audit et actions de remise

| Point | État | Action raisonnable |
|---|---|---|
| Exécution MariaDB/MySQL du checkout courant | Non rejouée dans ce sandbox, faute de moteur et de PHP CLI natifs. | Rejouer `./scripts/load_db.sh` puis la suite SQL sur la machine de remise si elle est disponible ; conserver la sortie. |
| Preuves d’exécution existantes | `docs/02`, `docs/pv-recette.md` et `tests/sql/rapport_tests_sql.md` rapportent une campagne VM Debian du 17/11/2026 (29/29 SQL), mais elle est historique. | La citer comme antécédent, sans la substituer à un rejeu actuel. |
| Diagramme MCD publié | Le PNG versionné couvre les neuf entités et les dépendances de configuration ; la source PlantUML est désormais alignée sur ces dernières. | Aucun nouveau diagramme n’est requis. Vérifier visuellement le PDF final sur le poste de remise si le diagramme est redessiné. |
| Note | Le barème est examiné exclusivement par l’enseignant. | Ne pas annoncer une note ; présenter les sources, les tests et les nuances de cardinalité en soutenance. |

## 6. Verdict de remise

```text
Pénalités constatables par cet audit documentaire et statique : 0 point
Note attribuable par cet audit : aucune — décision réservée à l’enseignant
Source officielle vérifiée : docs/sujetSAE.pdf, p. 6–8
```

Le bloc ii) est documenté de manière traçable : le MCD, le MLD, la normalisation, le script SQL avec données, les procédures et les déclencheurs sont distingués, reliés à leurs sources et confrontés au barème officiel. La seule limite non déductible du checkout est l’exécution actuelle sur un SGBD réel.
