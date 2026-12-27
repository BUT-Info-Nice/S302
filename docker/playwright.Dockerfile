# Image dédiée aux tests navigateur : elle réutilise les navigateurs et les
# dépendances système préinstallés par l'image officielle Playwright, ce qui
# évite de les télécharger à chaque campagne Docker/Podman.
FROM mcr.microsoft.com/playwright:v1.66.1-noble

WORKDIR /work

# Le lockfile fige Playwright, Pino (logs structurés) et Yargs (CLI).
COPY package.json package-lock.json ./
RUN npm ci --ignore-scripts

COPY playwright.config.mjs ./
COPY scripts/run-playwright.mjs ./scripts/run-playwright.mjs
# La campagne du manuel est exécutée dans cette même image Playwright. Elle
# découvre les pages connectées et écrit ses PNG/rapports dans /work/captures,
# monté depuis l'hôte par le service Compose `captures`.
COPY scripts/screenshots.mjs ./scripts/screenshots.mjs
# Le script vérifie la présence du jeu de données de démonstration avant de
# naviguer. L'application Compose emploie SQL, mais ce contrôle conserve aussi
# la cohérence avec l'exécution locale en mode JSON.
COPY data/minishop/ ./data/minishop/
COPY tests/playwright/ ./tests/playwright/

ENV CI=1 \
    PLAYWRIGHT_BROWSERS_PATH=/ms-playwright

ENTRYPOINT ["node", "scripts/run-playwright.mjs"]
CMD ["--all"]
