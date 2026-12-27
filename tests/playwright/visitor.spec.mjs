import { test, expect } from '@playwright/test';
import { PRODUCT_NAME, PRODUCT_SLUG, log } from './support.mjs';

test.describe('Visiteur — découvrir puis s’inscrire', () => {
  test('consulte, filtre, recherche, ouvre une fiche et conserve un panier anonyme', async ({ page }) => {
    await page.goto('/catalogue');
    await expect(page.getByRole('heading', { name: 'Catalogue' })).toBeVisible();
    await expect(page.locator('.carte-produit')).toHaveCount(12);
    await Promise.all([
      page.waitForURL(/page=2/),
      page.getByRole('link', { name: 'Suivante →' }).click(),
    ]);
    await expect(page.locator('[aria-current="page"]')).toHaveText('2');

    await page.goto('/categories');
    await expect(page.getByRole('heading', { name: 'Nos catégories' })).toBeVisible();
    await Promise.all([
      page.waitForURL(/cat=/),
      page.getByRole('link', { name: /Informatique/ }).click(),
    ]);
    await expect(page.getByRole('heading', { name: 'Catalogue' })).toBeVisible();

    const filters = page.locator('form[data-filtres]');
    await filters.getByLabel('Recherche').fill('casque');
    await filters.getByLabel('Uniquement en stock').check();
    await filters.getByLabel('Trier par').selectOption('prix_asc');
    await Promise.all([
      page.waitForURL(/q=casque/),
      filters.getByRole('button', { name: 'Appliquer les filtres' }).click(),
    ]);
    await expect(page.getByRole('heading', { name: 'Catalogue' })).toBeVisible();
    await expect(page.getByText(PRODUCT_NAME)).toBeVisible();
    await expect(page).toHaveURL(/stock=1/);
    await expect(page).toHaveURL(/tri=prix_asc/);

    await page.getByRole('link', { name: `Voir la fiche de ${PRODUCT_NAME}` }).click();
    await expect(page).toHaveURL(new RegExp(`/produit/${PRODUCT_SLUG}$`));
    await expect(page.getByRole('heading', { name: PRODUCT_NAME })).toBeVisible();
    await expect(page.getByText('Prix TTC')).toBeVisible();
    await expect(page.getByText('Disponibilité')).toBeVisible();

    const basketForm = page.locator('form[action="/panier/ajouter"]');
    await basketForm.locator('input[name="quantite"]').fill('1');
    await Promise.all([
      page.waitForURL(/\/panier$/),
      basketForm.getByRole('button', { name: 'Ajouter au panier' }).click(),
    ]);
    await expect(page.getByRole('heading', { name: 'Mon panier' })).toBeVisible();
    await expect(page.getByRole('link', { name: PRODUCT_NAME })).toBeVisible();

    await Promise.all([
      page.waitForURL(/\/connexion$/),
      page.getByRole('button', { name: /Valider ma commande/ }).click(),
    ]);
    await expect(page.getByText('Connectez-vous pour accéder à votre espace client.')).toBeVisible();
    log.info({ product: PRODUCT_SLUG }, 'Parcours visiteur catalogue et panier anonyme validé');
  });

  test('refuse les doublons et masque les ressources non publiques', async ({ page }) => {
    await page.goto('/inscription');
    await page.locator('#prenom').fill('Déjà');
    await page.locator('#nom').fill('Inscrit');
    await page.locator('#email').fill('alice@example.com');
    await page.locator('#mot_de_passe').fill('MotDePasse2026!');
    await page.locator('#confirmation').fill('MotDePasse2026!');
    await page.locator('#cgv').check();
    await page.getByRole('button', { name: 'Créer mon compte' }).click();
    await expect(page.getByRole('alert')).toContainText('Cette adresse email est déjà utilisée.');

    const hidden = await page.goto('/produit/bracelet-connecte-band');
    expect(hidden?.status()).toBe(404);
    await expect(page.getByRole('heading', { name: 'Page introuvable' })).toBeVisible();

    const unknown = await page.goto('/aucune-route-playwright');
    expect(unknown?.status()).toBe(404);
    await expect(page.getByRole('heading', { name: 'Page introuvable' })).toBeVisible();
  });
});
