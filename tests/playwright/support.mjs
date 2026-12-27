import { randomUUID } from 'node:crypto';
import { expect } from '@playwright/test';
import pino from 'pino';

export const log = pino({
  level: process.env.TEST_LOG_LEVEL ?? 'info',
  base: { service: 'minishop-playwright-fixtures' },
  timestamp: pino.stdTimeFunctions.isoTime,
});

/** Produit stable du seed SQL, avec stock initial strictement positif. */
export const PRODUCT_SLUG = 'casque-sans-fil-aura';
export const PRODUCT_NAME = 'Casque sans fil Aura';

/** Compte SUPER du seed de démonstration local, surchargable sans modifier les tests. */
export const ADMIN = {
  email: process.env.MINISHOP_TEST_ADMIN_EMAIL ?? 'admin@minishop.fr',
  password: process.env.MINISHOP_TEST_ADMIN_PASSWORD ?? 'Admin2026!',
};

/** Crée une donnée synthétique, lisible dans les journaux et sans collision entre runs. */
export function unique(label) {
  return `${label}-${randomUUID().replaceAll('-', '').slice(0, 12)}`;
}

/** Inscrit un client neuf et retourne ses identifiants de test. */
export async function createClient(page) {
  const suffix = unique('pw');
  const client = {
    firstName: 'Playwright',
    lastName: 'Recette',
    email: `${suffix}@example.test`,
    password: `Pw!${suffix}2026`,
  };

  await page.goto('/inscription');
  await page.locator('#prenom').fill(client.firstName);
  await page.locator('#nom').fill(client.lastName);
  await page.locator('#email').fill(client.email);
  await page.locator('#mot_de_passe').fill(client.password);
  await page.locator('#confirmation').fill(client.password);
  await page.locator('#cgv').check();
  await Promise.all([
    page.waitForURL(/\/compte$/),
    page.getByRole('button', { name: 'Créer mon compte' }).click(),
  ]);
  await expect(page.getByRole('heading', { name: 'Mon compte' })).toBeVisible();
  log.info({ email: client.email }, 'Client de recette créé');

  return client;
}

/** Ouvre une session client avec les identifiants fournis. */
export async function loginClient(page, client) {
  await page.goto('/connexion');
  await page.locator('form[action="/connexion"] #email').fill(client.email);
  await page.locator('form[action="/connexion"] #mot_de_passe').fill(client.password);
  await Promise.all([
    page.waitForURL(/\/compte$/),
    page.getByRole('button', { name: 'Se connecter' }).click(),
  ]);
  await expect(page.getByRole('heading', { name: 'Mon compte' })).toBeVisible();
}

/**
 * Ajoute le produit affiché au panier via l'amélioration JavaScript, puis ouvre
 * le récapitulatif HTML. Le POST classique vers /panier/ajouter est remplacé,
 * lorsque JavaScript est actif, par le POST JSON /api/panier/ajouter.
 */
export async function addCurrentProductToBasket(page, quantity = 1) {
  const form = page.locator('form[action="/panier/ajouter"]');
  await form.locator('input[name="quantite"]').fill(String(quantity));
  const responsePromise = page.waitForResponse((response) => {
    const request = response.request();
    return request.method() === 'POST'
      && new URL(response.url()).pathname === '/api/panier/ajouter';
  });
  await form.getByRole('button', { name: 'Ajouter au panier' }).click();
  const response = await responsePromise;
  expect(response.status()).toBe(200);
  await expect(page.locator('#zone-annonces')).toContainText('Produit ajouté au panier.');
  await page.goto('/panier');
  await expect(page.getByRole('heading', { name: 'Mon panier' })).toBeVisible();
}

/** Ajoute un produit du seed au panier depuis sa fiche publique. */
export async function addSeedProductToBasket(page, quantity = 1) {
  await page.goto(`/produit/${PRODUCT_SLUG}`);
  await expect(page.getByRole('heading', { name: PRODUCT_NAME })).toBeVisible();
  await addCurrentProductToBasket(page, quantity);
  await expect(page.getByRole('link', { name: PRODUCT_NAME })).toBeVisible();
}

/** Crée une commande payée simulée depuis un panier et renvoie son URL de détail. */
export async function createPaidOrder(page, client) {
  await addSeedProductToBasket(page, 1);
  await Promise.all([
    page.waitForURL(/\/commande\/valider(?:\?.*)?$/),
    page.getByRole('button', { name: /Valider ma commande/ }).click(),
  ]);
  await expect(page.getByRole('heading', { name: 'Valider ma commande' })).toBeVisible();

  const checkout = page.locator('form[action="/commande/valider"]');
  await checkout.locator('#adresse').fill(`12 rue ${client.lastName}, 06000 Nice`);
  await Promise.all([
    page.waitForURL(/\/mes-commandes\/\d+$/),
    checkout.getByRole('button', { name: /Confirmer et payer/ }).click(),
  ]);
  await expect(page.getByText(/Commande .* enregistrée/)).toBeVisible();
  await expect(page.getByRole('heading', { name: /Commande / })).toBeVisible();

  const orderUrl = new URL(page.url()).pathname;
  log.info({ email: client.email, orderUrl }, 'Commande de recette créée');
  return orderUrl;
}

/** Authentifie le SUPER administrateur du seed. */
export async function loginAdmin(page) {
  await page.goto('/admin/connexion');
  await page.locator('form[action="/admin/connexion"] #email').fill(ADMIN.email);
  await page.locator('form[action="/admin/connexion"] #mot_de_passe').fill(ADMIN.password);
  await Promise.all([
    page.waitForURL(/\/admin$/),
    page.getByRole('button', { name: 'Accéder au back-office' }).click(),
  ]);
  await expect(page.getByRole('heading', { name: 'Tableau de bord' })).toBeVisible();
  log.info({ email: ADMIN.email }, 'Administrateur de recette connecté');
}
