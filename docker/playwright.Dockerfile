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
COPY tests/playwright/ ./tests/playwright/

ENV CI=1 \
    PLAYWRIGHT_BROWSERS_PATH=/ms-playwright

ENTRYPOINT ["node", "scripts/run-playwright.mjs"]
CMD ["--all"]
