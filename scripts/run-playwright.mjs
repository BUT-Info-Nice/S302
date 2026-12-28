#!/usr/bin/env node
/**
 * Lanceur Playwright MiniShop.
 *
 * Le parsing des arguments est confié à yargs et la journalisation structurée
 * à pino : pas de parseur ou de logger artisanal à maintenir. Le lanceur peut
 * être utilisé localement ou comme entrypoint du service Compose `playwright`.
 *
 *   npm run test:playwright
 *   node scripts/run-playwright.mjs --all --url http://app.minishop.test
 *   docker compose --profile tests run --rm playwright --all
 */
import { spawnSync } from 'node:child_process';
import process from 'node:process';
import { fileURLToPath } from 'node:url';
import pino from 'pino';
import yargs from 'yargs/yargs';
import { hideBin } from 'yargs/helpers';

const argv = yargs(hideBin(process.argv))
  .scriptName('run-playwright')
  .usage('$0 [options]')
  .option('all', {
    type: 'boolean',
    default: false,
    describe: 'joue tous les parcours Playwright (comportement par défaut)',
  })
  .option('url', {
    type: 'string',
    default: process.env.PLAYWRIGHT_BASE_URL ?? process.env.APP_URL ?? 'http://127.0.0.1:8080',
    describe: 'URL racine de MiniShop à tester',
  })
  .option('project', {
    type: 'array',
    string: true,
    describe: 'projet Playwright à jouer (répétable)',
  })
  .option('workers', {
    type: 'number',
    describe: 'nombre de workers Playwright (1 par défaut pour la base partagée)',
  })
  .option('headed', {
    type: 'boolean',
    default: false,
    describe: 'affiche Chromium au lieu du mode headless',
  })
  .option('debug', {
    type: 'boolean',
    default: false,
    describe: 'démarre Playwright Inspector',
  })
  .strict()
  .check((options) => {
    try {
      const url = new URL(String(options.url));
      if (!['http:', 'https:'].includes(url.protocol)) {
        throw new Error('le protocole doit être http ou https');
      }
    } catch (error) {
      throw new Error(`--url invalide : ${error.message}`);
    }
    if (options.workers !== undefined && (!Number.isInteger(options.workers) || options.workers < 1)) {
      throw new Error('--workers doit être un entier supérieur ou égal à 1');
    }
    return true;
  })
  .example('$0 --all --url http://app.minishop.test', 'lance la campagne complète depuis Compose')
  .example('$0 --headed --project chromium', 'débogue le projet Chromium localement')
  .help()
  .parse();

const logger = pino({
  level: process.env.TEST_LOG_LEVEL ?? 'info',
  base: { service: 'minishop-playwright' },
  timestamp: pino.stdTimeFunctions.isoTime,
});

const playwrightArgs = ['--no-install', 'playwright', 'test', '--config=playwright.config.mjs'];
for (const project of argv.project ?? []) {
  playwrightArgs.push('--project', String(project));
}
if (argv.workers !== undefined) {
  playwrightArgs.push(`--workers=${argv.workers}`);
}
if (argv.headed) {
  playwrightArgs.push('--headed');
}
if (argv.debug) {
  playwrightArgs.push('--debug');
}

const environment = {
  ...process.env,
  PLAYWRIGHT_BASE_URL: String(argv.url).replace(/\/$/, ''),
};

logger.info({
  mode: argv.all ? 'all' : 'default-all',
  baseUrl: environment.PLAYWRIGHT_BASE_URL,
  projects: argv.project ?? ['chromium'],
  workers: argv.workers ?? process.env.PLAYWRIGHT_WORKERS ?? 1,
  headed: argv.headed,
}, 'Démarrage de la campagne Playwright');

const npx = process.platform === 'win32' ? 'npx.cmd' : 'npx';
const racine = fileURLToPath(new URL('..', import.meta.url));
const resultat = spawnSync(npx, playwrightArgs, {
  cwd: racine,
  env: environment,
  stdio: 'inherit',
});

if (resultat.error) {
  logger.error({ err: resultat.error }, 'Impossible de lancer Playwright');
  process.exit(1);
}

const code = resultat.status ?? 1;
if (code === 0) {
  logger.info('Campagne Playwright terminée avec succès');
} else {
  logger.error({ code }, 'Campagne Playwright en échec');
}
process.exit(code);
