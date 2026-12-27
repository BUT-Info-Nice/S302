import { test, expect } from '@playwright/test';
import {
  PRODUCT_NAME,
  addSeedProductToBasket,
  createClient,
  loginClient,
  log,
} from './support.mjs';

test.describe('Client — compte, commande, historique et annulation', () => {
  test('gère son compte, commande, protège son historique et annule avant expédition', async ({ page, browser }) => {
    test.setTimeout(90_000);
    const client = await createClient(page);

    const profile = page.locator('form[action="/compte"]');
    await profile.locator('#telephone').fill('0612345678');
    await profile.locator('#adresse').fill('12 rue Playwright');
    await profile.locator('#code_postal').fill('06000');
    await profile.locator('#ville').fill('Nice');
    await Promise.all([
      page.waitForURL(/\/compte$/),
      profile.getByRole('button', { name: 'Enregistrer' }).click(),
    ]);
    await expect(page.getByText('Informations enregistrées.')).toBeVisible();

    const newPassword = `${client.password}Nouveau`;
    const passwordForm = page.locator('form[action="/compte/mot-de-passe"]');
    await passwordForm.locator('#ancien').fill(client.password);
    await passwordForm.locator('#nouveau').fill(newPassword);
    await passwordForm.locator('#confirmation').fill(newPassword);
    await passwordForm.getByRole('button', { name: 'Mettre à jour' }).click();
    await expect(page.getByText('Mot de passe mis à jour.')).toBeVisible();
    client.password = newPassword;

    await Promise.all([
      page.waitForURL(/\/$/),
      page.getByRole('link', { name: 'Déconnexion' }).click(),
    ]);
    await loginClient(page, client);

    await addSeedProductToBasket(page, 1);
    const cartLine = page.locator('tr', { hasText: PRODUCT_NAME });
    await cartLine.locator('input[name="quantite"]').fill('2');
    await cartLine.getByRole('button', { name: 'Mettre à jour' }).click();
    await expect(cartLine.locator('input[name="quantite"]')).toHaveValue('2');
    await expect(cartLine).toContainText('309,60 €');
    await expect(page.locator('main')).toContainText('Total TTC');

    await Promise.all([
      page.waitForURL(/\/commande\/valider(?:\?.*)?$/),
      page.getByRole('button', { name: /Valider ma commande/ }).click(),
    ]);
    await expect(page.getByRole('heading', { name: 'Valider ma commande' })).toBeVisible();
    await expect(page.getByRole('table', { name: 'Récapitulatif de votre panier' }).getByRole('row', { name: /Frais de port/ })).toBeVisible();
    const checkout = page.locator('form[action="/commande/valider"]');
    await checkout.locator('#adresse').fill('12 rue Playwright, 06000 Nice');
    await Promise.all([
      page.waitForURL(/\/mes-commandes\/\d+$/),
      checkout.getByRole('button', { name: /Confirmer et payer/ }).click(),
    ]);
    const orderPath = new URL(page.url()).pathname;
    await expect(page.getByText(/Commande .* enregistrée/)).toBeVisible();
    await expect(page.locator('main')).toContainText('Statut : Payée');
    await expect(page.getByRole('heading', { name: /Commande / })).toBeVisible();

    // Un second client authentifié ne doit pas déduire l'existence de cette commande.
    const otherContext = await browser.newContext();
    const otherPage = await otherContext.newPage();
    try {
      const other = await createClient(otherPage);
      await expect(otherPage.getByRole('heading', { name: 'Mon compte' })).toBeVisible();
      const protectedResponse = await otherPage.goto(orderPath);
      expect(protectedResponse?.status()).toBe(404);
      await expect(otherPage.getByRole('heading', { name: 'Page introuvable' })).toBeVisible();
      log.info({ owner: client.email, visitor: other.email, orderPath }, 'Isolation IDOR contrôlée');
    } finally {
      await otherContext.close();
    }

    await page.goto(orderPath);
    await Promise.all([
      page.waitForURL(/\/annulation\/confirmation(?:\?.*)?$/),
      page.getByRole('button', { name: 'Annuler cette commande' }).click(),
    ]);
    await expect(page.getByRole('heading', { name: 'Annuler cette commande ?' })).toBeVisible();
    await Promise.all([
      page.waitForURL(/\/mes-commandes$/),
      page.getByRole('button', { name: 'Oui, annuler définitivement' }).click(),
    ]);
    await expect(page.getByText(/Commande annulée/)).toBeVisible();
    await expect(page.getByRole('cell', { name: 'Annulée', exact: true })).toBeVisible();
    log.info({ email: client.email, orderPath }, 'Parcours client commande et annulation validé');
  });
});
