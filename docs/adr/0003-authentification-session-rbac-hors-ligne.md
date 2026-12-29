# ADR-0003 : Sessions PHP durcies, routeur RBAC à liste blanche et images Cloudinary à allowlist

## Statut

Accepted — Date: 2026-10-02 · Amendé le 2026-12-27 pour les visuels Cloudinary · Auteurs: Johan Polsinelli, Chahd Gouiaa · Reviewers: Équipe MiniShop

## Contexte et problème

MiniShop expose des parcours authentifiés (espace client, back-office `GESTIONNAIRE` et `SUPER`) manipulés via formulaires web et API interne. L’application doit prévenir les vulnérabilités OWASP courantes (fixation de session, CSRF, XSS, IDOR, élévation de privilèges) tout en restant 100 % fonctionnelle sur réseau isolé ou en soutenance hors ligne (`ENF-20`).

## Decision Drivers

- Garantir la défense en profondeur OWASP Top 10 (CSRF, XSS, IDOR, sessions)
- Conserver un fonctionnement hors ligne pour le code, les données et les exports documentaires ; les visuels distants doivent dégrader le rendu sans modifier les parcours métier
- Limiter la seule origine externe de médias à des URLs Cloudinary versionnées et explicitement autorisées par la CSP
- Conserver un déploiement simple sans serveur tiers de jetons ou d’annuaire en contexte pédagogique

## Options considérées

### Option 1 : Jeton JWT côté navigateur + librairies CSS/JS via CDN

**Avantages** : session stateless côté serveur et mise en forme rapide via Bootstrap/Google Fonts.
**Inconvénients** : révocation immédiate complexe au blocage d’un compte, violation de `ENF-20` (réseau) et surface CSP/XSS élargie.

### Option 2 : Session PHP par défaut avec routage dynamique automatique

**Avantages** : mise en place immédiate sans table de routage explicite.
**Inconvénients** : risque d’exposition accidentelle de méthodes par URL et absence de garde d’accès centralisée par rôle.

### Option 3 : Routeur à liste blanche + sessions PHP durcies + assets de code locaux, images à allowlist

**Avantages** : `app/Router.php` impose une garde explicite (`public`, `client`, `admin`, `super`), cookies `HttpOnly` / `SameSite=Lax` / `use_strict_mode=1`, régénération d’ID (`Auth::regenererId()`), CSRF par `hash_equals()`, polices/CSS/SVG servis depuis `public/` et uniquement douze packshots Cloudinary versionnés admis côté PHP.
**Inconvénients** : les sessions PHP locales limitent la montée en charge horizontale sans magasin partagé ; l’affichage des visuels dépend de Cloudinary, et chaque nouvelle URL exige une déclaration dans `public/index.php`.

## Décision

**Nous choisissons un routeur à liste blanche couplé aux sessions PHP durcies, à des actifs de code locaux et à une allowlist fermée de visuels Cloudinary.** Aucune URL non déclarée n’est exécutable, chaque POST appelle `verifierCsrf()`, et le navigateur ne peut charger à distance que les images HTTPS exactes listées par `visuels_produits_cloudinary_approuves()` et l’illustration/favicone statiques validées par les tests.

## Conséquences

### Positives

- Score `11/11` sur `tests/security/controles.sh`, contrat HTTP 403 vérifié en CI et latence `p95 = 6,0 ms` sur VM Debian 13.

### Négatives

- En architecture multi-nœuds future (`docs/27`), les sessions devront migrer vers Redis avec cookie `__Host-MINISHOPSESS` et SSO OIDC.
- Une indisponibilité de Cloudinary empêche le chargement des visuels distants, sans élargir les droits applicatifs ni les sources de scripts/styles ; les miroirs locaux restent disponibles pour les exports hors réseau.
- Chaque nouvel actif graphique distant exige une URL versionnée ajoutée à l’allowlist et aux tests ; les polices et SVG de code restent maintenus dans `public/` (`minishop-euro.woff2`).

### Neutres

- Les préférences non sensibles de langue et de fuseau restent locales au navigateur (`localStorage` sans secret).

## Liens

- `public/index.php`, `app/Router.php`, `app/Security/Auth.php`, `app/Security/Csrf.php` · `docs/07-note-cybersecurite.md` · `tests/security/controles.sh`
