# i. MiniShop — Document de spécification du système

| Information | Valeur |
|---|---|
| Projet | MiniShop — application e-commerce avec front-office et back-office |
| Cadre | SAÉ — Situation d’Apprentissage et d’Évaluation · BUT Informatique / Licence 3 · Université Côte d’Azur |
| Source de rédaction | Reprise structurée des chapitres 1 et 2 du rapport universitaire [`27-rapport-universitaire-projet-minishop.md`](27-rapport-universitaire-projet-minishop.md) |
| Référentiel | [`sujetSAE.pdf`](sujetSAE.pdf), p. 1 à 5 et p. 8–9 |
| Portée | Document autonome de remise ; le rapport complet, le CDC détaillé et les sources de code restent les références approfondies. |

> Ce document reprend sans réécriture de fond les sections du rapport consacrées au besoin, aux règles métier, aux contraintes, à l’UML, à la sécurité et à l’architecture. Les diagrammes, les tableaux et les extraits de code restent liés aux fichiers versionnés du dépôt. La palette institutionnelle, les blocs de code et la typographie sont appliqués par les convertisseurs Markdown du projet lors de la production des formats HTML, PDF et DOCX.

## Référentiel et contrôle de couverture du barème officiel

| Pénalité officielle (p. 8–9) | Partie reprise dans ce document | Preuve principale |
|---|---|---|
| Diagramme UML manquant (`−1`) | Chapitre 2 : cas d’utilisation, classes et quatre séquences | Figures 1 à 7 et sources `docs/diagrams/` |
| Solutions de sécurité manquantes (`−2`) | §2.5 : SQLi, mots de passe, XSS, sessions et IDOR ; extrait CSRF/CSP | `app/Security/`, `public/index.php`, contrôles sécurité |
| Règle métier manquante (`−2`) | §1.3 : `RB-01` à `RB-11`, puis extensions MiniShop séparées | CDC et tests SQL/fonctionnels |
| Contrainte technique manquante (`−2`) | §1.4 : `CT-01` à `CT-12`, avec décisions projet distinguées du sujet | `README.md`, `STACK.md`, sources applicatives |
| Analyse d’architecture manquante (`−2`) | §2.6 : MVC trois couches, routeur, responsabilités et persistance | Figure 8 et `ARCHITECTURE.md` |

> Le tableau prépare la vérification des pénalités ; il ne constitue pas une note. La conclusion détaillée de l’audit est disponible dans [`29-audit-specification-systeme.md`](29-audit-specification-systeme.md).

## Introduction générale

Dans le cadre du BUT Informatique à l’IUT Nice Côte d’Azur, la SAÉ 302 place les étudiants dans une situation d’ingénierie complète : concevoir, modéliser, implémenter, sécuriser et valider une application Web. Le projet MiniShop répond au besoin d’une entreprise qui souhaite remplacer un suivi artisanal des ventes, fondé sur des tableurs, par une boutique en ligne structurée. Le système attendu doit offrir un front-office pour les visiteurs et les clients, ainsi qu’un back-office réservé aux gestionnaires, tout en garantissant la cohérence des données de catalogue, de stock et de commande.

Toutefois, un suivi non transactionnel rend impossible une gestion fiable de l’activité commerciale : deux achats simultanés peuvent conduire à une survente, une modification de prix peut altérer l’historique d’une commande et l’absence de journal d’audit empêche de retracer précisément une évolution de stock ou de statut. La problématique est donc la suivante : comment concevoir une application e-commerce en PHP orienté objet, sans framework, capable de préserver l’intégrité des stocks sous accès concurrents, de figer les données financières d’une commande et de résister aux vulnérabilités Web courantes, tout en restant portable et démontrable dans un cadre pédagogique ?

Pour répondre à cet enjeu, MiniShop met en œuvre une architecture MVC sans framework, un accès aux données via PDO, une base relationnelle normalisée et des mécanismes de sécurité applicative. Le projet associe notamment la modélisation Merise et UML 2.5, les contraintes SQL, procédures stockées et déclencheurs, une séparation des rôles, la protection contre les attaques Web usuelles et une stratégie de tests reproductibles. Son objectif n’est donc pas seulement de livrer une boutique utilisable : il s’agit également de démontrer, par le code, les données et les campagnes de validation, que les règles métier essentielles sont effectivement respectées.

Le rapport suit cette démarche de façon progressive. D’abord, le premier chapitre traduit le cahier des charges en besoins, acteurs, règles métier et contraintes techniques. Ensuite, les chapitres 2 et 3 présentent la modélisation UML, les choix de sécurité et la conception relationnelle de la base de données. Puis, le chapitre 4 détaille la réalisation applicative, le design, les tests et les performances, tandis que le chapitre 5 traite de l’exploitation, de la conformité et de la gouvernance. Enfin, les chapitres 6 à 8 ouvrent la réflexion sur l’industrialisation, proposent un manuel d’utilisation et rendent compte de l’activité du binôme ; les références et les annexes techniques complètent les éléments utiles à la compréhension et à la maintenance du projet.

---

---

## 1. Cahier des charges et analyse du besoin

### 1.0 Lecture contractuelle du besoin

Cette première partie s’adresse en priorité au commanditaire : elle fixe le besoin avant toute discussion d’implémentation. Les formulations au futur et les critères mesurables constituent la référence de portée ; les chapitres suivants décrivent ensuite la solution effectivement réalisée et les résultats de validation.

| Besoin analysé | Engagement attendu du système | Critère de réception associé |
|---|---|---|
| Catalogue et recherche | MiniShop devra permettre de consulter, rechercher et filtrer des produits visibles, sans accès administrateur. | Les parcours `Visiteur` couvriront catégories, recherche, filtres et fiche produit. |
| Vente sans incohérence | Le système devra refuser toute commande impossible à honorer et conserver le prix appliqué lors de l’achat. | Les règles `RB-03`, `RB-04`, `RB-05` et `RB-06` seront vérifiées en PHP et en base. |
| Gestion interne | Les administrateurs autorisés devront administrer produits, catégories, stocks et commandes selon leur rôle. | Les parcours `GESTIONNAIRE` et `SUPER` respecteront le moindre privilège. |
| Qualité de service | L’application devra rester utilisable avec le volume de référence et protéger les données d’authentification. | Les exigences `ENF-01` à `ENF-22` et les contrôles de sécurité constitueront les preuves attendues. |

### 1.1 Analyse du sujet, de l’existant et de l’environnement d’utilisation

Le sujet place MiniShop dans le contexte d’un commerce de matériel informatique, audio, accessoires et objets connectés qui souhaite numériser sa vente à distance. Il s’agit d’une maquette pédagogique : l’entreprise et ses données commerciales sont fictives, mais les difficultés à résoudre correspondent à celles d’une petite structure qui centralise encore catalogue, stock et commandes dans des documents bureautiques. L’analyse porte donc à la fois sur le besoin métier et sur les contraintes imposées par le référentiel de la SAÉ 302.

L’existant repose sur un catalogue diffusé manuellement, des commandes reçues par téléphone ou courriel et un tableur partagé pour le suivi des stocks. Cette organisation ne fournit ni recherche autonome pour le client, ni mise à jour atomique des quantités, ni historique fiable des prix ou des changements de statut. Deux personnes peuvent notamment enregistrer une vente sur le même article sans coordination ; le stock devient alors incohérent. L’application à concevoir doit remplacer ces échanges dispersés par une source de vérité relationnelle et des parcours distincts selon le rôle de l’utilisateur.

L’environnement cible comprend trois espaces complémentaires : un navigateur Web utilisé par les visiteurs et clients, un navigateur utilisé par les gestionnaires pour le back-office, et un serveur applicatif PHP relié à une base MySQL/MariaDB. Le front-office doit rester accessible sur un poste courant, avec ou sans JavaScript pour les parcours essentiels ; le back-office est protégé par authentification et contrôle des droits. Dans le périmètre de la maquette, le paiement, l’expédition et la messagerie sont simulés : aucune donnée bancaire réelle ni aucune intégration à un système d’information externe ne doivent être utilisés. Les documents qui fondent cette analyse sont recensés et orientés dans l’Annexe F.

| Élément analysé | Limite de l’existant | Réponse attendue de MiniShop |
|---|---|---|
| Catalogue et disponibilité | Fichiers diffusés et stock mis à jour manuellement ; aucune recherche ni garantie de fraîcheur. | Catalogue centralisé, recherche et filtres ; disponibilité issue de la donnée applicative. |
| Prise de commande | Appels et courriels recopiés dans un tableur ; prix et quantités peuvent diverger. | Panier, validation contrôlée, prix figé à l’achat et historique de commande. |
| Gestion interne | Absence de séparation entre les intervenants et de trace exploitable. | Back-office réservé, rôles différenciés, mouvements de stock et changements de statut tracés. |
| Écosystème technique | Aucun SI tiers ni paiement réel dans la maquette. | PHP/PDO, MySQL ou MariaDB, HTML/CSS/JS natifs ; interfaces externes explicitement simulées. |

MiniShop devra donc proposer une boutique e-commerce avec un front-office pour les visiteurs et clients ainsi qu’un back-office d’administration. Sur le plan opérationnel, le système devra : (1) offrir une navigation fluide respectant le seuil `ENF-01` (`p95 < 500 ms`), (2) prévenir les surventes et préserver la fiabilité comptable des commandes et factures, et (3) fournir à l’équipe de gestion des outils traçables pour administrer catalogue, catégories, mouvements de stock et expéditions.

| Compétence exigée par le sujet officiel | Traduction concrète dans MiniShop | Preuve dans le dépôt |
|---|---|---|
| 1. Conception & modélisation de BD | MCD à 9 entités, MLD 3FN, 2 dénormalisations verrouillées | `docs/04-conception-bd-et-sql.md`, `mcd_minishop.png` |
| 2. SQL et MySQL / MariaDB | DDL InnoDB `utf8mb4`, `CHECK`, `FULLTEXT`, `3` vues, jeu de démo par `CALL` | `sql/01_minishop_schema.sql`, `sql/04_minishop_demo.sql` |
| 3. Développement PHP | PHP `8.2+` en typage strict (`declare(strict_types=1)`), zéro framework | `app/`, `public/index.php` |
| 4. Programmation orientée objet | Espaces de noms `App\`, contrat `StoreInterface`, hiérarchie `Controller` | `app/Controller/`, `app/Repository/`, `app/Model/` |
| 5. Accès aux BD avec PDO | `SqlStore` et `DbConnexion`, `ATTR_EMULATE_PREPARES => false` | `app/Config/DbConnexion.php`, `SqlStore.php` |
| 6. Programmation côté client JS | Amélioration progressive du panier, i18n FR/EN, fuseau horaire local | `public/js/panier.js`, `ui.js`, `i18n-en.js` |
| 7. Authentification & sessions | Sessions strictes, séparation `client_id` / `admin_id`, régénération ID | `app/Security/Auth.php`, `AuthController.php` |
| 8. Sécurité des applications Web | PDO préparé, `e()` + CSP, `Csrf::verifier()` (`hash_equals`), bcrypt, IDOR | `app/Security/`, `tests/security/controles.sh` (`11/11`) |
| 9. Procédures stockées | 18 procédures + 1 fonction (`fn_param`), verrous `FOR UPDATE` | `sql/02_minishop_procedures.sql` |
| 10. Déclencheurs (triggers) | 16 triggers (`stock`, `prix_ttc`, `snapshot`, `ORDER_STATUS_HISTORY`) | `sql/03_minishop_triggers.sql` |
| 11. Tests et validation Web | PHPUnit (`57/57`), SQL (`29/29`), E2E (`105/105`), concurrence (`8/8`) | `tests/`, `docs/02`, `docs/pv-recette.md` |

*Tableau 1 — Couverture des 11 compétences pédagogiques imposées par le cahier des charges.*

### 1.2 Analyse des besoins et spécifications fonctionnelles

Les besoins fonctionnels sont formulés du point de vue des utilisateurs : le système doit permettre au visiteur de découvrir l’offre, au client de préparer puis suivre ses achats et au personnel autorisé de maintenir le catalogue et de piloter les commandes. Les fonctionnalités sont précisées par des parcours, des préconditions et des critères de réception afin d’éviter une spécification limitée à une simple liste d’écrans.

Le cahier des charges définit trois acteurs principaux (`Visiteur`, `Client`, `Administrateur`), que la conception raffine en dissociant l’acteur `Administrateur` en deux niveaux de privilèges (`GESTIONNAIRE` et `SUPER`) conformément au principe de moindre privilège formulé par l’OWASP ASVS (exigence V4.1.3)[^2] :
- Le Visiteur : consulte librement le catalogue, les catégories, la recherche multicritères, les fiches produits, les mentions légales et la page de contact, et constitue un panier temporaire en session.
- Le Client authentifié : gère son compte et son mot de passe, consulte son historique de commandes, transforme son panier en commande validée et peut demander l’annulation avant expédition.
- L’Administrateur `GESTIONNAIRE` : gère au quotidien les produits, les catégories, les mouvements de stock (avec motif obligatoire) et le cycle d’expédition des commandes.
- L’Administrateur `SUPER` : dispose en plus du privilège exclusif d’administrer l’équipe d’administration (`/admin/equipe`) et les paramètres globaux de la boutique (`/admin/parametres` : TVA, frais de port, seuil de gratuité, durée de conservation).

| Acteur | Fonctionnalités exigées par le sujet officiel | Extensions livrées dans MiniShop |
|---|---|---|
| Visiteur | (1) Consulter les catégories ; (2) Rechercher un produit ; (3) Filtrer les produits ; (4) Consulter la fiche détaillée d’un produit ; (5) Créer un compte. | Tri multicritères, pagination plafonnée (`12` à `60`), panier visiteur conservé jusqu’à connexion, préférences langue/UTC, formulaire contact. |
| Client | (1) Se connecter / se déconnecter ; (2) Modifier ses informations ; (3) Ajouter des produits au panier ; (4) Modifier les quantités ; (5) Supprimer des produits du panier ; (6) Valider une commande ; (7) Consulter son historique de commandes. | Changement sécurisé de mot de passe, adresse de livraison structurée pré-remplie, annulation client en 2 étapes avant expédition (`UC-09`). |
| Administrateur (`GESTIONNAIRE` & `SUPER`) | (1) Ajouter / modifier / supprimer une catégorie ; (2) Ajouter / modifier / supprimer un produit ; (3) Modifier le stock ; (4) Consulter les commandes ; (5) Modifier le statut d’une commande. | Tableau de bord CA/alertes, ajustement de stock `DELTA` avec motif tracé (`stock_movement_history`), annulation admin 2 étapes, gestion équipe et paramètres réservée à `SUPER`. |

*Tableau 2 — Correspondance exhaustive entre les fonctionnalités demandées et les fonctionnalités livrées.*

Périmètre hors maquette assumé : afin de concentrer l’effort d’ingénierie sur l’architecture transactionnelle et la sécurité, les paiements bancaires et l’expédition logistique sont simulés, et les messages envoyés via `/contact` sont journalisés localement (`var/log/contact.jsonl`) sans serveur SMTP externe.

#### 1.2.1 Parcours de référence, écrans et diagrammes d’analyse

Les spécifications fonctionnelles se matérialisent dans les parcours ci-dessous. Les écrans de référence sont décrits par leur objectif, leurs entrées et leur résultat attendu ; la direction artistique, les composants et les règles d’accessibilité qui les concrétisent sont détaillés au § `4.2`.

| Parcours ou écran de référence | Utilisateur | Spécification fonctionnelle vérifiable | Modèle d’analyse associé |
|---|---|---|---|
| Catalogue, recherche et filtres | Visiteur | Consulter les catégories et produits visibles, rechercher, filtrer, trier et ouvrir une fiche sans compte. | Cas d’utilisation `UC-01` à `UC-03` ; séquence de recherche (§ `2.4`). |
| Compte, panier et commande | Client | Créer un compte, modifier les quantités, connaître le TTC et le port avant confirmation, puis consulter l’historique. | Cas d’utilisation `UC-04` à `UC-09` ; activité et séquence de commande (§ `2.1`, § `2.4`). |
| Catalogue et stocks | Gestionnaire | Créer, modifier ou retirer un produit, ajuster le stock avec motif et empêcher toute valeur négative. | Cas d’utilisation `UC-10` à `UC-12` ; diagramme de classes et MCD (§ `2.3`, § `3.1`). |
| Commandes et paramétrage | Gestionnaire / SUPER | Consulter les commandes, appliquer exclusivement les transitions autorisées et réserver l’équipe/les paramètres au rôle `SUPER`. | Cas d’utilisation `UC-13` à `UC-14` ; automate d’états (§ `3.4`). |

Les diagrammes UML et Merise ne sont pas décoratifs : ils servent à lever les ambiguïtés avant la réalisation. Le diagramme de cas d’utilisation fixe la frontière des services rendus, le diagramme de classes et le MCD portent les concepts métier et leurs cardinalités, tandis que les diagrammes de séquence précisent les échanges sensibles (authentification, recherche, panier et commande). Ils sont regroupés et commentés au chapitre 2, puis la traduction relationnelle est établie au chapitre 3 afin de ne pas mélanger l’analyse du besoin et le détail d’implémentation.

### 1.3 Règles métier officielles (`RB-01` à `RB-11`) et extensions (`RB-12` à `RB-21`)

Les 11 contraintes spécifiques du métier inscrites au sujet officiel (p. 2) sont toutes formalisées, appliquées à deux niveaux (PHP + SGBD selon `ENF-19`) et associées à des scénarios de test dédiés :

| Code | Énoncé officiel du sujet / règle étendue | Application en base (`sql/`) et en PHP | Scénario associé |
|---|---|---|---|
| RB-01 | L’adresse e-mail d’un client doit être unique. | Contrainte `UNIQUE KEY uk_client_email` + vérification `sp_create_account` / `sp_update_client` | `T-04`, `F-07` |
| RB-02 | Le prix d’un produit doit être strictement positif. | `CHECK ck_produit_prix (prix_ht > 0)` | `T-01` |
| RB-03 | Le stock ne peut jamais être négatif. | `CHECK ck_produit_stock (stock >= 0)` + `trg_produit_regles` + `sp_adjust_stock` | `T-02`, `T-03`, `T-19` |
| RB-04 | Une commande validée doit contenir au moins une ligne. | Vérification dans `sp_confirm_order` + `trg_commande_delete` | `T-16`, `T-24` |
| RB-05 | La quantité commandée doit être strictement supérieure à zéro. | `CHECK ck_ligne_quantite (quantite > 0)` + `sp_add_order_line` | `T-06`, `T-07` |
| RB-06 | Le prix enregistré dans `LIGNE_COMMANDE` correspond au prix au moment de l’achat. | `trg_ligne_prix_snapshot` (`BEFORE INSERT`) + `trg_ligne_immutable` (`BEFORE UPDATE`) | `T-11`, `T-23`, `F-17` |
| RB-07 | Un produit appartient à une seule catégorie. | `produit.id_categorie NOT NULL` + FK `ON DELETE RESTRICT` | `T-14` |
| RB-08 | Une catégorie peut contenir zéro ou plusieurs produits. | Cardinalité `(0,N)` côté `CATEGORIE` (catégorie vide autorisée) | `F-01` |
| RB-09 | Un client peut passer plusieurs commandes. | `commande.id_client` FK `RESTRICT` ; plusieurs commandes peuvent référencer le même client. | `T-17`, `F-19` |
| RB-10 | Une commande appartient à un seul client. | `commande.id_client NOT NULL` + contrôle d’appartenance `sp_confirm_order` / `CommandeController` | `T-17`, `T-18` |
| RB-11 | Une commande peut avoir des états. Le sujet s’arrête après les deux-points : MiniShop choisit `BROUILLON`, `EN_PREPARATION`, `PAYEE`, `EXPEDIEE`, `LIVREE`, `ANNULEE` et les trace dans une machine à états. | Matrice de transitions dans `trg_commande_transition_statut` + journal `order_status_history` | `T-12`, `T-13`, `T-22` |
| RB-12…21 | *Extensions MiniShop :* hachage bcrypt 8 car. min. (`RB-12`), séparation `SUPER`/`GESTIONNAIRE` (`RB-13`), intégrité référentielle (`RB-14`), immutabilité des montants (`RB-15`) et des commandes validées (`RB-21`), calcul auto `prix_ttc` (`RB-16`), masquage des produits (`RB-17`/`RB-19`), anti-survente (`RB-18`), frais de port (`RB-20`). | Triggers blocs B/D, `sp_compute_shipping`, `fn_param`, `PanierSession` | `T-05`, `T-08`, `T-10`, `T-28`, `T-29` |

*Tableau 3 — Réponse détaillée aux 11 contraintes métier officielles et aux règles complémentaires.*

### 1.4 Contraintes techniques (`CT-01` à `CT-12`), état de l’art et benchmarks comparatifs

Un jury universitaire ou d’école d’ingénieurs attend que les choix technologiques ne soient pas subis comme une simple contrainte d’énoncé, mais justifiés face à l’état de l’art. Cette section expose d’abord les contraintes du socle PHP, puis confronte PHP 8.2+ aux autres langages serveur, MySQL/MariaDB aux autres SGBD, et explicite enfin les raisons techniques et opérationnelles du recours à MariaDB en compatibilité MySQL 8.0.

#### 1.4.1 Contraintes techniques et comparatif des architectures PHP

Les douze identifiants techniques MiniShop (`CT-01` à `CT-12`) structurent la réponse au sujet. Celui-ci impose explicitement PHP/MySQL/PDO, MVC, procédures, déclencheurs, sécurité, GitLab, un document de tests, un script SQL et une soutenance (p. 5–9)[^1]. Les seuils de versions PHP/MySQL/MariaDB, l’absence de framework ou de CDN, le routage sous `public/` et la séparation détaillée front-office/back-office sont des arbitrages MiniShop, pas des contraintes textuellement prescrites. Les Tableaux 4 et 5 expliquent ces arbitrages.

| Critère d’évaluation | PHP 8.2+ natif (`declare(strict_types=1)`) — *Choix retenu* | Framework lourd (Symfony 7 / Laravel 11) | Micro-framework (Slim) |
|---|---|---|---|
| Conformité pédagogique SAÉ | Maximale : zéro dépendance opaque, maîtrise complète du routeur, des sessions, du CSRF et de PDO | Moyenne : masque les mécanismes HTTP/CSRF/SQL sous-jacents | Bonne, mais introduit Composer et middlewares tiers |
| Surface d’attaque & dépendances | Minimale : `0` bibliothèque tierce en exécution (`vendor/` absent en production, `CT-01`/`ENF-20`) | Élevée : dizaines de paquets externes à auditer | Modérée |
| Latence à froid | Excellente (`p95 = 6,0 ms` mesuré sans infrastructure complexe) | Plus lourde (initialisation conteneur DI) | Bonne |
| Effort d’implémentation | Plus élevé : écriture manuelle du routeur blanc, du moteur de vues et des gardes | Faible grâce aux composants standards | Intermédiaire |

*Tableau 4 — Contraintes techniques (`CT-01`–`CT-12`) et comparatif multicritères du socle PHP.*

| Critère d’évaluation | Contrat `StoreInterface` (`SqlStore` PDO + `JsonStore`) — *Choix retenu* | ORM complet (Doctrine / Eloquent) | SQL procédural mélangé aux vues |
|---|---|---|---|
| Exploitation des triggers & procédures | Directe via `SqlStore` avec `ATTR_EMULATE_PREPARES = false` et détection de capacités | Complexe : l’ORM maintient un cache d’entités désynchronisé par les triggers | Directe mais couple fortement l’HTML au SQL |
| Portabilité et résilience de démo | Totale : bascule `STORAGE_DRIVER=json` hors ligne sans SGBD | Dépendance stricte au SGBD | Nulle sans SGBD |
| Coût de maintenance | Modéré : maintien de la parité entre `SqlStore` et `Triggers.php` | Faible sur du CRUD simple | Faible maintenabilité (dette technique) |

*Tableau 5 — Comparatif des stratégies d’accès aux données (`StoreInterface` vs ORM).*

---

#### 1.4.2 Benchmark comparatif : PHP 8.2+ natif face aux autres langages serveur

Le choix d’un langage côté serveur pour un site e-commerce transactionnel conditionne à la fois la latence par requête, l’isolation mémoire entre clients, la simplicité d’exploitation sur hébergement mutualisé et la facilité de raccordement à un SGBD relationnel. Le Tableau 6 compare PHP 8.2/8.4 (avec OPcache et typage strict) à cinq écosystèmes concurrents majeurs du développement Web moderne.

| Critère d’ingénierie | PHP 8.2 / 8.4 (OPcache, sans framework) — *Retenu* | Python 3.12 (Django / FastAPI) | Node.js 22 / TypeScript (Express / Nest) | Java 21 (Spring Boot) | Go 1.23 (`net/http`) |
|---|---|---|---|---|---|
| Modèle d’exécution | *Shared-nothing* par requête (PHP-FPM + bytecode en mémoire partagée OPcache) | Processus WSGI/ASGI persistants (souvent limités par le GIL sur CPU pur hors *async*) | Boucle d’événements mono-thread (*event loop*) asynchrone | JVM persistante multi-threads avec compilateur JIT C2 | Binaire natif compilé avec goroutines légères |
| Empreinte mémoire au repos | Très faible (~`20`–`40 Mo` par worker FPM, quasi nulle hors pic sous Apache) | Modérée (`60`–`150 Mo` par worker Gunicorn/Uvicorn) | Modérée (`50`–`120 Mo` par instance Node) | Élevée (`250`–`600 Mo` pour une JVM Spring Boot) | Très faible (`15`–`30 Mo` pour tout le serveur) |
| Temps de démarrage à froid | Quasi instantané (ms, OPcache préchargé) | Rapide (quelques centaines de ms) | Rapide (< 500 ms) | Lent (`2` à `8 s` de démarrage contexte IoC) | Quasi instantané (< 50 ms) |
| Isolation des fautes & sessions | Natif : une fuite ou exception fatale dans une requête n’affecte jamais les autres requêtes | Processus partagé : une fuite mémoire ou un état global mal nettoyé pollue le worker | Critique : une exception synchrone non interceptée fait tomber tout le processus Node | Bonne (isolation par thread), mais pile complexe | Bonne, mais gestion manuelle de l’état |
| Accès SGBD relationnel | Natif et standardisé via PDO (`ATTR_EMULATE_PREPARES => false`, zéro ORM) | DB-API 2.0 / SQLAlchemy / ORM Django | Pilotes `mysql2` / Prisma / Drizzle (asynchrones) | JDBC + JPA/Hibernate (lourd avec triggers) | `database/sql` natif |
| Déploiement hébergement académique (LineServ / Apache) | Direct (`100 %` compatible) : simple dépôt FTP/Git derrière `mod_rewrite` et `.htaccess` | Nécessite un serveur ASGI/WSGI + reverse proxy dédié | Nécessite un daemon Node managé (`pm2` / systemd) + proxy | Nécessite un serveur d’applications ou conteneur dédié | Nécessite l’exécution d’un binaire système et reverse proxy |
| Débit / Latence pour CRUD e-commerce I/O-bound | Très élevé : sur la VM de recette Debian 13, p95 = 6,0 ms en HTTP sans framework | Bon sur FastAPI async, plus lent sur Django ORM lourd | Très bon sur I/O non bloquant, sensible aux calculs CPU | Excellent en régime établi (*warm JVM*) | Excellent (référence sur très haute concurrence) |

*Tableau 6 — Benchmark multicritères comparant PHP 8.2+ sans framework aux principaux langages backend.*

Analyse critique du comparatif PHP :
- Où PHP 8.2+ sans framework excelle : sur une architecture orientée requêtes Web transactionnelles classiques (*request-response* HTML + API JSON), le modèle *shared-nothing* garantit une isolation parfaite entre requêtes (aucune fuite d’état client entre deux sessions concurrentes) et supprime tout processus daemon applicatif sur l’hébergement cible (*LineServ*). Couplé à l’absence totale de framework tiers, l’application démarre en quelques millisecondes et offre une latence mesurée à `6,0 ms` au 95e centile sur VM Debian 13, soit plus de `80` fois sous le seuil `ENF-01` (`500 ms`).
- Où d’autres langages surpasseraient PHP : pour des services temps réel à connexions WebSockets persistantes massives (chat, streaming) ou du calcul intensif / *machine learning*, Go ou Node.js (pour l’asynchronisme natif) et Python (pour l’écosystème scientifique) sont plus adaptés. Pour un e-commerce MVC classique adossé à MariaDB, PHP 8.2+ offre toutefois le meilleur compromis sobriété / performance / déployabilité.

---

#### 1.4.3 Benchmark comparatif des SGBD : MySQL / MariaDB face aux autres moteurs

Le choix du moteur de base de données constitue le cœur de la fiabilité d’un site marchand, car c’est lui qui arbitre la concurrence sur les stocks (`RB-03`, `RB-18`) et la pérennité comptable (`RB-06`, `RB-15`). Le Tableau 7 met en regard MySQL / MariaDB (InnoDB) face aux quatre alternatives majeures du marché.

| Critère d’ingénierie | MySQL 8.0 / MariaDB 10.6–11.8 (InnoDB) — *Retenu* | PostgreSQL 16 | SQLite 3 | MongoDB 7 (NoSQL Document) | Oracle / SQL Server (propriétaires) |
|---|---|---|---|---|---|
| Conformité ACID & niveau de verrouillage | ACID complet via InnoDB ; verrous fins au niveau ligne (`SELECT ... FOR UPDATE`) | ACID complet (MVCC strict) ; verrous ligne et contraintes `EXCLUDE` | ACID complet, mais verrou global sur tout le fichier lors d’une écriture | Transactions multi-documents plus lourdes et plus lentes en écriture | ACID complet très avancé |
| Comportement sous concurrence d’achat (`20` acheteurs / `12` unités) | Sérialisation fluide ligne par ligne sur `produit(id_produit)` : `0` survente mesurée | Excellent (MVCC très robuste sans *gap-lock* parfois piégeux) | Risque élevé d’erreur `SQLITE_BUSY` sous écritures simultanées | Nécessite des transactions répliquées ou `$inc` conditionnels sans FK natives | Excellent |
| Intégrité référentielle & normalisation 3FN | Native (`FOREIGN KEY RESTRICT/CASCADE`, `UNIQUE`, `CHECK` effectifs) | La plus stricte et complète du monde open source (DDL transactionnel inclus) | `PRAGMA foreign_keys = ON` désactivé par défaut si non rappelé | Aucune clé étrangère ni jointure relationnelle normalisée native | Complète |
| Procédures stockées & triggers | Standards SQL/PSM (`BEGIN ... END`), matures pour `18` procédures + `16` triggers | PL/pgSQL très puissant (et `CREATE FUNCTION` + `TRIGGER` séparés) | Pas de procédures stockées (triggers limités) | Agrégation / JS côté serveur sans équivalent déclencheur SQL standard | PL/SQL / T-SQL très riches |
| Coût de licence & disponibilité universitaire / mutualisée | Gratuit, open source, préinstallé sur `99 %` des hébergements LAMP et VMs IUT | Gratuit, open source (moins courant sur mutualisés PHP basiques) | Embarqué (fichier local uniquement) | Licence SSPL restrictive sur hébergements gérés | Coûts de licence élevés, hors périmètre LAMP pédagogique |

*Tableau 7 — Benchmark multicritères des moteurs de bases de données pour un projet e-commerce.*

Enseignements clés de ce benchmark SGBD :
1. Rejet du NoSQL (MongoDB) : dans un contexte e-commerce à forte intégrité comptable (`RB-01` à `RB-21`), l’absence de clés étrangères natives et de normalisation 3FN oblige à réimplémenter manuellement côté PHP les contrôles de cohérence, exactement à l’opposé de la défense en profondeur exigée.
2. Rejet de SQLite en production : bien que rapide en lecture mono-utilisateur, son verrouillage au niveau du fichier entier provoquerait des conflits d’écriture lors de commandes concurrentes, et l’absence de procédures stockées rend impossible le respect de la compétence 9 du sujet.
3. Arbitrage MySQL / MariaDB vs PostgreSQL : PostgreSQL constitue techniquement une alternative remarquable (notamment pour ses DDL transactionnels et ses index partiels). Toutefois, MiniShop retient MySQL 8.0 / MariaDB car le sujet demande une application PHP/MySQL/PDO, ainsi que des procédures et des triggers[^1]. Le choix des versions, l’intégration aux piles LAMP académiques (*LineServ*) et l’appel SQL/PSM via `pdo_mysql` sont des considérations propres au projet.

#### 1.4.4 Pourquoi choisir MariaDB (compatibilité MySQL 8.0) pour MiniShop ?

Bien que le cahier des charges mentionne historiquement « MySQL », l’équipe a conçu et validé MiniShop pour fonctionner de manière identique sur MySQL 8.0.16+ et MariaDB 10.6+ (et déployé concrètement sur MariaDB 11.8.6 dans la VM de recette Debian 13, tout en conservant MySQL 8.0 dans la chaîne d’intégration continue GitHub Actions). Les manuels respectifs documentent les lectures verrouillantes InnoDB et les procédures stockées qui justifient les choix transactionnels présentés ici[^7][^8]. Quatre arguments décisifs expliquent l’utilisation de MariaDB :

| Axe d’analyse | MariaDB (`10.6+` / `11.8.6` en VM Debian 13) | MySQL (`8.0.16+` en CI GitHub Actions) | Impact concret pour MiniShop |
|---|---|---|---|
| 1. Distribution Linux & hébergement | SGBD relationnel par défaut dans les dépôts officiels Debian 12/13, Ubuntu et sur les hébergements pédagogiques LAMP (`apt install mariadb-server`). | Nécessite souvent l’ajout des dépôts tiers Oracle APT sur Debian récente. | Déploiement reproductible en une commande sur les VM de l’IUT et serveurs académiques. |
| 2. Gouvernance Open Source | Licence GPLv2 intégralement communautaire (MariaDB Foundation) sans fonctionnalités critiques réservées à une édition payante. | Édité par Oracle ; certaines fonctions avancées (Audit, Thread Pool natif) sont réservées à l’édition *Enterprise* payante. | Pérennité académique et industrielle sans verrouillage éditeur (*vendor lock-in*). |
| 3. Contraintes `CHECK` & moteur InnoDB | `CHECK` appliqués nativement dès la version 10.2.1 ; moteur Aria/InnoDB optimisé pour les verrous de ligne `FOR UPDATE`. | `CHECK` ignorés avant 8.0.15, appliqués à partir de 8.0.16. | Les règles `ck_produit_prix`, `ck_produit_stock` et `ck_ligne_quantite` sont réellement bloquantes sur les deux moteurs. |
| 4. Vigilances résolues par MiniShop | Mémorisation stricte de la collation de connexion dans les routines ; syntaxe `SIGNAL SQLSTATE '45000'` identique. | Même comportement sur la collation par défaut (`utf8mb4_0900_ai_ci` vs `utf8mb4_unicode_ci`). | MiniShop force explicitement `SET NAMES utf8mb4 COLLATE utf8mb4_unicode_ci` en tête de `sql/01..04` pour éliminer l’erreur `1267 Illegal mix of collations`. |

*Tableau 8 — Comparatif technique ciblé expliquant le choix de MariaDB et sa double compatibilité MySQL 8.0.*

En résumé, MariaDB apporte la compatibilité protocolaire et SQL avec MySQL (même pilote `pdo_mysql`, même syntaxe de procédures et de déclencheurs, validation continue sur les deux moteurs) ainsi qu’une intégration native, libre et performante sous Debian 13 ; les `60/60` étapes de recette, `29/29` scénarios SQL et `8/8` tests de concurrence sans survente en constituent les preuves consignées.

#### 1.4.5 Benchmark des 7 familles de bases de données appliqué à MiniShop (*Polyglot Persistence*)

Une architecture professionnelle ne choisit pas « une base unique pour tout faire », mais confronte les sept grandes familles de bases de données afin d’affecter à chaque besoin de MiniShop (cœur transactionnel, cache/files d’attente, analytique, télémétrie, recommandation et recherche sémantique) le moteur adapté sous le capot (`Tableau 9` et `Tableau 10`) :

1. Relationnelle / SQL (MariaDB, MySQL, PostgreSQL, Oracle, SQL Server) : stocke des données tabulaires ligne par ligne (client, nom, e-mail, adresse regroupés) avec relations normalisées par clés étrangères sans duplication, index B-Tree (accès direct aux commandes d’un client) et transactions ACID (`ROLLBACK` complet en cas d’erreur). Incontournable pour les flux financiers (`RB-01` à `RB-21`), au prix d’un *sharding* horizontal difficile.
2. Colonnes / Columnar (Cassandra, HBase, ClickHouse, BigQuery, Redshift) : pivote le stockage à `90°` colonne par colonne. Pour agréger (`AVG`, `SUM`) sur `1 To`, le moteur ne lit que la colonne demandée, applique une compression par répétition (*RLE*, ex. `pays = 'FR'`) et distribue le calcul sur `N` serveurs — mais reste inadaptée aux transactions unitaires ligne par ligne.
3. Document (MongoDB, CouchDB, DocumentDB et le pilote local JsonStore) : stocke des objets JSON/BSON imbriqués (`client` + `commandes[]`). Souple en prototypage, lecture en un bloc et *scaling* horizontal simple sans jointures. Risque critique : sans clés étrangères natives, un bug applicatif corrompt silencieusement les liens (ex. deux clients pointant la même commande), d’où l’exclusion de `JsonStore` en production (§ `4.1.2`) et de MongoDB pour les commandes/stocks.
4. Clé-Valeur en RAM (Redis, Memcached) : associe clé et valeur directement en mémoire vive (latence sub-milliseconde, capacité coûteuse et limitée). Sert de cache devant MariaDB, de store de sessions (MINISHOPSESS) et de file d’attente asynchrone (Queue) (PDF, SMTP, webhooks) plutôt que de source de vérité durable.
5. Séries temporelles / TSDB (Prometheus, InfluxDB, Graphite) : séries horodatées *append-only* jamais modifiées, stockées par métrique avec compression par delta (`+0,05` ou `1 bit` si stable → gain `×4` à `×16`), *sharding* naturel et *downsampling* (`15 min` sur `24 h`, `1 h` au-delà). Inadaptée au relationnel ACID.
6. Graphe (Neo4j, Amazon Neptune, ArangoDB) : nœuds et relations par pointeurs directs, évitant les boucles SQL récursives multi-degrés (« amis d’amis d’amis » ou paniers co-achetés) au profit d’une traversée quasi linéaire (recommandation collaborative et détection de fraude).
7. Vectorielle (Pinecone, Qdrant, Milvus ou pgvector) : stocke des vecteurs (*embeddings* à centaines/milliers de dimensions) et calcule la distance géométrique entre concepts (`table` proche de `bureau`, éloigné de `soleil`), fondant la recherche sémantique et l’IA (`RAG`) là où un `LIKE` ou `FULLTEXT` SQL échoue sur les synonymes.

| Famille de SGBD | Stockage sous le capot & Exemples | Point fort décisif | Limite majeure / Risque |
|---|---|---|---|
| 1. Relationnelle (SQL) | Lignes + B-Tree + FK (`MariaDB`, `PostgreSQL`, `MySQL`, `Oracle`) | ACID strict, 3FN, intégrité financière | Scaling horizontal (*sharding*) complexe |
| 2. Colonnes (Columnar) | Valeurs groupées par colonne (`ClickHouse`, `BigQuery`, `Redshift`, `Cassandra`) | Agrégations BI massives (`SUM`/`AVG`) + RLE | Lente sur transactions unitaires ligne par ligne |
| 3. Document (JSON) | Objets JSON imbriqués (`MongoDB`, `CouchDB`, `DocumentDB`, `JsonStore`) | Schéma flexible, scaling horizontal facile | Pas de FK natives : risque de corruption silencieuse |
| 4. Clé-Valeur (RAM) | Table clé → valeur en RAM (`Redis`, `Memcached`) | Vitesse extrême, cache + files *Queue* | RAM coûteuse/volatile : pas source de vérité |
| 5. Séries temporelles | `serie + timestamp + delta` (`Prometheus`, `InfluxDB`, `Graphite`) | Compression delta (`×4`–`×16`), graphes temps réel | Aucune relation ni transaction ACID |
| 6. Graphe | Nœuds + pointeurs d’arêtes directs (`Neo4j`, `Neptune`, `ArangoDB`) | Traversée multi-sauts (2–4 degrés) sans jointures | Modèle de niche hors relations complexes |
| 7. Vectorielle | Vecteurs N dimensions + distance (`Pinecone`, `Qdrant`, `pgvector`) | Recherche sémantique & IA (`table` ↔ `bureau`) | Pas d’ACID transactionnel ni de jointures métier |

*Tableau 9 — Benchmark technique comparatif des 7 familles de bases de données (mécanisme interne, atouts et limites).*

Synthèse appliquée à MiniShop (Tableau 10) : en V1 (`ENF-03`), MariaDB suffit seul pour l’intégralité des flux transactionnels (`sql/01..04`) et `JsonStore` reste un mode de démonstration hors ligne (§ `4.1.2`). En production industrielle et dans la trajectoire *Marketplace* (Chapitres `4.4`, `5.1` et `6`), MiniShop adopte une persistance polyglotte maîtrisée où MariaDB demeure l’unique source de vérité financière, complétée uniquement là où une autre famille apporte un gain décisif :

| Besoin réel dans MiniShop | Famille retenue (et outil) | Pourquoi ce choix sur le code de MiniShop (`V1` → `V2`/`V3`) |
|---|---|---|
| Commandes, stocks, clients, 3FN | Relationnelle (MariaDB 11.8 InnoDB) | Garantit `RB-01`–`RB-21`, `FOR UPDATE` (`0` survente) et triggers `sql/03` |
| Sessions, cache catalogue & files async | Clé-Valeur (Redis V2, § 4.1.4–4.1.5) | Supprime `flock()` sur disque, cache `v_catalogue`, file PDF/SMTP |
| Métriques `p95`, CPU, workers FPM, InnoDB | TSDB (Prometheus + Grafana V2, § 6.1) | Suit l’SLO `ENF-01` et la saturation de charge avec rétention compacte |
| Recherche sémantique (`GET /recherche`) | Vectorielle (Qdrant / pgvector V3, § 6.4) | Complète `FULLTEXT ft_produit_recherche` pour synonymes/intentions |
| Recommandations & anti-fraude vendeurs | Graphe (Neo4j V3, § 6.4–6.5) | Détecte paniers co-achetés multi-degrés et réseaux de fraude *Marketplace* |
| Statistiques BI multi-millions d’événements | Colonnes (ClickHouse / réplica BI V3) | Déporte `sp_revenue_report` et clics sans ralentir MariaDB Primary |
| Attributs produits hétérogènes / démo locale | Document (JsonStore V1 démo / JSON V3) | `JsonStore` exclu en prod (§ `4.1.2`) ; JSON toléré uniquement pour specs variables (V3) |

*Tableau 10 — Affectation raisonnée des 7 familles de bases de données aux besoins réels de MiniShop (V1 à V3).*

#### 1.4.6 Benchmark complet du stockage pour les besoins de MiniShop : Bloc, Fichier ou Objet

Au-delà du moteur SGBD, toute architecture de production doit choisir la famille de stockage adaptée à chaque type de donnée. Trois grandes familles existent — bloc, fichier et objet — qui ne se distinguent ni par le prix du gigaoctet ni par la marque, mais par qui y accède et par quelle interface (`Tableau 11`) :

1. Stockage Bloc (volume virtuel KVM, NVMe local, iSCSI, PersistentVolume Kubernetes) : présente à une seule machine un disque brut découpé en blocs de taille fixe, sur lequel l’OS installe son système de fichiers (`ext4`, `xfs`). Il offre la latence la plus faible et permet des modifications fines bloc par bloc — ce qui en fait le support obligatoire de MariaDB (/var/lib/mysql) et des disques système. Contrainte absolue : un volume bloc ne se monte en écriture que sur une machine à la fois ; monter le même disque bloc sur deux serveurs en écriture sans système de fichiers distribué dédié corrompt les données, et sa sauvegarde par instantané (*snapshot*) doit être cohérente avec la base (d’où l’usage de `mysqldump --single-transaction` et des journaux binaires).
2. Stockage Fichier (disque local ext4 ou partage réseau NFS / SMB) : partage une arborescence classique de répertoires et fichiers entre plusieurs machines avec droits POSIX et verrous. Utile pour les applications anciennes supposant un dossier partagé, mais un serveur NFS unique devient un SPOF et la contention de verrous (`flock()`) dégrade les performances quand plusieurs frontaux écrivent au même endroit (`data/minishop/*.json`, sessions `files`, `var/log/`).
3. Stockage Objet (API HTTP compatible S3 : MinIO, Garage, Ceph, Amazon S3) : range des objets entiers (données + métadonnées) dans des compartiments (*buckets*) accessibles par `PUT`/`GET` HTTP. Pas d’arborescence réelle ni de mise à jour partielle : on dépose ou remplace l’objet en entier. Il offre une capacité quasi illimitée et une forte durabilité par réplication interne, ainsi que deux protections natives contre l’erreur humaine et les rançongiciels : le versionnement et le verrouillage d’objet (Object Lock / WORM) interdisant toute suppression pendant une durée fixée. Inadapté aux bases de données, il est idéal pour les images, factures PDF et sauvegardes, rendant les frontaux PHP totalement sans état et permettant au CDN (§ `5.1.3`) de cacher ces médias. Vigilance critique : la réplication interne protège du matériel, jamais d’une suppression logique (sans verrouillage), et un bucket laissé public par erreur constitue l’une des fuites de données les plus fréquentes.

| Critère d’évaluation | Stockage Bloc (`NVMe` / `virtio` / `iSCSI`) | Stockage Fichier (`ext4` / `NFS` / `SMB`) | Stockage Objet (`S3` / `MinIO` / `Garage` / `Ceph`) |
|---|---|---|---|
| Interface & Qui accède ? | Disque brut monté par 1 machine en écriture | Arborescence montée par 1 ou N machines | API HTTP (S3) appelée par toute appli autorisée |
| Granularité de modification | Par bloc très fine (lecture/écriture aléatoire) | Par fichier (modification partielle possible) | Objet entier uniquement (`PUT` / `GET` complet) |
| Latence & Passage à l’échelle | La plus faible (optimale pour SGBD ACID) | Moyenne (dégradation sous écritures parallèles) | Plus élevée (appel HTTP), capacité quasi illimitée |
| Sauvegarde & Protection | Snapshots cohérents + `mysqldump`/binlogs | Copies régulières d’arborescence (`rsync`) | Versionnement + Verrouillage WORM anti-ransomware |
| Risque majeur / SPOF | Corruption si monté sur 2 hôtes en écriture | Serveur NFS unique = SPOF + goulot `flock()` | Bucket rendu public par erreur (fuite de données) |

*Tableau 11 — Benchmark comparatif des trois familles de stockage (Bloc, Fichier et Objet).*

Application directe aux données réelles de MiniShop (Tableau 12) : en V1 (`ENF-03`), toutes les données vivent sur le disque local de l’hébergement. Dès le passage en production multi-frontaux (`Échelles 2 à 5`, § `6.7`), chaque famille de données rejoint le stockage pour lequel elle est conçue :

| Donnée réelle dans MiniShop | V1 (mono-serveur) | Cible Production (V2 / V3) | Justification du choix et stratégie de sauvegarde |
|---|---|---|---|
| Base MariaDB (`sql/01..03`, `SqlStore`) | Disque local | Stockage Bloc dédié (`NVMe` / `virtio`) | Latence minimale pour `FOR UPDATE` et InnoDB ; sauvegarde `mysqldump` + binlogs (jamais de BDD sur Objet ni sur `overlayfs`) |
| Images produits (`public/img/produits/*.jpg`) & médias | Dépôt Git local | Stockage Objet (S3/MinIO) + CDN | Libère les frontaux `front-web` de tout fichier local (*stateless*), servis via cache CDN (§ `5.1.3`) ; bucket lecture seule publique |
| Archives RGPD `libsodium` (§ `5.2.3`), `mysqldump`, PDF | Disque CLI `0700` | Stockage Objet privé (`Object Lock`) | Bucket strictement privé (mTLS/IAM `cli-maintenance` seul) + versionnement + verrouillage WORM anti-rançongiciel |
| Sessions `MINISHOPSESS` (`Auth`, `PanierSession`) | Fichiers (`flock()`) | RAM clé-valeur (Redis) (§ `4.1.4`) | Évite un partage NFS lent et SPOF ; tolère le volatile ou réplication Sentinel |
| Journaux (`var/log/`, `contact.jsonl`) & `JsonStore` | Fichiers locaux | Collecteur central (`JsonStore` exclu prod) | Évite `flock()` NFS en écriture concurrente ; export vers pipeline de logs + rotation (`ENF-19`) |

*Tableau 12 — Affectation complète des données de MiniShop entre Bloc, Fichier, Objet et RAM.*

---

### 1.5 Besoins non fonctionnels et contraintes ergonomiques, juridiques et de conformité

Au-delà des services à rendre, l’analyse retient des qualités de service qui conditionnent l’acceptabilité de la solution. Elles sont formulées ici comme des objectifs de conception mesurables ; leur mise en œuvre et leurs résultats de validation sont développés aux §§ `4.2`, `4.3` et `5.2`. Cette séparation évite de confondre le besoin initial avec la preuve apportée après réalisation.

| Famille d’exigences | Spécification attendue | Critère d’acceptation ou référence |
|---|---|---|
| Fiabilité et intégrité | Refuser toute quantité ou tout prix invalide, préserver le prix appliqué et empêcher une survente, y compris sous accès concurrents. | Règles `RB-02` à `RB-06`, `RB-18` ; transactions, contraintes et scénarios de concurrence. |
| Performance et volumétrie | Maintenir une navigation réactive avec le volume de référence du sujet. | `ENF-01` : `p95 < 500 ms` ; `ENF-02` : au moins `200` produits et `1 000` commandes/an. |
| Ergonomie et accessibilité | Rendre les actions et leur résultat compréhensibles sur ordinateur et mobile, au clavier, avec contrastes suffisants et sans dépendre de JavaScript. | `ENF-04` à `ENF-08` ; WCAG 2.1 AA, parcours sans JS, cibles tactiles et conservation des saisies. |
| Sécurité et confidentialité | Protéger les comptes, les sessions et les données personnelles, et limiter chaque utilisateur à ses seules ressources. | Authentification, PDO préparé, CSRF, prévention XSS/IDOR, CSP et journalisation contrôlée (§ `2.5`). |
| Conformité juridique | Informer clairement sur les prix, conditions et données personnelles ; ne pas mettre en production les fonctions simulées. | Pages légales, politique de conservation et audit RGPD/e-commerce au § `5.2`. |
| Licence et portabilité | Éviter les dépendances opaques et toute ressource d’exécution externe ; identifier les composants réutilisés. | PHP/HTML/CSS/JS natifs, aucune dépendance CDN ; police sous SIL OFL 1.1 et icônes sous ISC documentées au § `4.2`. |

Les exigences techniques explicites du sujet — application PHP/MySQL/PDO, MVC, sécurité, procédures, déclencheurs, GitLab, tests et script SQL — sont distinguées des choix MiniShop au § `1.4` et dans `docs/30-matrice-tracabilite-sujet-officiel.md`. PHP `8.2+` sans framework, les versions de SGBD, HTML/CSS/JavaScript natifs et la séparation détaillée front-office/back-office sont des décisions de conception documentées. Les exigences fonctionnelles, non fonctionnelles et réglementaires restent ainsi reliées à des identifiants vérifiables, plutôt que présentées comme des intentions générales.

### 1.6 Organisation du travail, découpage WBS et gouvernance qualité

La planification a été structurée par une *Work Breakdown Structure* (`docs/05-wbs-projet.md` et `docs/06-todolist.md`) en cinq lots complémentaires. Les deux auteurs sont identifiés dans la fiche académique, tandis que les rôles de planification `A` / `B` / `C` restent volontairement non nominatifs : ils ne constituent pas une répartition individuelle réalisée. La charte `docs/20-charte-gitlab-revues-croisees.md` a prévu une revue croisée et les procédures de validation ont prévu des contrôles automatisés (syntaxe PHP `8.2` et `8.5`, SQL MySQL 8 / MariaDB 11.8, contrôles de sécurité et audit documentaire) ; les exécutions effectivement attestées sont distinguées au Chapitre 8.

| Lot WBS | Périmètre technique principal | Livrables de sortie vérifiés |
|---|---|---|
| Lot 1 — Cadrage & Modélisation | Analyse CDC, règles `RB-01..21`, `CT-01..12`, UML 2.5, Merise | `docs/01`, `14` diagrammes `docs/diagrams/*.png` |
| Lot 2 — Base de données SQL | DDL 3FN, `18` procédures, `1` fonction, `16` triggers, jeu de démo | `sql/01..04`, `docs/04`, `29/29` tests SQL |
| Lot 3 — Cœur MVC & Double persistance | Routeur blanc, `15` contrôleurs, `StoreInterface`, sécurité OWASP | `app/`, `public/`, `11/11` `controles.sh` |
| Lot 4 — Front/Back-office & Ergonomie | Direction artistique `DA.md`, WCAG 2.1 AA, sans JS (`ENF-07`), i18n/UTC | `app/View/`, `public/css/`, `public/js/` |
| Lot 5 — Validation & Exploitation | Campagne VM Debian 13, concurrence, `ENF-01`, RGPD, soutenance | `docs/pv-recette.md`, `docs/18`, `docs/26`, `docs/27` |

---

## 2. Modélisation UML, sécurité et conception

### 2.0 Périmètre du rapport technique et articulation des documents

Les chapitres 2 à 6 constituent le rapport technique : ils décrivent la conception, le fonctionnement du programme, les résultats vérifiables et les évolutions envisageables. Leur rédaction adopte un registre impersonnel au présent : elle explique les responsabilités des composants et l’état observable du système, sans raconter les étapes de développement.

| Partie | Rôle dans le dossier | Nature de l’information présentée |
|---|---|---|
| Chapitres 2 et 3 — Conception | Définir les comportements attendus, les modèles UML/Merise, les règles de sécurité et les mécanismes transactionnels. | Choix et propriétés structurelles justifiés par les exigences. |
| Chapitre 4 — Programme | Décrire les technologies, l’architecture MVC, l’arborescence, les responsabilités des modules, les algorithmes critiques et la stratégie de test. | Fonctionnement effectif du code et extraits courts analysés. |
| Chapitre 5 — Résultats techniques | Situer les mesures, les limites du prototype, les prérequis d’exploitation et les écarts documentés. | Résultats reproductibles, points non développés et risques résiduels. |
| Chapitre 6 — Perspectives | Projeter les évolutions hors du périmètre livré. | Pistes conditionnelles ; elles ne constituent pas un résultat de la version V1. |
| Chapitre 7 — Manuel d’utilisation | Guider une installation et les parcours utilisateur. | Procédures destinées à l’utilisateur, distinctes de la conception. |
| Chapitre 8 — Rapport d’activité | Examiner l’organisation, la planification et le recul du binôme. | Bilan réflexif explicitement séparé du bilan technique. |

Chaque figure, diagramme et extrait renvoie à un artefact versionné. Les diagrammes décrivent une décision de conception ; les extraits de code restent courts et sont suivis d’une lecture technique. Les listings complets sont regroupés dans les annexes et dans le dépôt afin de préserver la lisibilité du corps du rapport.

### 2.1 Diagramme de cas d’utilisation et les 14 cas d’utilisation minimum

Conformément à la liste minimale des 14 cas d’utilisation exigés en page 3 du sujet officiel, la couverture fonctionnelle de MiniShop est répertoriée dans le Tableau 13, complétée par les diagrammes UML Figure 1 et Figure 2. La représentation retient les acteurs, cas d’utilisation et associations prévus par la spécification UML 2.5.1[^4].

| N° sujet | Cas d’utilisation minimum exigé | ID interne | Acteur principal | Point d’entrée / Preuve |
|---:|---|---|---|---|
| 1 | Consulter le catalogue | `UC-01` | Visiteur | `CatalogueController::catalogue` (`/catalogue`, `/categories`) |
| 2 | Rechercher un produit | `UC-02` | Visiteur | `CatalogueController::recherche` (`/recherche`, `sp_search_products`) |
| 3 | Consulter un produit | `UC-03` | Visiteur | `CatalogueController::produit` (`/produit/{slug}`) |
| 4 | Créer un compte | `UC-04` | Visiteur | `AuthController::inscription` (`/inscription`, `sp_create_account`) |
| 5 | Se connecter | `UC-05` | Client / Admin | `AuthController::connexion` & `DashboardController::connexion` |
| 6 | Gérer le panier | `UC-06` | Visiteur / Client | `PanierController` + `ApiController` (`/panier`, `/api/panier/*`) |
| 7 | Passer une commande | `UC-07` | Client | `CommandeController::valider` (`sp_create_order_from_basket`) |
| 8 | Consulter l’historique des commandes | `UC-08` | Client | `CommandeController::historique` (`/mes-commandes`) |
| 9 | Annuler une commande | `UC-09` | Client / Admin | `CommandeController::annuler` (`sp_cancel_order`) & `sp_cancel_order_admin` |
| 10 | Gérer les produits | `UC-10` | Administrateur | `ProduitAdminController` (`/admin/produits/*`, `sp_save_product`) |
| 11 | Gérer les catégories | `UC-11` | Administrateur | `CategorieAdminController` (`/admin/categories/*`, `sp_save_category`) |
| 12 | Gérer les stocks | `UC-12` | Administrateur | `StockAdminController` (`/admin/stocks/*`, `sp_adjust_stock`) |
| 13 | Gérer les commandes | `UC-13` | Administrateur | `CommandeAdminController` (`/admin/commandes/*`) |
| 14 | Modifier le statut d’une commande | `UC-14` | Administrateur | `CommandeAdminController::statut` (`sp_update_order_status`) |

*Tableau 13 — Couverture exhaustive des 14 cas d’utilisation minimum imposés par le sujet (complétés par le tableau de bord, la gestion d’équipe `SUPER` et les paramètres).*

![Diagramme de cas d’utilisation du processus de commande](diagrams/cas_utilisation_commandes.png)

*Figure 1 — Diagramme de cas d’utilisation ciblé sur le cycle de vie des commandes et les acteurs habilités.*

---

![Diagramme d’activité du parcours de validation de commande](diagrams/activite_passer_commande.png)

*Figure 2 — Diagramme d’activité : validation du panier, contrôle des stocks et gestion des échecs.*

---

### 2.2 Descriptions textuelles détaillées de 3 cas d’utilisation (hors « Passer une commande »)

Le cahier des charges officiel (p. 3) demande explicitement : *« Choisir 3 cas d’utilisation (non pour cas d’utilisation ci-dessous [Passer une commande]) et détailler par description textuelle »* en présentant l’acteur principal, les préconditions, le scénario nominal et les scénarios alternatifs. Les 14 fiches synthétiques complètes figurent en outre en Annexe A.

#### Cas d’utilisation détaillé n°1 — Rechercher et filtrer un produit (`UC-02`)
- Acteur principal : Visiteur (ou Client authentifié).
- Acteur secondaire : SGBD MySQL / MariaDB (`sp_search_products`).
- Préconditions : le catalogue contient des produits et des catégories ; seuls les articles visibles (`visible = 1`) doivent apparaître dans les résultats publics (`RB-19`).
- Scénario nominal :
  1. Le visiteur saisit un mot-clé dans la barre de recherche (`/recherche?q=...`) et/ou sélectionne des filtres cumulables sur `/catalogue` (catégorie `cat`, prix TTC maximal `prix_max`, disponibilité en stock `stock=1`, critère de tri `tri`).
  2. Le contrôleur `CatalogueController` valide et assainit les paramètres reçus (transtypage entier/flottant, troncature à 120 caractères, vérification de `tri` sur une liste blanche stricte, plafond de pagination serveur entre `1` et `60`).
  3. Le dépôt `ProduitRepository` exécute `CALL sp_search_products(mot_cle, id_categorie, prix_min, prix_max, en_stock, tri, page, par_page, p_admin=0)` au moyen de paramètres liés PDO.
  4. Le SGBD retourne deux jeux de résultats : la page de produits correspondante (exploitant l’index `idx_produit_visible` et l’index `FULLTEXT`) et le compteur total permettant de calculer la pagination.
  5. La vue affiche la grille de produits échappée via `e()`, avec prix TTC, état du stock (`DISPONIBLE` / `TRES_BAS` / `RUPTURE`) et des liens de pagination conservant tous les filtres dans l’URL (`ENF-05`).
- Scénarios alternatifs :
  - *A1 (aucun résultat correspondant) :* le système affiche un message neutre et propose des liens vers les catégories actives sans jamais lever d’erreur technique.
  - *A2 (critère de tri inconnu ou altéré, ex. `?tri=prix;DROP TABLE`) :* le serveur rejette la valeur hors liste blanche, bascule sur le tri par défaut `nom` et enregistre l’événement sans interrompre la navigation (`S-01`).
  - *A3 (page hors bornes, ex. `page=999`) :* la page retournée est vide et propose un lien direct de retour à la page 1 (`F-04`).
  - *A4 (fourchette de prix incohérente `prix_min > prix_max`) :* le système avertit l’utilisateur et réinitialise ou ajuste les bornes sans erreur SQL.

#### Cas d’utilisation détaillé n°2 — Annuler une commande côté client (`UC-09`)
- Acteur principal : Client authentifié.
- Acteur secondaire : SGBD MySQL / MariaDB (`sp_cancel_order`, `trg_ligne_restore_stock`, `trg_history_statut`).
- Préconditions : le client dispose d’une session valide (`$_SESSION['client_id']`) ; la commande ciblée lui appartient (`RB-10`) et son statut est annulable par le client (`BROUILLON` ou `EN_PREPARATION`, avant toute expédition).
- Scénario nominal :
  1. Depuis la page `/mes-commandes/{id}`, le client active le bouton « Annuler cette commande ».
  2. Le système affiche une page dédiée de confirmation en deux étapes (fonctionnant même sans JavaScript, conformément à `ENF-07`), récapitulant le numéro de commande (`CMDAAAA-NNNNNN`) et embarquant un jeton CSRF unique (`Csrf::champ()`).
  3. Le client soumet le formulaire de confirmation (`POST /mes-commandes/{id}/annuler`).
  4. `CommandeController::annuler` vérifie le jeton CSRF en temps constant (`hash_equals`) et délègue à `CommandeRepository::cancelOrder()`.
  5. La procédure stockée `sp_cancel_order(id_commande, id_client)` ouvre une transaction, verrouille la commande, vérifie l’appartenance client et le statut, passe le statut à `ANNULEE`, remet `frais_port = 0.00` et `montant_total = 0.00` tout en conservant les lignes dans `ligne_commande` pour l’historique, et restitue les quantités au stock produit.
  6. Le déclencheur `trg_history_statut` écrit automatiquement la transition `EN_PREPARATION -> ANNULEE` dans `order_status_history`. Le client est redirigé vers son historique avec un message humain de confirmation.
- Scénarios alternatifs :
  - *A1 (IDOR — identifiant d’une commande appartenant à un autre client) :* le contrôleur et `sp_cancel_order` rejettent la requête et retournent une page `404` neutre sans confirmer l’existence de la commande (`SEC-08`, `ENF-12`).
  - *A2 (commande déjà `EXPEDIEE` ou `LIVREE`) :* la matrice de transition `RB-11` (`trg_commande_transition_statut`) refuse l’annulation et affiche un message métier explicite sans altérer le stock.
  - *A3 (annulation concurrente simultanée client + administrateur) :* le verrouillage transactionnel sérialise les deux requêtes ; la seconde constate le statut déjà `ANNULEE` (`STATUT_DEJA_A_JOUR`) et ne restitue pas le stock une seconde fois.

#### Cas d’utilisation détaillé n°3 — Ajuster manuellement le stock d’un produit (`UC-12`)
- Acteur principal : Administrateur (`GESTIONNAIRE` ou `SUPER`).
- Acteur secondaire : SGBD MySQL / MariaDB (`sp_adjust_stock`, `trg_produit_regles`, `v_etat_stock`).
- Préconditions : session administrateur active (`Auth::exigeAdmin()`) ; le produit cible existe en base.
- Scénario nominal :
  1. L’administrateur accède à `/admin/stocks`, alimenté par la vue `v_etat_stock` qui calcule automatiquement les alertes (`RUPTURE`, `TRES_BAS`, `DISPONIBLE`).
  2. Il choisit un article et sélectionne le mode d’ajustement par défaut non destructif `DELTA` (« Ajouter / retirer ») — ou `SET` (fixation d’inventaire) —, saisit la quantité entière et sélectionne un motif obligatoire (`REASSORT`, `INVENTAIRE`, `CASSE`, `RETOUR`, etc.).
  3. Il valide le formulaire muni du jeton CSRF.
  4. `StockAdminController` vérifie le CSRF et appelle `sp_adjust_stock(id_produit, mode, quantite, motif, auteur, role)`.
  5. La procédure pose un verrou `SELECT stock INTO v_avant FROM produit WHERE id_produit = ? FOR UPDATE`, calcule `v_apres`, refuse tout passage sous `0` (`RB-03`), met à jour `produit.stock` et insère dans la même transaction une ligne d’audit inaltérable dans `stock_movement_history` (référence, nom, `stock_avant`, `stock_apres`, motif, auteur, rôle, horodatage UTC).
  6. La page `/admin/stocks` se rafraîchit avec le nouveau stock et un message flash de confirmation.
- Scénarios alternatifs :
  - *A1 (mouvement menant à un stock négatif, ex. retrait de `10` unités sur un stock de `3`) :* `sp_adjust_stock` renvoie le code métier `RB03_STOCK_NEUTRE_NEGATIF` ; le stock reste inchangé (`3`) et aucun mouvement erroné n’est enregistré (`T-19`).
  - *A2 (motif vide ou tentative d’accès par un client standard) :* le routeur bloque tout non-administrateur (`403`) ; le contrôleur rejette toute requête sans motif valide.

*(Note : le cas d’utilisation « Passer une commande » `UC-07` respecte intégralement les 11 étapes nominales du cahier des charges, illustrées par la Figure 2 et la Figure 7.)*

---

### 2.3 Diagramme de classes et justification des choix de conception objet

Le cahier des charges (p. 4) demande de présenter les classes, attributs, méthodes, associations, cardinalités et de justifier les choix de conception.

![Diagramme de classes de l’application PHP MiniShop](diagrams/diagramme_classes.png)

*Figure 3 — Diagramme de classes simplifié : contrôleurs, dépôts métier, sécurité et abstraction de persistance.*

Justification approfondie des choix de conception orientée objet :
1. Architecture en couches strictes (`Controller` → `Repository` → `StoreInterface`) : les contrôleurs (`15` classes) sont volontairement légers : ils ne contiennent aucune requête SQL et délèguent toute règle métier aux dépôts (`ProduitRepository`, `CommandeRepository`, `ClientRepository`, `CategorieRepository`, `AdminRepository`, `ParametreRepository`).
2. Dépôts métier et `BusinessError` plutôt qu’un ORM générique : un ORM classique (Active Record / Data Mapper) maintient un graphe d’objets en mémoire qui entre fréquemment en conflit avec les colonnes recalculées côté SGBD par des triggers (`prix_ttc`, `total_ligne`, `montant_total`, `stock`). En travaillant par tableaux associatifs typés et exceptions métier `BusinessError` traduites en messages humains, l’application reste en parfaite synchronie avec l’état transactionnel de MariaDB.
3. Isolation du panier en session (`PanierSession`) : ne persiste côté session que le couple `{id_produit -> quantite}`. Lors de chaque affichage ou validation, le serveur relit en base la visibilité (`RB-19`), le prix TTC et le stock disponible : le navigateur n’est jamais source de vérité tarifaire.

---

### 2.4 Les 4 diagrammes de séquences (authentification, recherche, panier, commande)

Le cahier des charges (p. 4) exige au moins 4 diagrammes de séquences intégrant procédure stockée et déclencheur lorsque pertinent :

![Diagramme de séquence — Authentification](diagrams/seq_authentification.png)

*Figure 4 — Séquence 1 (Authentification) : appel à `sp_get_credentials`, vérification bcrypt temps constant `password_verify()` en PHP et régénération d’identifiant de session `session_regenerate_id(true)`.*

---

![Diagramme de séquence — Rechercher un produit](diagrams/seq_recherche_produit.png)

*Figure 5 — Séquence 2 (Rechercher un produit) : validation de la liste blanche de tri, appel paramétré `sp_search_products` et rendu HTML échappé par `e()`.*

![Diagramme de séquence — Ajout au panier](diagrams/seq_ajout_panier.png)

*Figure 6 — Séquence 3 (Ajout au panier) : vérification CSRF, contrôle serveur de visibilité (`RB-19`) et plafonnement au stock disponible (`RB-18`).*

---

![Diagramme de séquence — Passer une commande](diagrams/seq_passer_commande.png)

*Figure 7 — Séquence 4 (Passer une commande) : appel transactionnel `sp_create_order_from_basket`, verrouillage `SELECT ... FOR UPDATE`, calcul des frais de port (`sp_compute_shipping`) et exécution en cascade des triggers de snapshot (`trg_ligne_prix_snapshot`), décrémentation (`trg_ligne_decrement_stock`) et audit (`trg_history_statut`).*

---

### 2.5 Réponses détaillées aux 5 spécifications de sécurité du cahier des charges

Le sujet officiel (p. 4–5) insiste sur cinq vulnérabilités critiques à maîtriser avec PHP/PDO/MySQL. Les contrôles présentés ci-dessous sont rapprochés des exigences de vérification OWASP et des recommandations ANSSI pour les applications Web[^2][^3]. Le Tableau 14 et les extraits de code vérifiés ci-dessous apportent la preuve technique pour chacune d’elles :

| Exigence du sujet (p. 4–5) | Règle imposée par le professeur | Implémentation exacte dans MiniShop & preuve |
|---|---|---|
| 1. SQL Injection | Utiliser `PDO::prepare()` et `PDO::execute()`, interdire toute concaténation de paramètres. | `SqlStore` prépare 100 % des requêtes et appels `CALL sp_*` avec `PDO::ATTR_EMULATE_PREPARES => false` ; les noms de tables/colonnes sont validés par liste blanche sur `Schema`. Vérifié par `controles.sh [01/11]`. |
| 2. Mots de passe | Interdire les mots de passe en clair (type `password = "123456"`), exiger `password_hash()` et `password_verify()`. | Création et modification via `password_hash(..., PASSWORD_BCRYPT)` (longueur minimale `8` caractères) ; comparaison en temps constant via `password_verify()` sur le hash lu par `sp_get_credentials`. Vérifié par `[04/11]`. |
| 3. XSS | Échapper toutes les données affichées avec `htmlspecialchars()`. | Helper global `e()` (`htmlspecialchars(..., ENT_QUOTES \| ENT_SUBSTITUTE, 'UTF-8')`) appliqué sur toutes les sorties de `app/View/`, doublé d’une `Content-Security-Policy` stricte sans script externe. Vérifié par `[02/11]`. |
| 4. Sessions | Les pages privées doivent vérifier la session utilisateur (`$_SESSION['user_id']`). | `Auth::exigeClient()` vérifie `$_SESSION['client_id']` et `Auth::exigeAdmin()` vérifie `$_SESSION['admin_id']` (deux espaces cloisonnés) ; cookie `HttpOnly`, `SameSite=Lax`, `use_strict_mode=1`, `session_regenerate_id(true)`. Vérifié par `[06/11]`. |
| 5. Autorisation (IDOR) | Un client ne doit pas accéder à une commande tierce en modifiant l’ID dans l’URL (`commande.php?id=25`). | `CommandeController` exige `id_client = Auth::clientId()` pour `/mes-commandes/{id}` ; `sp_confirm_order` et `sp_cancel_order` re-vérifient `id_client` côté SQL. Toute tentative tierce renvoie une `404` neutre (`ENF-12`). Vérifié par `[05/11]` & `T-18`. |
| Complément CSRF & En-têtes | Protection des écritures POST et anti-clickjacking. | Jeton CSPRNG (`random_bytes(32)`) vérifié par `hash_equals()` dans `Csrf::verifier()` sur les `12` contrôleurs POST mutatifs (`[07/11]`) ; `X-Frame-Options: DENY` ; zéro inscription admin publique (`[08/11]`). |

*Tableau 14 — Réponses vérifiées aux 5 spécifications de sécurité du sujet officiel.*

La documentation de PHP précise le rôle de PDO dans la préparation et l’exécution des requêtes paramétrées, mécanisme mobilisé par `SqlStore` pour les accès aux données[^6].

---

Extrait vérifié du durcissement HTTP et des jetons CSRF dans `public/index.php` et `app/Security/Csrf.php` :

```php
// public/index.php — en-têtes défensifs injectés avant tout routage
header('X-Content-Type-Options: nosniff');
header('X-Frame-Options: DENY');
header('Referrer-Policy: same-origin');
header("Content-Security-Policy: default-src 'none'; img-src 'self' data:; font-src 'self'; "
     . "style-src 'self'; script-src 'self'; connect-src 'self'; form-action 'self'; "
     . "base-uri 'none'; frame-ancestors 'none'");

// app/Security/Csrf.php — comparaison en temps constant (anti-timing attack)
public static function verifier(): void
{
    Auth::demarrer();
    $recu = (string) ($_POST['_csrf'] ?? '');
    if ($recu === '' || !hash_equals(self::jeton(), $recu)) {
        http_response_code(403);
        $_SESSION['flash_erreur'] = 'Jeton de sécurité invalide ou expiré (CSRF).';
    }
}
```

*Extrait de code 1 — Rejet d’une requête mutative dont le jeton CSRF est absent ou différent du jeton de session, dans `app/Security/Csrf.php`.*

Cet extrait intervient avant toute écriture protégée. Il se lit selon quatre repères :

1. En-têtes de bordure : `nosniff`, `DENY` et `same-origin` réduisent respectivement les interprétations MIME, l’encadrement par un site tiers et la fuite de référent ; ils sont envoyés avant tout rendu HTML.
2. Politique CSP : la directive `default-src 'none'` interdit toute origine par défaut ; les seules exceptions sont explicitement listées. Une donnée injectée ne peut donc pas charger librement un script externe ni être affichée dans une frame.
3. Jeton lié à la session : `Auth::demarrer()` garantit que le jeton attendu appartient à la session active avant la lecture de `_csrf` dans la requête `POST`.
4. Comparaison et rejet : `hash_equals()` évite qu’une comparaison de chaînes ne divulgue un indice de temps ; le statut `403` et le message flash ramènent le contrôle vers l’interface sans exposer d’information interne.

La protection reste complémentaire à l’autorisation : un jeton valide ne confère aucun droit et les gardes de route ainsi que les contrôles d’appartenance restent nécessaires.

### 2.6 Architecture 3 couches MVC adaptée au système

MiniShop implémente une architecture 3 couches logiques MVC articulée autour d’un point d’entrée unique (`public/index.php`) et d’un routeur à liste blanche (`app/Router.php`). Aucune inclusion dynamique de fichier n’est pilotée par l’URL (immunité LFI/RFI), et chaque route déclare explicitement son contrôleur, sa méthode et sa garde (`public`, `client`, `admin` ou `super`).

![Architecture 3 couches MVC et double persistance de MiniShop](diagrams/architecture_mvc.png)

*Figure 8 — Architecture 3 couches MVC : présentation (`public/`, `app/View/`), contrôle et logique métier (`Controller`, `Repository`, `Security`) et persistance duale (`SqlStore` / `JsonStore`).*

---

## 3. Lecture de l’architecture de remise

La Figure 8 doit être lue de gauche à droite : la présentation reçoit la requête HTTP, le routeur choisit explicitement l’action autorisée, le contrôleur coordonne la règle métier et le repository accède au stockage via une interface. Cette séparation évite qu’une vue construise une requête SQL ou qu’une URL choisisse dynamiquement un fichier PHP. Elle permet aussi de contrôler séparément les sessions, les droits et l’intégrité transactionnelle avant toute écriture persistante.

## 4. Limites de portée

Les versions précises de PHP et de MariaDB, l’absence de framework, la CI GitHub, les compléments CSP/CSRF et les mécanismes de qualité détaillés sont des choix MiniShop. Ils renforcent le projet, mais ne sont pas artificiellement attribués au sujet officiel. Les preuves d’exécution datées restent décrites dans le document de tests et de validation ; la validation pédagogique relève de l’enseignant.

## Références appelées

[^1]: NGUYEN, Thanh-Phuong. *Sujet officiel SAÉ 302 — MiniShop : cahier des charges, spécifications du système, conception BD/SQL, application PHP/PDO et barème*. Nice : IUT Nice Côte d’Azur, Université Côte d’Azur, 2026, p. 1–9. Exemplaire versionné : [`sujetSAE.pdf`](sujetSAE.pdf), SHA-256 `73fa78d71640227956d9215c947feab41b62879f47881152abb219773fa6bc2a`. Matrice de correspondance : [`30-matrice-tracabilite-sujet-officiel.md`](30-matrice-tracabilite-sujet-officiel.md).
[^2]: OWASP Foundation, « OWASP Application Security Verification Standard », https://owasp.org/www-project-application-security-verification-standard/, consulté le 27 décembre 2026.
[^3]: Agence nationale de la sécurité des systèmes d’information, « Recommandations pour la sécurisation des sites Web », https://cyber.gouv.fr/publications/recommandations-pour-la-securisation-des-sites-web, consulté le 27 décembre 2026.
[^4]: Object Management Group, « OMG Unified Modeling Language, version 2.5.1 », https://www.omg.org/spec/UML/2.5.1/, consulté le 27 décembre 2026.
[^6]: The PHP Group, « PHP Manual — PDO », https://www.php.net/manual/fr/book.pdo.php, consulté le 27 décembre 2026.
[^7]: MariaDB Foundation, « InnoDB Lock Modes », https://mariadb.com/kb/en/innodb-lock-modes/, consulté le 27 décembre 2026.
[^8]: Oracle, « InnoDB Locking Reads », *MySQL 8.0 Reference Manual*, https://dev.mysql.com/doc/refman/8.0/en/innodb-locking-reads.html, consulté le 27 décembre 2026.
