import { test, expect } from '@playwright/test';
import {
  PRODUCT_NAME,
  addCurrentProductToBasket,
  createClient,
  createPaidOrder,
  loginAdmin,
  log,
  unique,
} from './support.mjs';

test.describe('Administrateur — piloter le catalogue, le stock, les commandes et l’équipe', () => {
  test('gère les ressources du back-office avec des données synthétiques isolées', async ({ page }) => {
    test.setTimeout(90_000);

    // Une commande de test dédiée permet de vérifier les filtres et une
    // transition d'état autorisée sans toucher aux commandes du seed.
    const client = await createClient(page);
    const orderPath = await createPaidOrder(page, client);
    await loginAdmin(page);
    await expect(page.getByRole('heading', { name: 'Alertes de stock' })).toBeVisible();
    await expect(page.getByText('CA du jour')).toBeVisible();

    const suffix = unique('pw-admin');
    const categoryName = `Catégorie ${suffix}`;
    const categorySlug = `categorie-${suffix}`;
    const updatedCategoryName = `${categoryName} modifiée`;

    // Catégories : création, modification et suppression d'une catégorie vide.
    await page.goto('/admin/categories');
    const categoryCreateForm = page.locator('form[action="/admin/categories"]');
    await categoryCreateForm.locator('#nom').fill(categoryName);
    await categoryCreateForm.locator('#slug').fill(categorySlug);
    await categoryCreateForm.locator('#description').fill('Catégorie créée exclusivement par Playwright.');
    await categoryCreateForm.getByRole('button', { name: 'Créer' }).click();
    await expect(page.getByText('Catégorie enregistrée.')).toBeVisible();

    // Le nom éditable est la valeur d'un input, donc il n'appartient pas au
    // textContent de la ligne. Le slug ASCII reste stable après renommage.
    const categoryRow = page.locator(`input[name="slug"][value="${categorySlug}"]`).locator('xpath=ancestor::tr');
    await expect(categoryRow).toBeVisible();
    await categoryRow.locator('input[name="nom"]').fill(updatedCategoryName);
    await categoryRow.getByRole('button', { name: 'Enregistrer' }).click();
    await expect(page.getByText('Catégorie mise à jour.')).toBeVisible();

    await categoryRow.getByRole('button', { name: 'Supprimer' }).click();
    await expect(page.getByRole('heading', { name: 'Supprimer cette catégorie ?' })).toBeVisible();
    await page.getByRole('button', { name: 'Oui, supprimer définitivement' }).click();
    await expect(page.getByText('Catégorie supprimée.')).toBeVisible();

    // Produits : création, modification, puis masquage automatique après commande.
    const reference = `PW-${suffix.slice(-8).toUpperCase()}`;
    const productName = `Produit Playwright ${suffix}`;
    const updatedProductName = `${productName} modifié`;
    await page.goto('/admin/produit/nouveau');
    const productForm = page.locator('form.formulaire-produit');
    await productForm.locator('#reference').fill(reference);
    await productForm.locator('#nom').fill(productName);
    await productForm.locator('#slug').fill(`produit-${suffix}`);
    await productForm.locator('#description').fill('Produit de recette créé puis supprimé automatiquement.');
    await productForm.locator('#prix_ht').fill('19.90');
    await productForm.locator('#tva').fill('20');
    await productForm.locator('#stock').fill('4');
    await productForm.locator('#seuil_alerte').fill('1');
    await productForm.locator('#id_categorie').selectOption({ index: 0 });
    await productForm.locator('input[name="visible"]').check();
    await productForm.getByRole('button', { name: 'Créer le produit' }).click();
    await expect(page.getByText('Produit créé.')).toBeVisible();

    await page.goto(`/admin/produits?q=${encodeURIComponent(reference)}`);
    let productRow = page.locator('tr', { hasText: reference });
    await expect(productRow).toContainText(productName);
    await productRow.getByRole('link', { name: productName }).click();
    const editProductForm = page.locator('form.formulaire-produit');
    await editProductForm.locator('#nom').fill(updatedProductName);
    await editProductForm.getByRole('button', { name: 'Enregistrer' }).click();
    await expect(page.getByText('Produit mis à jour.')).toBeVisible();

    // Une fois commandé, le même produit ne doit plus être supprimé physiquement :
    // le back-office doit le masquer afin de conserver les lignes historiques.
    await page.goto(`/produit/produit-${suffix}`);
    await addCurrentProductToBasket(page, 1);
    await Promise.all([
      page.waitForURL(/\/commande\/valider(?:\?.*)?$/),
      page.getByRole('button', { name: /Valider ma commande/ }).click(),
    ]);
    const productCheckout = page.locator('form[action="/commande/valider"]');
    await productCheckout.locator('#adresse').fill('12 rue Playwright, 06000 Nice');
    await Promise.all([
      page.waitForURL(/\/mes-commandes\/\d+$/),
      productCheckout.getByRole('button', { name: /Confirmer et payer/ }).click(),
    ]);

    await page.goto(`/admin/produits?q=${encodeURIComponent(reference)}`);
    productRow = page.locator('tr', { hasText: reference });
    await productRow.getByRole('button', { name: 'Supprimer' }).click();
    await expect(page.getByRole('heading', { name: 'Supprimer ce produit ?' })).toBeVisible();
    await page.getByRole('button', { name: 'Oui, supprimer définitivement' }).click();
    await expect(page.getByText('Produit supprimé ou masqué')).toBeVisible();
    // La redirection après suppression revient volontairement à la liste sans
    // filtre ; la recherche explicite évite de dépendre de la pagination.
    await page.goto(`/admin/produits?q=${encodeURIComponent(reference)}`);
    productRow = page.locator('tr', { hasText: reference });
    await expect(productRow).toContainText('masqué');
    const hiddenProduct = await page.goto(`/produit/produit-${suffix}`);
    expect(hiddenProduct?.status()).toBe(404);

    // Stocks : filtre d'alerte puis mouvement DELTA explicite et motivé.
    await page.goto('/admin/stocks?etat=RUPTURE');
    await expect(page.getByRole('heading', { name: 'Gestion des stocks' })).toBeVisible();
    await expect(page).toHaveURL(/etat=RUPTURE/);
    await expect(page.getByRole('link', { name: /Disponibles/ })).toBeVisible();

    await page.goto('/admin/stocks');
    const stockRow = page.locator('tr', { hasText: PRODUCT_NAME });
    const stockForm = stockRow.locator('form[action="/admin/stocks"]');
    await stockForm.locator('select[name="mode"]').selectOption('DELTA');
    await stockForm.locator('input[name="quantite"]').fill('1');
    await stockForm.locator('input[name="motif"]').fill('Réception de test Playwright');
    await stockForm.getByRole('button', { name: 'Appliquer' }).click();
    await expect(page.getByText(/Stock mis à jour/)).toBeVisible();

    // Commandes : filtre par client, ouverture de l'audit et transition PAYEE → EXPEDIEE.
    await page.goto('/admin/commandes');
    const orderFilters = page.locator('form[action="/admin/commandes"]');
    await orderFilters.locator('#client').fill(client.email);
    await orderFilters.getByRole('button', { name: 'Filtrer' }).click();
    // La liste affiche prénom + nom (et non l'e-mail), mais le filtre par
    // e-mail doit mener à la commande synthétique exacte créée plus haut.
    const adminOrderLink = page.locator(`a[href="/admin/commandes/${orderPath.split('/').at(-1)}"]`);
    await expect(adminOrderLink).toBeVisible();
    await adminOrderLink.click();
    await expect(page.getByRole('heading', { name: /Commande / })).toBeVisible();
    await expect(page.getByRole('heading', { name: 'Historique des statuts' })).toBeVisible();

    const statusForm = page.locator('form[action$="/statut"]');
    await statusForm.locator('#statut').selectOption('EXPEDIEE');
    await statusForm.locator('#commentaire').fill('Expédition de recette Playwright');
    await statusForm.getByRole('button', { name: 'Appliquer' }).click();
    await expect(page.getByText('Statut mis à jour : EXPEDIEE.')).toBeVisible();
    await expect(page.locator('main')).toContainText('Statut actuel : Expédiée');

    // Équipe : le SUPER crée puis bloque un gestionnaire synthétique.
    const managerEmail = `${unique('gestionnaire')}@example.test`;
    await page.goto('/admin/equipe');
    const teamForm = page.locator('form[action="/admin/equipe"]');
    await teamForm.locator('#nom').fill('Gestionnaire');
    await teamForm.locator('#prenom').fill('Playwright');
    await teamForm.locator('#email').fill(managerEmail);
    await teamForm.locator('#mot_de_passe').fill('Gestionnaire2026!');
    await teamForm.locator('#role').selectOption('GESTIONNAIRE');
    await teamForm.getByRole('button', { name: 'Créer' }).click();
    await expect(page.getByText('Compte administrateur créé.')).toBeVisible();

    const managerRow = page.locator('tr', { hasText: managerEmail });
    await expect(managerRow).toContainText('GESTIONNAIRE');
    await managerRow.getByRole('button', { name: 'Bloquer' }).click();
    await expect(page.getByText('Compte bloqué.')).toBeVisible();

    log.info({ client: client.email, orderPath, reference, managerEmail }, 'Parcours complet back-office validé');
  });
});
