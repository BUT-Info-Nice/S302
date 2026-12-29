# 3. MiniShop — Conception de base de données et SQL dans un langage de programmation

| Information | Valeur |
|---|---|
| Projet | MiniShop — base relationnelle transactionnelle MySQL / MariaDB |
| Cadre | SAÉ — Situation d’Apprentissage et d’Évaluation · BUT Informatique / Licence 3 · Université Côte d’Azur |
| Source de rédaction | Reprise structurée du chapitre 3 du rapport universitaire [`27-rapport-universitaire-projet-minishop.md`](27-rapport-universitaire-projet-minishop.md) |
| Référentiel | [`sujetSAE.pdf`](sujetSAE.pdf), p. 6 à 8 |
| Sources SQL canoniques | [`../sql/01_minishop_schema.sql`](../sql/01_minishop_schema.sql) à [`../sql/04_minishop_demo.sql`](../sql/04_minishop_demo.sql) |

## Table des chapitres

| Partie | Section | Contenu traité |
|---|---|---|
| A | Analyse de BD | Conception préalable au code et traduction SQL. |
| A.i | Modèle conceptuel de données — MCD | Entités, associations, cardinalités et attributs justifiés. |
| A.ii | Modèle logique de données — MLD | Relations, clés et vues relationnelles dérivées du MCD. |
| A.iii | Normalisation | Dépendances fonctionnelles, 1FN, 2FN, 3FN, PK, FK et redondances. |
| A.iv | Script SQL | DDL, contraintes, données de démonstration et ordre d’installation. |
| B | Procédures stockées demandées | Au moins 5 procédures ; centralisation, sécurité, transactions, réutilisabilité et contrôle des accès. |
| C | Triggers demandés | Au moins 5 déclencheurs ; protections du stock et historique automatique des statuts. |

## Référentiel et contrôle de couverture du barème officiel

| Pénalité officielle (p. 8) | Partie reprise dans ce document | Preuve principale |
|---|---|---|
| Procédure stockée manquante (`−1`, maximum `−5`) | Partie B : 18 procédures et réponse à la question pédagogique | `sql/02_minishop_procedures.sql` |
| Déclencheur manquant (`−1`, maximum `−5`) | Partie C : 16 déclencheurs, dont stock et historique | `sql/03_minishop_triggers.sql` |
| Script SQL manquant (`−3`) | Partie A.iv : chaîne `sql/01` à `sql/04` et données de démonstration | `scripts/load_db.sh`, `sql/01_minishop_schema.sql` |
| Entité MCD manquante (`−2`) | Partie A.i : 9 entités et leur rôle | `mcd_minishop.png`, `sql/01_minishop_schema.sql` |
| Cardinalité MCD erronée (`−1`) | Partie A.i : cardinalités justifiées et traduction DDL | FKs, `RB-04` à `RB-11`, scénarios SQL |

## A. Analyse de BD

La conception ci-dessous répond aux parties A, B et C demandées par le sujet officiel[^1]. Le SQL décrit les structures et traitements côté MySQL/MariaDB ; le programme PHP l’appelle par PDO avec des requêtes préparées et des appels `CALL sp_*`.

### A.i Modèle conceptuel de données — MCD

Conformément à la partie 3.A.i du sujet (p. 6), le Modèle Conceptuel des Données modélise 9 entités (`CLIENT`, `ADMINISTRATEUR`, `CATEGORIE`, `PRODUIT`, `COMMANDE`, `LIGNE_COMMANDE`, `ORDER_STATUS_HISTORY`, `PARAMETRE` et `STOCK_MOVEMENT_HISTORY`) et justifie chaque cardinalité ligne à ligne.

![Modèle Conceptuel des Données MiniShop à 9 entités](https://res.cloudinary.com/deh8oeyl0/image/upload/v1798479878/mcd_minishop.png)

*Figure 9 — Modèle Conceptuel des Données (MCD) complet à 9 entités.*

| Association | Entités & Cardinalités | Justification métier et structurelle | Traduction DDL |
|---|---|---|---|
| `PASSER` | `CLIENT` `(0,N)` — `COMMANDE` `(1,1)` | Un client inscrit peut n’avoir encore passé aucune commande ou en passer plusieurs (`RB-09`) ; toute commande appartient à un unique client (`RB-10`). | `id_client NOT NULL`, `FK ON DELETE RESTRICT` |
| `COMPORTER` | `COMMANDE` `(1,N)` — `LIGNE_COMMANDE` `(1,1)` | Une ligne n’a de sens qu’au sein d’une commande ; toute commande validée porte au moins une ligne (`RB-04`). | `id_commande NOT NULL`, `FK ON DELETE CASCADE` (brouillons) |
| `ETRE VENDU DANS` | `PRODUIT` `(0,N)` — `LIGNE_COMMANDE` `(1,1)` | Un article neuf peut ne pas encore être vendu ; chaque ligne de commande référence obligatoirement un unique produit. | `id_produit NOT NULL`, `FK ON DELETE RESTRICT` |
| `CLASSER` | `CATEGORIE` `(0,N)` — `PRODUIT` `(1,1)` | Une catégorie peut initialement être vide (`RB-08`) ; chaque produit est classé dans une seule catégorie (`RB-07`). | `id_categorie NOT NULL`, `FK ON DELETE RESTRICT` |
| `ETRE TRACÉE DANS` | `COMMANDE` `(0,N)` — `ORDER_STATUS_HISTORY` `(1,1)` | Chaque création ou changement d’état de commande génère une entrée d’audit rattachée à cette commande. | `order_id NOT NULL`, `FK ON DELETE CASCADE` |

*Tableau 15 — Justification détaillée des cardinalités du MCD.*

Refus explicites de conception à défendre devant le jury :
- Séparation physique `CLIENT` vs `ADMINISTRATEUR` : plutôt qu’une table `UTILISATEUR(role)`, deux tables aux attributs disjoints rendent structurellement impossible la création d’un compte administrateur depuis le formulaire d’inscription public (`SEC-10`).
- Pas de colonne `PRODUIT.id_commande` ni `COMMANDE.produits_csv` : la première empêcherait un produit d’être acheté plusieurs fois, la seconde violerait la 1FN.
- Autonomie de `STOCK_MOVEMENT_HISTORY` : conserve par *snapshot* l’identifiant, la référence et le nom du produit sans FK bloquante, afin de préserver l’historique d’audit même si un produit non vendu est supprimé.

### A.ii Modèle logique de données — MLD

![Modèle Logique des Données MiniShop](https://res.cloudinary.com/deh8oeyl0/image/upload/v1798479879/mld_minishop.png)

*Figure 10 — Modèle Logique des Données (MLD) issu de la dérivation du MCD.*

La traduction relationnelle suivante rend explicite le passage du MCD aux tables. Les listes sont volontairement synthétiques ; les types, index, contraintes et colonnes complémentaires figurent dans `sql/01_minishop_schema.sql`.

```text
CLIENT(id_client PK, nom, prenom, email UQ, mot_de_passe_hash, adresse_livraison, ...)
ADMINISTRATEUR(id_admin PK, nom, prenom, email UQ, mot_de_passe_hash, role, ...)
CATEGORIE(id_categorie PK, nom UQ, slug UQ, description)
PRODUIT(id_produit PK, reference UQ, nom, slug UQ, prix_ht, tva, prix_ttc, stock,
         id_categorie FK → CATEGORIE.id_categorie, ...)
COMMANDE(id_commande PK, numero UQ, id_client FK → CLIENT.id_client, statut,
          frais_port, montant_total, adresse_livraison, ...)
LIGNE_COMMANDE(id_ligne PK, id_commande FK → COMMANDE.id_commande,
               id_produit FK → PRODUIT.id_produit, quantite, prix_unitaire, total_ligne)
ORDER_STATUS_HISTORY(id PK, order_id FK → COMMANDE.id_commande, old_status,
                     new_status, changed_at, changed_by, changed_by_role)
PARAMETRE(cle PK, valeur, unite, commentaire, date_modification)
STOCK_MOVEMENT_HISTORY(id_mouvement PK, id_produit, reference_produit, nom_produit,
                       mode_mouvement, quantite, stock_avant, stock_apres, changed_at, ...)
```

*Extrait de code 1 — MLD relationnel : clés primaires, unicité métier et clés étrangères dérivées du MCD.*

Trois vues SQL complètent le MLD pour factoriser les règles de lecture récurrentes sans duplication en PHP : `v_etat_stock` (classification unifiée `RUPTURE` / `TRES_BAS` / `DISPONIBLE`), `v_catalogue` (produits visibles `visible = 1` avec catégorie et stock) et `v_commandes_client` (synthèse des commandes par client).

---

### A.iii Normalisation

Le sujet officiel (p. 6, section 3.A.iii) exige explicitement de traiter cinq points précis. Ils sont démontrés rigoureusement ci-dessous.

#### A.iii.1 Dépendances fonctionnelles identifiées

| Relation | Dépendances fonctionnelles non triviales (`X -> Y`) | Observations |
|---|---|---|
| `CLIENT` | `id_client -> nom, prenom, email, mot_de_passe_hash, telephone, adresse_livraison, code_postal, ville, actif, date_creation, derniere_connexion` ; `email -> id_client` | `email` est clé candidate (`RB-01`). |
| `ADMINISTRATEUR` | `id_admin -> nom, prenom, email, mot_de_passe_hash, role, actif, date_creation, derniere_connexion` ; `email -> id_admin` | `email` est clé candidate. |
| `CATEGORIE` | `id_categorie -> nom, slug, description` ; `nom -> id_categorie` ; `slug -> id_categorie` | `nom` et `slug` sont clés candidates. |
| `PRODUIT` | `id_produit -> reference, nom, slug, description, prix_ht, tva, stock, stock_initial, seuil_alerte, visible, image_url, id_categorie, ...` ; `reference -> id_produit` ; `slug -> id_produit` ; `(prix_ht, tva) -> prix_ttc` (dérivée) | La DF dérivée `(prix_ht, tva) -> prix_ttc` est maintenue par triggers `BEFORE INSERT/UPDATE`. |
| `COMMANDE` | `id_commande -> numero, id_client, adresse_livraison, statut, frais_port, montant_total, montant_avant_annulation, commentaire, date_commande, date_modification` ; `numero -> id_commande` | `adresse_livraison` et `frais_port` dépendent de `id_commande` (figées à l’instant de commande), non de `id_client`. |
| `LIGNE_COMMANDE` | `id_ligne -> id_commande, id_produit, quantite, prix_unitaire, total_ligne` | `prix_unitaire` dépend de `id_ligne` (snapshot `RB-06`), non du prix courant de `id_produit`. |
| `ORDER_STATUS_HISTORY` | `id -> order_id, old_status, new_status, changed_by, changed_by_role, commentaire, changed_at` | Clé technique `id` car deux transitions de test peuvent partager la même seconde. |
| `PARAMETRE` | `cle -> valeur, unite, comment, date_modification` | `cle` est la clé primaire naturelle. |
| `STOCK_MOVEMENT_HISTORY` | `id_mouvement -> id_produit, reference_produit, nom_produit, mode_mouvement, quantite, stock_avant, stock_apres, motif, changed_by, changed_by_role, changed_at` | Table d’audit en écriture seule. |

*Tableau 16 — Dépendances fonctionnelles identifiées sur les 9 tables.*

#### A.iii.2 Vérification formelle de la 1FN, 2FN et 3FN

| Table | 1FN | 2FN | 3FN | Démonstration |
|---|---|---|---|---|
| `CLIENT` / `ADMINISTRATEUR` | OUI | OUI | OUI | Attributs atomiques (adresse décomposée en `adresse_livraison`, `code_postal`, `ville`) ; clé primaire mono-attribut ; pas de DF `ville -> code_postal` valide en France (plusieurs communes partagent un même code postal). |
| `CATEGORIE` / `PARAMETRE` / `HISTORIES` | OUI | OUI | OUI | Attributs atomiques, clé primaire simple, aucune dépendance transitive. |
| `PRODUIT` | OUI | OUI | 3FN (dénormalisation verrouillée) | `prix_ttc` dépend transitivement de `prix_ht` et `tva`. Conservé pour permettre le filtrage indexé (`prix_ttc BETWEEN` dans `sp_search_products`, `ENF-01`), mais neutralisé par `trg_produit_ttc` et `trg_produit_ttc_update`, empêchant toute anomalie de mise à jour. |
| `COMMANDE` | OUI | OUI | 3FN (dénormalisation verrouillée) | `montant_total` est un agrégat des lignes + `frais_port`. Conservé comme montant contractuel facturé et vérifié par `trg_commande_transition_statut` (`RB-15`), rendant toute désynchronisation impossible. |
| `LIGNE_COMMANDE` | OUI | OUI | OUI | Une clé composée `(id_commande, id_produit)` aurait violé la 2FN (dépendance du prix à `id_produit` seul) et interdit deux lignes distinctes du même produit. L’identifiant de substitution `id_ligne` + le snapshot `prix_unitaire` garantissent strictement la 3FN. |

*Tableau 17 — Démonstration de normalisation 1FN / 2FN / 3FN.*

#### A.iii.3 Justification des clés primaires et étrangères

| Clé | Choix retenu | Justification | Anomalie évitée |
|---|---|---|---|
| PK `id_client`, `id_admin`, `id_categorie`, `id_produit`, `id_commande`, `id_ligne` | Entiers auto-incrémentés (clés de substitution) + `UK` sur `email`, `reference`, `slug`, `numero` | Des candidats naturels (`email`, `slug`) peuvent être corrigés ; des entiers courts optimisent jointures et index InnoDB tout en garantissant l’unicité métier via `UNIQUE KEY`. | Évite de devoir propager un changement d’e-mail sur toutes les clés étrangères de `COMMANDE`. |
| FK `produit.id_categorie` | `NOT NULL`, `ON DELETE RESTRICT`, `ON UPDATE CASCADE` | Tout produit appartient à une catégorie existante (`RB-07`) et une catégorie occupée ne peut être supprimée (`RB-14`). | Empêche les produits orphelins ou l’effacement d’un rayon non vide. |
| FK `commande.id_client` | `NOT NULL`, `ON DELETE RESTRICT` | Toute commande est rattachée à un client (`RB-10`) et son historique doit survivre (`RB-21`). | Empêche la perte d’historique lors de la suppression d’un compte. |
| FK `ligne_commande.id_commande` | `NOT NULL`, `ON DELETE CASCADE` | Identification faible : la ligne disparaît si un brouillon vide est purgé (`T-24`), tandis que `trg_commande_delete` interdit la suppression d’une commande validée. | Permet la purge propre des brouillons sans orphelins. |
| FK `ligne_commande.id_produit` | `NOT NULL`, `ON DELETE RESTRICT` | Empêche la suppression physique d’un produit déjà commandé (`RB-14`, `T-15`) ; `sp_delete_product` bascule alors `visible = 0`. | Préserve la cohérence des factures historiques. |
| FK `order_status_history.order_id` | `NOT NULL`, `ON DELETE CASCADE` | L’audit suit la commande (jamais supprimable après validation). | Cohérence de la piste d’audit. |

*Tableau 18 — Justification des clés primaires, uniques et étrangères.*

#### A.iii.4 Redondances identifiées et contrôles de non-contradiction

| Donnée redondante / dérivée | Nature | Pourquoi elle est conservée | Mécanisme de non-contradiction |
|---|---|---|---|
| `PRODUIT.prix_ttc` | Dérivée (`prix_ht`, `tva`) | Filtrage et tri par prix TTC indexés (`ENF-01`) | Triggers `trg_produit_ttc` et `trg_produit_ttc_update` |
| `LIGNE_COMMANDE.prix_unitaire` | Copie historique (`RB-06`) | Immutabilité du prix facturé si le tarif catalogue évolue | `trg_ligne_prix_snapshot` + `trg_ligne_immutable` |
| `LIGNE_COMMANDE.total_ligne` | Dérivée (`quantite * prix_unitaire`) | Lecture rapide des factures | `trg_ligne_prix_snapshot` + `trg_ligne_immutable` |
| `COMMANDE.montant_total` | Agrégat (`SUM(total_ligne) + frais_port`) | Valeur contractuelle figée (`RB-15`) | `trg_commande_transition_statut` + `sp_confirm_order` |
| `COMMANDE.adresse_livraison` | Copie historique (`CLIENT`) | Conserver l’adresse réelle de livraison même si le client déménage | Figée à la création de la commande |

*Tableau 19 — Inventaire des redondances maîtrisées (vérifiées par les requêtes de recette SQL).*

### A.iv Script SQL : installation et données de démonstration

La base est construite de manière reproductible par quatre scripts ordonnés :
- `sql/01_minishop_schema.sql` : création de la base (`utf8mb4_unicode_ci`), des 9 tables, des index (`FULLTEXT(nom, description)`, `idx_produit_visible`, `idx_commande_client`, `idx_commande_statut`), des 3 vues, et insertion du jeu de données de référence : 4 catégories, 36 produits (dont `POWER-010`, `POWER-030`, `MONTRE-032` en rupture `stock = 0`, `MICRO-007` au seuil d’alerte et `BRAC-012` masqué `visible = 0`), 3 clients, 1 administrateur `SUPER` (mots de passe hachés par `password_hash()`) et 4 paramètres (`frais_port = 4.90`, `franchise_port = 80.00`, `tva_defaut = 20.00`, `conservation_compte = 24`).
- `sql/02_minishop_procedures.sql` : 1 fonction (`fn_param`) et 18 procédures stockées.
- `sql/03_minishop_triggers.sql` : 16 déclencheurs.
- `sql/04_minishop_demo.sql` : création de 4 commandes de démonstration par appels réels `CALL sp_*` (deux `EN_PREPARATION` dont une bénéficiant de la franchise de port et une facturant `4,90 EUR`, un brouillon vide, et une `EXPEDIEE`), démontrant l’exécution effective des triggers dès le chargement.

Extrait représentatif du schéma DDL (`sql/01_minishop_schema.sql`) :

```sql
CREATE TABLE produit (
  id_produit   INT UNSIGNED NOT NULL AUTO_INCREMENT,
  reference    VARCHAR(30)  NOT NULL,
  nom          VARCHAR(150) NOT NULL,
  slug         VARCHAR(180) NOT NULL,
  prix_ht      DECIMAL(10,2) NOT NULL,
  tva          DECIMAL(5,2)  NOT NULL DEFAULT 20.00,
  prix_ttc     DECIMAL(10,2) NOT NULL,        -- dérivé, verrouillé par trigger (RB-16)
  stock        INT          NOT NULL DEFAULT 0,
  seuil_alerte INT          NOT NULL DEFAULT 3,
  id_categorie INT UNSIGNED NOT NULL,
  visible      TINYINT(1)   NOT NULL DEFAULT 1,
  CONSTRAINT pk_produit           PRIMARY KEY (id_produit),
  CONSTRAINT fk_produit_categorie FOREIGN KEY (id_categorie)
        REFERENCES categorie (id_categorie) ON UPDATE CASCADE ON DELETE RESTRICT,
  CONSTRAINT uk_produit_reference UNIQUE KEY (reference),
  CONSTRAINT uk_produit_slug      UNIQUE KEY (slug),
  CONSTRAINT ck_produit_prix      CHECK (prix_ht > 0),   -- RB-02
  CONSTRAINT ck_produit_stock     CHECK (stock >= 0)     -- RB-03
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
```

*Extrait de code 2 — Définition DDL de `produit` : identité technique, références métier uniques, intégrité référentielle et bornes de prix/stock.*

La lecture de ce DDL met en évidence quatre décisions de conception :

1. Identité stable : `id_produit` sert de clé technique aux jointures ; les identifiants visibles peuvent donc évoluer sans propager une modification dans les commandes historiques.
2. Unicité métier : `reference` et `slug` restent uniques. La première protège la référence de catalogue ; la seconde garantit qu’une URL publique identifie un seul produit.
3. Intégrité référentielle : la clé étrangère `fk_produit_categorie` interdit toute catégorie inexistante et son option `ON DELETE RESTRICT` empêche de supprimer un rayon contenant encore des produits.
4. Bornes locales : les contraintes `CHECK` rejettent immédiatement un prix nul ou négatif et un stock négatif. Elles constituent le premier rempart ; les procédures et déclencheurs complètent le contrôle lorsqu’une opération porte sur plusieurs tables ou dépend de l’état concurrent du stock.

---

## B. Procédures stockées demandées

Le sujet impose au minimum `5` procédures stockées ; MiniShop en livre 18, ainsi qu’une fonction (`fn_param`). Elles sont définies dans `sql/02_minishop_procedures.sql` et appelées par `app/Repository/` via PDO.

### B.1 Pourquoi utiliser une procédure stockée plutôt que tout réaliser directement en PHP ?
> *« Pourquoi utiliser une procédure stockée dans ce cas plutôt que réaliser toutes les opérations directement en PHP ? »*

| Aspect imposé par le sujet | Apport décisif de la procédure stockée (côté MySQL/MariaDB) | Conséquence si tout était codé uniquement en PHP |
|---|---|---|
| 1. Centralisation de la logique | `sp_create_order_from_basket`, `sp_confirm_order` et `sp_adjust_stock` portent une source unique de vérité (verrou -> contrôle stock -> calcul port -> écriture -> historique) partagée par le front-office, le back-office et tout futur import CLI/CSV. | Duplication des règles dans plusieurs contrôleurs/scripts, avec risque élevé qu’un nouveau parcours oublie le snapshot de prix (`RB-06`) ou le calcul du port (`RB-20`). |
| 2. Sécurité | Défense en profondeur : en production, le compte SQL applicatif peut ne disposer que du privilège `EXECUTE` sur les procédures et `SELECT` sur les vues, sans droit `UPDATE/DELETE` direct sur `produit` ou `commande`. | Une faille applicative exposerait directement les tables critiques à des altérations arbitraires de stock ou de montants. |
| 3. Transactions | Les instructions `START TRANSACTION` / `COMMIT` / `ROLLBACK` et les verrous `SELECT ... FOR UPDATE` s’exécutent de façon atomique au plus près des données sur le serveur SGBD, insensibles aux déconnexions ou timeouts réseau intermédiaires du script PHP. | Un crash PHP entre l’insertion de la commande et la décrémentation du stock (ou un `beginTransaction()` omis) provoquerait une corruption silencieuse des stocks. |
| 4. Réutilisabilité | `sp_search_products` sert indifféremment le visiteur (`p_admin = 0`) et l’administrateur (`p_admin = 1`) ; `sp_compute_shipping` est invoquée par le panier comme par la confirmation finale sans réécriture. | Divergence progressive des formules d’alerte ou de port entre les différents modules PHP. |
| 5. Contrôle des accès | Les procédures d’écriture critique vérifient leurs propres préconditions (`sp_confirm_order` contrôle l’appartenance `id_client`, `sp_delete_category` refuse toute catégorie occupée), formant un second rempart indépendant du code PHP. | La sécurité reposerait exclusivement sur la rigueur de chaque action HTTP appelante. |

*Tableau 20 — Réponse complète aux 5 volets de la question pédagogique sur les procédures stockées.*

Nuance critique d’ingénierie (frontière et coûts assumés) : les procédures stockées sont limitées aux opérations d’écriture multi-tables et décisions critiques ; les lectures simples restent des requêtes préparées PDO. Cette approche implique un couplage plus fort au dialecte MySQL/MariaDB, un débogage moins outillé qu’en PHP et le maintien de la parité avec le pilote secondaire `JsonStore`.

| Exemple du sujet officiel | Objet livré dans MiniShop | Explication de correspondance |
|---|---|---|
| `sp_create_order` | `sp_create_order` | Nom et rôle exacts (+ génération numéro `CMDAAAA-NNNNNN`). |
| `sp_add_order_item` | `sp_add_order_line` (+ `sp_create_order_from_basket`) | Adapté en `_line` par cohérence avec la table française `ligne_commande`. |
| `sp_update_order_status` | `sp_update_order_status` | Nom et rôle exacts (+ matrice `RB-11` et auteur tracé). |
| « Trigger 1 — Stock » | `trg_ligne_decrement_stock` + `trg_ligne_controle_insert` + `trg_ligne_restore_stock` | Décrémente à l’insertion, bloque avant négatif et restitue à l’annulation. |
| « Trigger 2 — Historique » (`ORDER_STATUS_HISTORY`) | `trg_history_statut` (`AFTER UPDATE`) + `trg_history_creation` (`AFTER INSERT`) | Table `order_status_history(id, order_id, old_status, new_status, changed_at, ...)` au format exact du sujet. |

*Tableau 21 — Correspondance nominative entre les exemples du sujet et les objets SQL livrés.*

## C. Triggers demandés

Le sujet impose au minimum `5` déclencheurs ; MiniShop en livre 16 dans `sql/03_minishop_triggers.sql`. Ils protègent l’intégrité des données même lors d’écritures SQL directes :
- Couverture « Trigger 1 — Stock » : `trg_ligne_controle_insert` (`BEFORE INSERT`) vérifie la disponibilité et lève `STOCK_INSUFFISANT` si besoin ; `trg_ligne_decrement_stock` (`AFTER INSERT`) soustrait `quantite` du stock produit ; `trg_ligne_restore_stock` (`AFTER DELETE`) restitue le stock lors de l’annulation avant expédition ou purge de brouillon.
- Couverture « Trigger 2 — Historique » : sur la table `order_status_history`, `trg_history_creation` enregistre la trace initiale `NULL -> BROUILLON` et `trg_history_statut` trace automatiquement tout changement de statut avec l’auteur et son rôle, conformément à l’automate de la Figure 11.

```sql
-- Extrait de sql/03_minishop_triggers.sql : Trigger 1 (contrôle + décrément)
CREATE TRIGGER trg_ligne_controle_insert
BEFORE INSERT ON ligne_commande
FOR EACH ROW
BEGIN
  DECLARE v_prix DECIMAL(10,2);
  DECLARE v_stock INT;
  SELECT prix_ttc, stock INTO v_prix, v_stock
    FROM produit WHERE id_produit = NEW.id_produit;
  IF v_prix IS NULL THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'PRODUIT_INTROUVABLE';
  END IF;
  IF v_stock < NEW.quantite THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'STOCK_INSUFFISANT';
  END IF;
END;

CREATE TRIGGER trg_ligne_decrement_stock
AFTER INSERT ON ligne_commande
FOR EACH ROW
BEGIN
  UPDATE produit
     SET stock = GREATEST(stock - NEW.quantite, 0)
   WHERE id_produit = NEW.id_produit;
END;
```

*Extrait de code 3 — Chaîne de déclencheurs protégeant l’insertion d’une ligne de commande et la décrémentation du stock.*

Les repères suivants expliquent la séquence de protection :

1. Lecture avant écriture : `SELECT ... INTO` récupère le prix et le stock de l’article concerné dans le SGBD, plutôt que de faire confiance à une valeur transmise par le navigateur.
2. Rejet métier explicite : les deux instructions `SIGNAL SQLSTATE '45000'` arrêtent l’insertion lorsque le produit est absent ou que la quantité demandée dépasse le stock disponible. Le code retourné est ensuite traduit par la couche applicative en message utilisateur.
3. Décrément conditionnel : le déclencheur `AFTER INSERT` ne s’exécute qu’après la validation précédente. `GREATEST(..., 0)` ajoute une borne défensive ; la garantie déterminante reste le contrôle préalable associé au verrouillage transactionnel de la procédure appelante.

Cette combinaison évite qu’une concurrence ne transforme silencieusement une rupture en stock nul et conserve la règle même si une écriture SQL contourne un contrôleur PHP.

![Automate des états et transitions d’une commande](https://res.cloudinary.com/deh8oeyl0/image/upload/v1798479874/etats_commande.png)

*Figure 11 — Automate à 6 états du cycle de vie d’une commande contrôlé par `trg_commande_transition_statut`.*

## Limites de portée et sources exécutables

Les quatre fichiers SQL sont les sources d’exécution : ce document en explique les décisions sans en dupliquer l’intégralité. Les procédures et triggers servent la cible MySQL/MariaDB/PDO ; les noms, versions exactes et scénarios de recette sont précisés dans [`04-conception-bd-et-sql.md`](04-conception-bd-et-sql.md) et [`02-document-tests-validation.md`](02-document-tests-validation.md). Les éléments de passage à l’échelle, les services externes et les optimisations non implémentées restent hors du périmètre de cette remise.

## Référence appelée

[^1]: NGUYEN, Thanh-Phuong. *Sujet officiel SAÉ 302 — MiniShop : cahier des charges, spécifications du système, conception BD/SQL, application PHP/PDO et barème*. Nice : IUT Nice Côte d’Azur, Université Côte d’Azur, 2026, p. 6–8. Exemplaire versionné : [`sujetSAE.pdf`](sujetSAE.pdf), SHA-256 `73fa78d71640227956d9215c947feab41b62879f47881152abb219773fa6bc2a`.
