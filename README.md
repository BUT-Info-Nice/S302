# MiniShop

[![CI GitHub Actions](https://github.com/jojo8356/SAE-302/actions/workflows/ci.yml/badge.svg)](https://github.com/jojo8356/SAE-302/actions/workflows/ci.yml)

> **MiniShop** est une application Web de boutique en ligne réalisée dans un cadre pédagogique : catalogue, panier, commandes et back-office. Le projet est développé en **PHP** et utilise MySQL/MariaDB via PDO comme pilote de stockage par défaut ; un mode JSON secondaire reste disponible pour les démonstrations et tests isolés.

> **Cadre** — SAE — BUT Informatique (BUT2), Université Côte d'Azur.

> **Périmètre : maquette scolaire.** Les paiements et les livraisons sont simulés. Le formulaire de contact n’envoie pas de courriel. Le projet n’est pas destiné à traiter de vraies ventes ni à être déployé tel quel en production.

## Équipe, responsabilités et accès

Le groupe de réalisation comprend deux étudiants. Les permissions du dépôt GitLab IUT sont présentées séparément des responsabilités de planification.

| Membre | Accès au dépôt GitLab IUT |
|---|---|
| **Johan Polsinelli** | `Owner` |
| **Chahd Gouiaa** | `Developer` |

La WBS et la todolist utilisent des lettres A/B/C pour les responsabilités de projet et le RACI. Aucune correspondance entre ces lettres et les personnes nommées n’est établie dans ce README. Les permissions GitLab (`Owner`, `Developer`) ne sont pas des rôles RACI. La charte [`docs/20-charte-gitlab-revues-croisees.md`](docs/20-charte-gitlab-revues-croisees.md) décrit le processus de revue attendu ; ce README n’atteste pas que des MR ou des revues croisées ont déjà eu lieu.

**Encadrement** — NGUYEN Thanh-Phuong, enseignant référent, est membre direct du projet GitLab IUT avec le rôle `Reporter` ; il ne fait pas partie du groupe étudiant.

## Fonctionnalités

- **Catalogue public** : catégories, recherche, filtres, fiches produit et gestion du panier.
- **Espace client** : inscription, connexion, coordonnées, commandes et annulation selon leur état.
- **Back-office** : gestion des produits, catégories, stocks, commandes et paramètres de la boutique.
- **Préférences personnelles** : interface en français ou en anglais et fuseau horaire choisi manuellement ou estimé localement à la demande.
- **Interface responsive** et pages d’information adaptées au périmètre pédagogique.

Les décisions d’interface s’appuient sur l’étude de design de [`docs/DA.md`](docs/DA.md). Les contrôles d’accès par rôle, protections CSRF, requêtes préparées et politique CSP sont décrits dans le code et les documents de sécurité.

## Technologies et données

| Domaine | Technologies / choix |
|---|---|
| Application | PHP **8.2 ou plus récent**, architecture MVC, HTML, CSS et JavaScript natif |
| Stockage par défaut | MySQL **8.0.16+** ou MariaDB **10.6+**, via PDO (`pdo_mysql`) |
| Stockage secondaire explicite | Fichiers JSON sous `data/minishop/`, sans serveur de base de données |
| Base de données | Schéma relationnel, procédures stockées, déclencheurs et scripts d’initialisation dans `sql/` |
| Tests | Suites PHP et Python ; contrôles complémentaires dans GitHub Actions |

Le mode SQL est celui utilisé par défaut (`STORAGE_DRIVER=sql` dans `.env.example`) : MySQL/MariaDB, PDO et une base initialisée sont donc requis pour démarrer l’application. Pour choisir le mode JSON sans serveur, définir explicitement `STORAGE_DRIVER=json`. Les secrets et réglages propres à une machine doivent rester dans `.env`, qui n’est pas destiné à être versionné ; seul le modèle `.env.example` est suivi par Git. **Node.js et npm ne sont pas nécessaires pour lancer l’application.**

## Lancer l’application en local

### Prérequis

- PHP **8.2+** avec les extensions `json`, `mbstring` et `pdo_mysql` ;
- serveur MySQL **8.0.16+** ou MariaDB **10.6+**, base locale dédiée et accès configuré dans `.env` ;
- Bash pour `run.sh`.

Le SQL est le pilote par défaut. Pour le mode JSON secondaire, définir `STORAGE_DRIVER=json` dans `.env` ; ce mode n’exige ni `pdo_mysql` ni serveur SQL. Python 3 est requis pour lancer l’ensemble des suites PHP avec le runner présenté ci-dessous.

### Démarrage rapide

```bash
git clone https://github.com/jojo8356/SAE-302.git
cd SAE-302
cp .env.example .env
# Renseigner les accès à une base locale dédiée dans .env, puis :
./run.sh --db
./run.sh
```

`run.sh --db` installe le schéma et les données de démonstration dans la base configurée, puis le second lancement démarre le serveur PHP de développement. Si la base existe déjà avec des tables, l’installateur demande confirmation avant de la supprimer : vérifier la cible et les données avant toute validation. Pour une base déjà initialisée, configurer `.env` et lancer directement `./run.sh`. Le serveur de développement n’est pas destiné à être exposé sur Internet. Ouvrir ensuite <http://localhost:8000/>.

Pour choisir un autre port :

```bash
PORT=8080 ./run.sh
```

Pages utiles :

- Boutique : <http://localhost:8000/>
- Catalogue : <http://localhost:8000/catalogue>
- Connexion client : <http://localhost:8000/connexion>
- Connexion administration : <http://localhost:8000/admin/connexion>
- Préférences : <http://localhost:8000/preferences>

Le serveur PHP intégré est réservé au développement local. Ne pas l’exposer directement à Internet.

### Démarrage conteneurisé — Docker ou Podman

Le dépôt fournit une configuration OCI unique, compatible avec **Docker Compose v2** et **Podman Compose** : [`Dockerfile`](Dockerfile) construit Apache/PHP 8.3 et [`compose.yaml`](compose.yaml) démarre l’application et MariaDB 10.11. Aucun fichier séparé par moteur ni machine virtuelle n’est nécessaire.

```bash
# Docker
# docker compose up --build

# Podman (avec un fournisseur Compose installé)
# podman compose up --build
```

Le site est alors disponible uniquement sur [http://localhost:8080/](http://localhost:8080/). Le conteneur MariaDB n’expose aucun port sur l’hôte ; les scripts `sql/01` à `sql/04` sont chargés dans l’ordre lors de la **première** création du volume `db_data`. Les données SQL et les journaux applicatifs restent dans des volumes nommés entre les redémarrages.

La configuration est prévue pour un usage local isolé. Les valeurs par défaut de base sont volontairement des valeurs de démonstration et ne doivent jamais être utilisées dans un environnement partagé ou exposé. Elles peuvent être remplacées avant le lancement :

```bash
MINISHOP_HTTP_PORT=8081 \
MINISHOP_DB_PASSWORD='un-secret-local-different' \
MINISHOP_DB_ROOT_PASSWORD='un-autre-secret-local' \
docker compose up --build
```

Avec Podman, remplacer simplement `docker compose` par `podman compose`. Si les identifiants ou les scripts SQL changent, repartir d’une base locale neuve est nécessaire, car MariaDB n’exécute ses scripts d’initialisation que pour un volume vide :

```bash
# Attention : efface uniquement les volumes locaux MiniShop de Compose.
docker compose down -v
docker compose up --build
```

Pour Podman, utiliser les mêmes sous-commandes (`podman compose down -v`, puis `podman compose up --build`). Consulter les journaux avec `docker compose logs -f app db` ou `podman compose logs -f app db`. Cette configuration est destinée au développement et à la démonstration locale ; elle ne remplace pas la procédure d’hébergement et de recette LineServ.

### Tests navigateur Playwright

Les parcours navigateur couvrent les trois acteurs du CDC : visiteur (catalogue, filtres, recherche, fiche, panier anonyme et accès), client (compte, commande, historique, contrôle d'appartenance et annulation) et administrateur (produits, catégories, stocks, commandes, indicateurs et équipe). Les spécifications sont dans [`tests/playwright/`](tests/playwright/) et utilisent **Playwright**, avec **Pino** pour les journaux structurés et **Yargs** pour les arguments du lanceur : aucune réimplémentation locale de ces deux briques.

En local, après `npm ci` et l'installation du navigateur Chromium (`npx playwright install chromium`), lancer :

```bash
PLAYWRIGHT_BASE_URL=http://127.0.0.1:8080 npm run test:playwright
```

Le profil Compose `tests` utilise une image dédiée qui contient déjà les navigateurs, puis teste l'application depuis le réseau interne, sans exposer MariaDB :

```bash
# Docker : démarre les dépendances puis joue toute la campagne Playwright.
docker compose --profile tests run --rm playwright --all

# Podman : même manifeste Compose et même argument.
podman compose --profile tests run --rm playwright --all
```

`--all` est l'argument explicite de la campagne complète Playwright. Les options `--url`, `--project`, `--workers`, `--headed` et `--debug` sont documentées par `npm run test:playwright -- --help`. Compose force le navigateur à joindre directement l'alias DNS interne qualifié `app.minishop.test`, sans utiliser un éventuel proxy de la machine. Les traces, vidéos, captures et rapport HTML produits en échec sont conservés localement dans `test-results/` et `playwright-report/`, deux répertoires ignorés par Git. Les tests créent uniquement des données synthétiques suffixées et utilisent la base locale de Compose ; ils ne doivent jamais être exécutés sur LineServ ou une base de démonstration partagée. Pour rejouer un environnement local vierge après une campagne, utiliser `docker compose down -v` puis `docker compose up --build`.

### Captures pleine page pour le manuel utilisateur

La campagne [`scripts/screenshots.mjs`](scripts/screenshots.mjs) parcourt automatiquement les écrans visiteur, client connecté et administrateur. Chaque image est prise avec Playwright/Chromium en **pleine page** (`fullPage: true`) ; le script se connecte aux comptes de démonstration, découvre le produit et les commandes de démonstration, puis contrôle le débordement horizontal à chaque largeur. Il génère également une galerie HTML et un rapport Markdown de sélection.

Aucune installation de Node.js, Playwright ou Chromium n'est nécessaire sur le PC : l'image OCI dédiée les contient déjà. Depuis la racine du dépôt, une seule commande prépare l'image si besoin, démarre `db` et `app`, attend l'état sain de l'application, puis exécute la campagne :

```bash
# Docker
docker compose --profile captures run --rm --build captures

# Podman Compose
podman compose --profile captures run --rm --build captures
```

Le bind mount `./captures:/work/captures` conserve immédiatement les livrables sur le PC hôte, même lorsque le conteneur éphémère est supprimé par `--rm` :

```text
captures/
├── accueil/0320.png, ...               PNG pleine page, par écran et largeur
├── compte/1440.png, ...                écrans après connexion client
├── admin-produits/1440.png, ...        écrans du back-office
├── index.html                          galerie navigable de toutes les images
└── rapport.md                          inventaire, verdicts et audit responsive
```

Ouvrir `captures/index.html` directement dans un navigateur pour examiner les vignettes et leur version pleine taille ; `captures/rapport.md` indique les éventuels débordements et les éléments concernés. Les cinq largeurs par défaut sont 320, 390, 768, 1024 et 1440 px. Les PNG à 1440 px sont généralement les plus adaptés au manuel sur ordinateur ; les variantes mobiles servent à illustrer la navigation responsive. Lors d’une relance, un PNG non vide déjà présent est réutilisé : la campagne reprend ainsi à la première capture manquante et évite de naviguer sur les pages déjà complètes. La galerie et le rapport sont toujours régénérés ; ils indiquent les images réutilisées, dont l’audit responsive n’est pas rejoué. Ajouter `--force` pour reprendre toutes les captures à zéro. Le dossier `captures/` est ignoré par Git : il contient des fichiers volumineux mais entièrement régénérables, pas un livrable source à versionner.

Pour une campagne exhaustive sur les huit largeurs, une sélection ciblée, ou les versions PDF des pages imprimables, transmettre les options du script. Les arguments placés après `captures` remplacent la commande Compose par défaut ; conserver donc `--no-strict` pour produire la galerie et le rapport tout en signalant les débordements dans le rapport, sans arrêter la campagne :

```bash
# Les huit largeurs de référence (320 à 1440 px).
docker compose --profile captures run --rm --build captures --no-strict --all-widths

# Sélection courte pour un premier jeu de figures de manuel, en 1440 px.
docker compose --profile captures run --rm --build captures --no-strict \
  --only accueil,catalogue,produit,connexion,compte,mes-commandes,admin-tableau-de-bord,admin-produits \
  --widths 1440

# Ajouter les PDF d'impression des CGV et mentions légales.
podman compose --profile captures run --rm --build captures --no-strict --pdf
```

Toutes les options (`--only`, `--widths`, `--all-widths`, `--pdf`, `--no-js`, `--check`, `--force`, `--timeout`) sont décrites par `node scripts/screenshots.mjs --help`. La campagne est réservée à l'environnement Compose local et à ses données de démonstration ; elle ne doit pas viser LineServ ou une instance partagée.

### Comptes de démonstration

Les comptes du seed sont réservés aux environnements locaux isolés. Les adresses, mots de passe et hashes ne sont pas reproduits dans la documentation ni dans les supports. Pour une recette LineServ, utiliser uniquement un compte de test autorisé, avec les accès transmis séparément par canal privé ; ne pas réutiliser les comptes du seed sur une instance de production ou accessible au public.

## Configuration et pilote SQL par défaut

Pour personnaliser la configuration locale, copier le modèle puis modifier `.env` :

```bash
cp .env.example .env
```

Les paramètres disponibles incluent le pilote (`STORAGE_DRIVER`), le chemin des données JSON et, pour SQL, les coordonnées de connexion (`DB_HOST`, `DB_PORT`, `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_SOCKET`). Garder les mots de passe et autres secrets hors du dépôt.

Le fichier `.env.example` active déjà SQL. Renseigner les paramètres `DB_HOST`, `DB_PORT`, `DB_NAME`, `DB_USER`, `DB_PASSWORD` et éventuellement `DB_SOCKET`, puis initialiser une base locale dédiée :

```bash
./run.sh --db
./run.sh
```

L’installation charge `sql/01` à `sql/04`. `./run.sh --db` peut supprimer une base existante après confirmation ; l’utiliser uniquement sur une cible locale vérifiée et dédiée. Pour activer le mode secondaire sans base, définir `STORAGE_DRIVER=json` dans `.env` ; ce mode utilise les fichiers de `data/minishop/`. Les détails du schéma et les limites des procédures sont dans [`docs/04-conception-bd-et-sql.md`](docs/04-conception-bd-et-sql.md).

## Tests

### Suites locales sans serveur SQL ni dépendances Node

Avec PHP 8.2+ et Python 3 installés, lancer les suites PHP et les contrôles documentaires sans accéder à une base SQL ni démarrer l’E2E :

```bash
php scripts/run-all-tests.php --sans-sql --sans-e2e
```

Le runner détaille les suites exécutées et signale explicitement les parties non jouées. Cette commande ne valide ni l’intégration SQL ni les parcours E2E ; ne pas les considérer comme réussis lorsqu’ils sont ignorés.

### Campagnes intégrées

Le runner complet est :

```bash
php scripts/run-all-tests.php
```

L’intégration SQL nécessite un serveur de test isolé : elle crée puis supprime une base dédiée nommée `minishop_test` par défaut, distincte de `DB_NAME`. Vérifier la configuration avant le lancement ; ne jamais utiliser une base de développement ou de production. L’E2E PHP-WASM et certains tests JavaScript ne sont exécutés que si leurs outils optionnels sont présents. Vérifier le résumé final du runner pour distinguer les tests **joués**, **non joués** et **en échec**.

Le workflow automatisé du dépôt est défini dans [`ci.yml`](.github/workflows/ci.yml). Il couvre notamment la syntaxe PHP, les suites de tests, des contrôles de sécurité, SQL sur bases jetables et des vérifications responsive en navigateur. Cette CI GitHub ne constitue pas une preuve de pipeline GitLab IUT.

Les campagnes automatisées sur VM Debian 13 (PHP 8.4 / MariaDB 11.8.6) et les mesures de performance isolées sont consignées dans [`docs/pv-recette.md`](docs/pv-recette.md) (`scripts/generer_pv.php`, `60/60` étapes) et [`tests/perf/dernieres_mesures.txt`](tests/perf/dernieres_mesures.txt) (`scripts/run_perf_vm.sh`).

### Recette manuelle

- [`docs/13-fiches-recette-uc.md`](docs/13-fiches-recette-uc.md) décrit les scénarios et leur déroulement.
- [`docs/13-suivi-recette-uc.csv`](docs/13-suivi-recette-uc.csv) sert à suivre leur exécution.
- La campagne manuelle LineServ, décrite dans [`docs/14-guide-lineserv.md`](docs/14-guide-lineserv.md), vise la base réelle prévue par le protocole ; elle n’a pas été jouée et aucune restauration n’a été effectuée. Les bases jetables de CI restent distinctes.

Un scénario ne doit être marqué comme joué qu’après son exécution réelle. Les campagnes responsives multi-largeurs sont couvertes par les tests automatisés, pas par la checklist manuelle. Le dépôt ne fournit pas de procédure automatisée de déploiement.

## Documentation du projet

| Document | Contenu |
|---|---|
| [Cahier des charges](docs/01-cahier-des-charges-MiniShop.md) | Besoin, exigences fonctionnelles et règles métier |
| [Tests et validation](docs/02-document-tests-validation.md) | Stratégie, résultats et protocole de recette |
| [Procès-verbal de recette](docs/pv-recette.md) | Campagne automatisée complète (`60/60`), décision et visas nominatifs |
| [Mesures de performances](tests/perf/dernieres_mesures.txt) | Campagne VM `ENF-01` (`run_perf_vm.sh`) : SQL et HTTP sur `minishop_perf` |
| [Architecture logicielle](ARCHITECTURE.md) | Couches, parcours HTTP, règles métier, persistance, sécurité, tests et limites |
| [Stack technique](STACK.md) | Langages, prérequis, bibliothèques et outils par contexte d’utilisation |
| [Conception de la base](docs/04-conception-bd-et-sql.md) | Modèle de données et choix SQL |
| [Audit des schémas UML](docs/23-audit-uml-diagrammes.md) | Fidélité des 14 diagrammes UML face au code |
| [Préparation de la soutenance](docs/24-preparation-soutenance-complete.md) | Plan minuté, démo en direct, justifications et 20 Q/R jury |
| [Stratégie de tests](docs/11-strategie-tests.md) | Périmètre et limites des tests automatisés |
| [Rapport universitaire MiniShop](docs/27-rapport-universitaire-projet-minishop.md) | Mémoire SAÉ 302 ; PDF/HTML A4 typographiés par WeasyPrint |
| [Étude de design](docs/DA.md) | Analyse concurrentielle et direction visuelle |
| [Sécurité](docs/07-note-cybersecurite.md) | Mesures mises en place et limites connues |
| [Informations juridiques](docs/12-information-juridique.md) | Cadre légal de la maquette pédagogique |
| [Conservation des données](docs/18-politique-conservation.md) | Politique proposée et limites des outils de la maquette |
| [Historique des versions](CHANGELOG.md) | Évolutions livrées (format *Keep a Changelog*) |
| [Décisions d’architecture (ADR)](docs/adr/adr-index.md) | Justification durable des choix structurants au format MADR (`0000` à `0005` + `template.md`) |
| [Documents d’exploitation](docs/exploitation/exploitation-index.md) | Index MCO, *runbooks* incidents/sauvegardes, *postmortem blameless* et *Service Overview* |
| [Service Overview (carte d’identité)](docs/exploitation/fiche-service-minishop.md) | Identité, architecture Mermaid, dépendances, données PII/RGPD, opérations, liens et contacts (`catalog-info.yaml`) |
| [Documentation vivante & C4](docs/28-documentation-qui-survit-minishop.md) | Gouvernance Diátaxis, 4 niveaux C4 (`docs/diagrams/src/c4_*.puml`) et génération PDF |
| [Référence API PHP](livrables/reference/php/index.html) | Documentation HTML générée depuis les PHPDoc de `app/` et `public/index.php` |
| [Référence API Python (`pdoc`)](livrables/reference/python/index.html) | Documentation HTML générée depuis les docstrings Google de `scripts/` (`ruff.toml`, `doctest`) |

### Régénérer le rapport universitaire et ses index automatiques

Le rapport SAÉ 302 ne contient aucune liste de navigation tenue à la main. À chaque exécution, le générateur relit les titres, les légendes `Figure N` et les légendes `Tableau N` du Markdown, puis reconstruit le **sommaire**, la **table des figures** et la **table des tableaux** avec leurs pages et liens internes. Ajouter, déplacer ou retirer un titre, une figure ou un tableau ne demande donc aucune retouche manuelle de ces trois index.

Installer une fois les dépendances documentaires, puis utiliser la commande unique suivante :

```bash
python3 -m pip install -r requirements-docs.txt
python3 scripts/generer_rapport.py
```

Le générateur écrit toujours l’aperçu `livrables/html/27-rapport-universitaire-projet-minishop.html`, puis produit `livrables/pdf/27-rapport-universitaire-projet-minishop.pdf`. Il préfère **WeasyPrint** quand Pango/Cairo/GDK-Pixbuf sont disponibles et bascule automatiquement vers **FPDF2** sur un poste qui ne fournit pas ces bibliothèques natives. Les deux moteurs relisent les mêmes marqueurs `sommaire-automatique` et `reperes-automatiques` ; aucune pagination n’est stockée dans le Markdown.

Options utiles :

```bash
# vérifier uniquement l’aperçu et les index HTML
python3 scripts/generer_rapport.py --html-only

# imposer le rendu autonome FPDF2
python3 scripts/generer_rapport.py --engine fpdf

# imposer WeasyPrint (échoue explicitement si les bibliothèques natives manquent)
python3 scripts/generer_rapport.py --engine weasyprint
```

## Organisation du dépôt

```text
app/          contrôleurs, services, dépôts, sécurité et vues
public/       point d’entrée HTTP, feuilles CSS, JavaScript et visuels
data/         données du moteur JSON
docs/         cahier des charges, conception, tests et livrables documentaires
sql/          schéma, procédures, déclencheurs, données de démonstration et scripts d’initialisation
scripts/      lancement, configuration, tests et outils de développement
tests/        tests PHP, Python, JavaScript et scénarios SQL
```

## Licence et réutilisation

MiniShop est un projet pédagogique de SAE en BUT Informatique à l’IUT Nice Côte d’Azur. Le dépôt ne fournit pas de licence libre distincte ; toute réutilisation en dehors du cadre pédagogique doit être autorisée par les ayants droit.
