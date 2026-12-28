# Matrice de traçabilité — sujet officiel SAÉ 302 / MiniShop

## 1. Source et méthode

La source de référence est le PDF transmis par l’enseignant et versionné dans ce dépôt : [`docs/sujetSAE.pdf`](sujetSAE.pdf), 9 pages, SHA-256 `73fa78d71640227956d9215c947feab41b62879f47881152abb219773fa6bc2a`.

Cette matrice distingue trois niveaux :

- **obligation du sujet** : élément explicitement demandé dans le PDF ;
- **réponse MiniShop** : document, code ou artefact qui y répond ;
- **décision / extension** : choix propre à MiniShop, utile au projet mais non attribué au sujet lorsque le PDF ne le prescrit pas.

Une référence vers un test ou un code atteste d’une trace dans le dépôt ; elle ne remplace ni une évaluation pédagogique ni, à elle seule, une preuve d’exécution datée.

## 2. Exigences explicites et réponse MiniShop

| Exigence officielle, page et citation courte | Réponse MiniShop vérifiable | Statut documentaire |
|---|---|---|
| **Document de spécification en 9 parties** : « Présentation du projet » à « Architecture du système » (p. 1) | [`docs/01-cahier-des-charges-MiniShop.md`](01-cahier-des-charges-MiniShop.md), §1 à §9, dans le même ordre | Couvert |
| **Trois acteurs** : Visiteur, Client, Administrateur (p. 1) | `docs/01`, §3 ; diagrammes de cas d’utilisation et matrice §4.1 | Couvert |
| Fonctionnalités Visiteur, Client et Administrateur (p. 2) | `docs/01`, §4.1 à §4.5, puis UC-01 à UC-14 | Couvert |
| **14 cas d’utilisation minimum**, de « Consulter le catalogue » à « Modifier le statut d’une commande » (p. 3) | `docs/01`, §5.1.4 ; catalogue en [`docs/annexes/annexe-cas-usage.md`](annexes/annexe-cas-usage.md) | Couvert |
| Choisir **3 cas textuels hors de l’exemple** « Passer une commande » (p. 3) | `docs/01`, §5.1.5 : UC-02, UC-09 et UC-12 ; acteur, préconditions, scénario nominal et alternatives | Couvert |
| Exemple détaillé « Passer une commande » : 11 étapes et alternatives (p. 3–4) | UC-07 dans `docs/annexes/annexe-cas-usage.md` ; séquence et activité dans `docs/01`, §5.3 | Couvert comme exemple de référence ; il n’est pas compté parmi les trois cas textuels |
| Diagramme de classes : classes, attributs, méthodes, associations, cardinalités et justification (p. 4) | `docs/01`, §5.2 ; `docs/diagrams/diagramme_classes.png` | Couvert |
| Au moins **4 diagrammes de séquences** : authentification, recherche, ajout panier, commande ; procédures et triggers « si possible » (p. 4) | `docs/01`, §5.3 : quatre séquences demandées, plus une séquence catalogue complémentaire | Couvert ; la 5e séquence est une extension |
| Sécurité : `PDO::prepare()` / `execute()` sans concaténation, `password_hash()` / `password_verify()`, `htmlspecialchars()`, session privée et prévention de l’IDOR (p. 4–5) | `docs/01`, §8 ; [`docs/07-note-cybersecurite.md`](07-note-cybersecurite.md) ; contrôles `tests/security/controles.sh` | Couvert documentairement |
| Architecture **MVC 3 couches** adaptée au système (p. 5) | `docs/01`, §9 ; `docs/diagrams/architecture_mvc.png` ; [`ARCHITECTURE.md`](../ARCHITECTURE.md) | Couvert |
| MCD, MLD, dépendances fonctionnelles, 1FN/2FN/3FN, clés et redondances ; script SQL avec données (p. 6) | [`docs/04-conception-bd-et-sql.md`](04-conception-bd-et-sql.md), parties A.1 à A.4 ; `sql/01_minishop_schema.sql` et `sql/04_minishop_demo.sql` | Couvert |
| Au moins **5 procédures stockées** et discussion centralisation, sécurité, transactions, réutilisabilité, accès (p. 7) | `docs/04`, partie B ; `sql/02_minishop_procedures.sql` | Couvert : 18 procédures documentées |
| Au moins **5 triggers**, dont stock et historique `ORDER_STATUS_HISTORY` (p. 7–8) | `docs/04`, partie C ; `sql/03_minishop_triggers.sql` | Couvert : 16 triggers documentés |
| Application PHP/MySQL/PDO, MVC, procédures/triggers, GitLab, document de tests et validation (p. 8) | `app/`, `public/`, `sql/`, [`docs/02-document-tests-validation.md`](02-document-tests-validation.md), §14 de `docs/01` et [`README.md`](../README.md) | Couvert dans le dépôt ; la contribution GitLab individuelle reste externe au checkout |
| Présentation de **15 minutes** (p. 8) | [`docs/03-support-soutenance.md`](03-support-soutenance.md), [`docs/12-diaporama-soutenance.md`](12-diaporama-soutenance.md) | Support préparé ; la soutenance réelle reste à réaliser |
| Groupe de 3, avec 1 ou 2 groupes de 2 si nécessaire ; mail « Composition SAE », URL et accès GitLab (p. 8) | `docs/01`, §14 ; [`docs/19-audit-cahier-des-charges-todolist.md`](19-audit-cahier-des-charges-todolist.md) | Obligation vérifiée dans la source ; preuves d’envoi et d’accès à conserver hors du dépôt si nécessaire |
| Barème et pénalités i) à v), README d’installation et contribution GitLab régulière (p. 8–9) | `docs/01`, §16 ; [`docs/29-audit-specification-systeme.md`](29-audit-specification-systeme.md) ; `README.md` | Couvert documentairement ; la note relève de l’enseignant |

## 3. Règles métier : correspondance exacte

Les onze lignes numérotées de la p. 2 sont reprises dans `docs/01`, §6.1 sous `RB-01` à `RB-11` :

| Sujet p. 2 | Identifiant MiniShop | Précision |
|---|---|---|
| e-mail client unique | `RB-01` | obligation du sujet |
| prix produit strictement positif | `RB-02` | obligation du sujet |
| stock jamais négatif | `RB-03` | obligation du sujet |
| commande avec au moins une ligne | `RB-04` | obligation du sujet |
| quantité commandée supérieure à zéro | `RB-05` | obligation du sujet |
| prix de ligne au moment de l’achat | `RB-06` | obligation du sujet |
| produit dans une seule catégorie | `RB-07` | obligation du sujet |
| catégorie avec plusieurs produits | `RB-08` | obligation du sujet |
| client avec plusieurs commandes | `RB-09` | obligation du sujet |
| commande appartenant à un seul client | `RB-10` | obligation du sujet |
| commande pouvant avoir des états | `RB-11` | obligation du sujet ; le PDF ne fournit pas la liste après les deux-points |

## 4. Arbitrages et extensions MiniShop à ne pas attribuer au sujet

| Élément MiniShop | Qualification correcte |
|---|---|
| États `BROUILLON`, `EN_PREPARATION`, `PAYEE`, `EXPEDIEE`, `LIVREE`, `ANNULEE` et leurs transitions | Arbitrage MiniShop pour compléter `RB-11` ; la liste n’est pas donnée dans le PDF |
| `RB-12` à `RB-21` : règles de hachage, rôles séparés, intégrité renforcée, port, immutabilité, etc. | Extensions de conception MiniShop ; elles complètent les 11 règles imposées |
| PHP 8.2+, versions MySQL/MariaDB, absence de framework/ORM, CDN, routage, CI GitHub, branches/MR et règles de squash | Choix techniques et de gouvernance MiniShop. Le PDF demande PHP/MySQL/PDO, MVC, GitLab et la sécurité, mais ne prescrit pas ces détails de version ou d’outillage |
| CSRF, CSP, en-têtes HTTP, MFA, limitation de débit, conservation RGPD, paiement réel/simulé | Mesures, limites ou perspectives MiniShop ; non énumérées par le sujet |
| Cinquième diagramme de séquence, diagrammes d’activité, d’états, MCD/MLD rendus et sources C4 | Compléments de qualité ; le minimum explicite est constitué des types et des quatre séquences listés p. 4 |
| Séparation `GESTIONNAIRE` / `SUPER`, ajustement de stock avec motif, frais de port | Extensions fonctionnelles MiniShop |

## 5. Utilisation dans les autres documents

- `docs/01` porte la spécification cible et renvoie ici pour l’origine des obligations ;
- `docs/04` traite le document BD/SQL demandé aux p. 6–8 ;
- `docs/29` applique les pénalités i) des p. 8–9 sans attribuer une note ;
- le rapport `docs/27` cite le PDF par note de bas de page et sépare les exigences du sujet des décisions MiniShop.
