# Audit du document de spécification du système — barème i (20 points)

**Date de l’audit :** 27 décembre 2026
**Périmètre examiné :** `docs/01-cahier-des-charges-MiniShop.md`, diagrammes versionnés, arborescence applicative et rubriques associées.
**Référentiel contrôlé :** [`docs/sujetSAE.pdf`](sujetSAE.pdf), 9 pages, SHA-256 `73fa78d71640227956d9215c947feab41b62879f47881152abb219773fa6bc2a`. La matrice détaillée des exigences figure dans [`docs/30-matrice-tracabilite-sujet-officiel.md`](30-matrice-tracabilite-sujet-officiel.md).

> **Conclusion prudente :** au regard des cinq pénalités du bloc i) des p. 8–9 du sujet officiel, aucune absence documentaire n’est constatée : UML, sécurité, règles métier, contraintes techniques et analyse d’architecture sont tous présents. Ce constat de présence ne constitue ni une note de 20/20 ni une validation pédagogique ; l’enseignant apprécie la justesse, la qualité et le fonctionnement effectif.

## 1. Méthode et contrôles réalisés

| Contrôle | Résultat | Limite |
|---|---|---|
| Plan officiel en neuf parties (p. 1) | `docs/01` comporte §1 à §9 : présentation, objectifs, acteurs, fonctionnalités, UML, règles, contraintes, sécurité et architecture. | Les chapitres §10–§17 sont des compléments MiniShop, non des parties imposées supplémentaires. |
| Acteurs, fonctionnalités et UC minimum (p. 1–3) | Trois acteurs, fonctionnalités par rôle, 14 UC et trois descriptions textuelles hors exemple de commande sont documentés. | La qualité de chaque diagramme et la conformité des parcours au code demandent une revue pédagogique et/ou une recette. |
| Règles métier (p. 2) | `RB-01` à `RB-11` correspondent aux onze lignes du sujet ; `RB-12` à `RB-21` sont explicitement des extensions. | Le sujet ne donne pas la liste des statuts après « états : » ; les six statuts MiniShop sont un arbitrage. |
| Sécurité (p. 4–5) | `SEC-01` à `SEC-14` couvrent PDO préparé, mots de passe, XSS, session et IDOR, avec des compléments MiniShop (CSRF, CSP, etc.). | La présence documentaire et les contrôles statiques ne certifient pas la sécurité d’une production. |
| UML (p. 3–4) | Cas d’utilisation, classes, quatre séquences demandées et une séquence complémentaire sont insérés et expliqués. | MCD/MLD sont des modèles de données complémentaires, non artificiellement comptés comme UML. |
| Architecture (p. 5) | `docs/01` §9 et `architecture_mvc.png` présentent les couches MVC, le cycle de requête et leurs responsabilités. | La lisibilité doit être vérifiée dans le PDF imprimé. |
| Contraintes et livrables (p. 6–9) | Le CDC relie SQL, procédures, triggers, MVC, GitLab, tests, README et soutenance aux sources du dépôt. | Les contributions GitLab, le mail de composition et la soutenance sont des faits externes au checkout. |
| Intégrité des diagrammes | Les 14 PNG publiés ont une signature non nulle et une source PlantUML correspondante. | Java, PlantUML et Graphviz sont absents de cet environnement : aucune régénération n’est revendiquée ici. |

## 2. Pointage des pénalités officielles

| Pénalité du sujet (p. 8–9) | Éléments contrôlés | Verdict documentaire | Réserve | Retrait constatable par cet audit |
|---|---|---|---|---:|
| Manque un diagramme UML (`−1`) | §5 comprend 3 vues de cas d’utilisation, un diagramme de classes, les 4 séquences demandées et une séquence complémentaire, activité, états et architecture. | **Couvert** | Quatre sources C4 sans PNG sont des compléments non appelés, pas des diagrammes requis manquants. | `0` |
| Manque des solutions de sécurité (`−2`) | §8 traite explicitement SQLi, mots de passe, XSS, sessions et IDOR comme demandé ; CSRF, privilèges, en-têtes et journalisation complètent la réponse. | **Couvert** | MFA et limiteur de débit restent hors périmètre ; ils ne doivent pas être présentés comme livrés. | `0` |
| Manque de règle métier (`−2`) | §6.1 reprend les onze contraintes de p. 2 sous `RB-01..11` et sépare dix règles ajoutées `RB-12..21`. | **Couvert** | `RB-11` liste des états choisis par MiniShop car le PDF ne les énumère pas. | `0` |
| Manque de contrainte technique (`−2`) | §7 distingue les obligations vérifiées dans le PDF (PDO, procédures, triggers, MVC, GitLab, tests, script SQL, soutenance) des choix de versions et d’outillage. | **Couvert** | La conformité d’exécution et le dépôt GitLab IUT restent à contrôler dans leur environnement réel. | `0` |
| Manque d’analyse d’architecture (`−2`) | §9 décrit les responsabilités présentation/métier/données/base, le routage, les sessions et l’arborescence, avec diagramme MVC. | **Couvert** | Le diagramme est dense ; contrôle visuel A4 recommandé. | `0` |

## 3. Constats qualitatifs

### 3.1 Traçabilité désormais vérifiable

La réserve ancienne « PDF absent » est levée : le document source est versionné avec son empreinte et chaque famille d’exigences est reliée à une page dans `docs/30`. La p. 8 confirme en particulier la soutenance de **15 minutes**, et les p. 8–9 confirment les pénalités du présent audit.

La terminologie a été corrigée : **SAÉ** signifie « Situation d’Apprentissage et d’Évaluation ». Les exemples de session sont maintenant distingués du code réel : le PDF illustre `$_SESSION['user_id']`, tandis que MiniShop emploie `client_id` et `admin_id` avec `Auth::exigeClient()`, `Auth::exigeAdmin()` et `Auth::exigeSuper()`.

### 3.2 UML : couverture suffisante, lisibilité à contrôler

Les éléments explicitement demandés sont présents : acteurs et UC, classes avec attributs/méthodes/cardinalités justifiées, puis séquences d’authentification, recherche, ajout panier et commande. L’activité, les états, la cinquième séquence et les sources C4 sont des compléments ; ils ne sont pas nécessaires au décompte minimum.

`docs/diagrams/src/` contient 18 sources alors que 14 PNG sont publiés. Les quatre C4 non rendus (`c4_contexte`, `c4_conteneurs`, `c4_composants`, `c4_code`) sont conservés comme sources documentaires complémentaires, mais sont **retirés du périmètre des rendus finaux** : ils ne sont ni appelés par le CDC ni comptés parmi les diagrammes requis. Aucune régénération PlantUML ni publication C4 supplémentaire n’est donc attendue pour cette remise. Le script de rendu n’a pas été rejoué dans cet environnement faute de Java/PlantUML/Graphviz ; ce point n’est plus une action bloquante. L’utilisateur indique en outre avoir vérifié le rendu du rapport, sans correction visuelle supplémentaire demandée.

### 3.3 Règles métier : origine corrigée

La correspondance avait auparavant décalé la neuvième règle. Elle est rectifiée : **`RB-09` est « un client peut passer plusieurs commandes »**, et l’immutabilité des commandes validées devient l’extension **`RB-21`**. Ainsi, `RB-01..RB-11` suit l’ordre exact de la p. 2 ; les règles supplémentaires ne sont plus attribuées à l’enseignant.

### 3.4 Contraintes : pas de sur-attribution

Le sujet demande PHP/MySQL/PDO, MVC, procédures, triggers, GitLab, un document de tests/validation, un script SQL et une soutenance. Il ne fixe pas PHP 8.2, les versions de MariaDB/MySQL, l’absence de framework/ORM, GitHub Actions, les règles de merge ou de branches. Ces éléments restent documentés comme décisions MiniShop, ce qui permet de les défendre sans les présenter comme des obligations de l’énoncé.

## 4. Actions restantes avant remise

| Priorité | Action | Critère de sortie |
|---|---|---|
| **P1** | Vérifier sur le dépôt GitLab IUT l’historique de contribution, l’accès enseignant et le README d’installation. | Les exigences externes des p. 8–9 disposent de preuves adaptées. |
| **P1** | Répéter la soutenance avec le support de 15 minutes. | Durée et démonstration ne sont plus seulement préparées sur le papier. |
| **P2** | Conserver les limites sécurité/production dans la section hors périmètre. | Les extensions et perspectives ne sont jamais confondues avec les protections livrées ou imposées. |

> **Décision de périmètre :** la régénération PlantUML et le rendu des quatre sources C4 sont retirés de cette remise. Les 14 PNG déjà publiés couvrent les diagrammes appelés ; les C4 restent des sources de travail non livrées comme diagrammes finaux.

## 5. Verdict de remise

```text
Pénalités constatées par cet audit documentaire : 0 point
Note attribuable par cet audit : aucune — décision réservée à l’enseignant
Source vérifiée : docs/sujetSAE.pdf, p. 1–9
```

La condition documentaire de traçabilité est satisfaite. Restent des contrôles de rendu, de contribution GitLab et de soutenance qui ne peuvent pas être déduits du seul contenu versionné.
