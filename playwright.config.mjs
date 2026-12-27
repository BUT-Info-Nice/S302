import { defineConfig, devices } from '@playwright/test';

/**
 * Tests navigateur réels des parcours UC-01 à UC-14.
 *
 * La cible est injectée afin que la même suite fonctionne :
 * - localement : PLAYWRIGHT_BASE_URL=http://127.0.0.1:8080 ;
 * - dans Compose : PLAYWRIGHT_BASE_URL=http://app.minishop.test.
 *
 * Les scénarios modifient une base de démonstration partagée mais créent leurs
 * propres données suffixées de manière aléatoire. Un seul worker est choisi
 * par défaut pour conserver un journal de recette lisible et éviter de rendre
 * les assertions d'état de commande concurrentes.
 */
export default defineConfig({
  testDir: './tests/playwright',
  testMatch: '**/*.spec.mjs',
  timeout: 90_000,
  expect: { timeout: 8_000 },
  forbidOnly: Boolean(process.env.CI),
  fullyParallel: false,
  workers: Number(process.env.PLAYWRIGHT_WORKERS ?? 1),
  reporter: process.env.CI
    ? [['list'], ['html', { open: 'never', outputFolder: process.env.PLAYWRIGHT_HTML_REPORT_DIR ?? 'playwright-report' }]]
    : 'list',
  outputDir: process.env.PLAYWRIGHT_OUTPUT_DIR ?? '/tmp/minishop-playwright-results',
  use: {
    baseURL: process.env.PLAYWRIGHT_BASE_URL ?? process.env.APP_URL ?? 'http://127.0.0.1:8080',
    headless: true,
    locale: 'fr-FR',
    timezoneId: 'Europe/Paris',
    trace: 'retain-on-failure',
    screenshot: 'only-on-failure',
    video: 'retain-on-failure',
    // Les parcours Compose ciblent l'alias DNS interne qualifié
    // « app.minishop.test » ; Chromium ne doit jamais le passer par un proxy.
    launchOptions: {
      args: ['--no-proxy-server'],
    },
  },
  projects: [
    {
      name: 'chromium',
      use: { ...devices['Desktop Chrome'] },
    },
  ],
});
