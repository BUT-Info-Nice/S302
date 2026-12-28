"""Tests des index automatiques du rapport universitaire MiniShop."""

from __future__ import annotations

import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPTS = ROOT / "scripts"
sys.path.insert(0, str(SCRIPTS))

from generer_rapport_weasyprint import insert_footnotes, render_html  # noqa: E402
from md_to_pdf import (  # noqa: E402
    construire_ancres,
    entrees_annexes_automatiques,
    entrees_reperes_automatiques,
    entrees_sommaire_automatique,
    extraire_notes_de_bas_de_page,
    navigation_automatique_active,
)

SOURCE = ROOT / "docs" / "27-rapport-universitaire-projet-minishop.md"


class FauxPdf:
    """Remplace FPDF pour tester la préparation des ancres sans écrire de PDF."""

    def __init__(self) -> None:
        """Initialise un compteur de destinations internes."""
        self._compteur = 0

    def add_link(self) -> int:
        """Retourne un identifiant distinct à chaque destination demandée."""
        self._compteur += 1
        return self._compteur


class NavigationRapportTest(unittest.TestCase):
    """Vérifie que les trois index sont issus du Markdown réel, sans liste statique."""

    @classmethod
    def setUpClass(cls) -> None:
        """Charge la source et prépare les ancres utilisées par les trois index."""
        cls.lignes = SOURCE.read_text(encoding="utf-8").splitlines()
        cls.ancres = construire_ancres(cls.lignes, FauxPdf())

    def test_marqueurs_declenchent_la_navigation_automatique(self) -> None:
        """Les repères signalent au moteur de régénérer tous les index."""
        self.assertTrue(navigation_automatique_active(self.lignes))
        self.assertFalse(navigation_automatique_active(["## Document sans index"] ))

    def test_sommaire_contient_le_manuel_illustre(self) -> None:
        """Le sommaire dérivé inclut le chapitre et les sous-sections du manuel."""
        entrees = entrees_sommaire_automatique(self.lignes, self.ancres)
        libelles = [entree[0] for entree in entrees]
        self.assertIn("7. Manuel d’utilisation", libelles)
        self.assertIn("7.2 Lire le manuel illustré et se repérer", libelles)
        self.assertIn("7.3 Utiliser le back-office", libelles)

    def test_table_des_figures_suit_toutes_les_captures(self) -> None:
        """Les figures existantes sont listées dans leur ordre de publication."""
        entrees = entrees_reperes_automatiques(self.lignes, self.ancres, "Figure")
        numeros = [int(re.match(r"Figure (\d+)", entree[0]).group(1)) for entree in entrees]
        self.assertEqual(numeros, list(range(1, 32)))
        self.assertIn("Figure 31 — Équipe", entrees[-1][0])

    def test_table_des_tableaux_suit_les_legendes_reelles(self) -> None:
        """La table des tableaux reprend les dernières légendes sans trou numérique."""
        entrees = entrees_reperes_automatiques(self.lignes, self.ancres, "Tableau")
        numeros = [re.match(r"Tableau (\d+[a-z]?)", entree[0]).group(1) for entree in entrees]
        self.assertEqual(len(numeros), len(set(numeros)))
        self.assertEqual(numeros[-3:], ["83", "84", "85"])

    def test_table_des_annexes_suit_les_titres_et_les_huit_annexes(self) -> None:
        """Les annexes titrées sont listées, paginées et liées sans saisie manuelle."""
        entrees = entrees_annexes_automatiques(self.lignes, self.ancres)
        self.assertEqual([entree[0].split(" —", maxsplit=1)[0] for entree in entrees], [
            f"Annexe {lettre}" for lettre in "ABCDEFGH"
        ])
        self.assertIn("Documents de maintenance", entrees[-1][0])
        self.assertTrue(all(entree[2] for entree in entrees))
        corps_rapport = "\n".join(self.lignes).split("## Annexes techniques", maxsplit=1)[0]
        for lettre in "ABCDEFGH":
            self.assertIn(f"Annexe {lettre}", corps_rapport)

    def test_definitions_de_notes_sont_retirees_du_flux_et_toutes_appelees(self) -> None:
        """Les appels source restent près du texte, sans définitions imprimées à la fin."""
        corps, notes = extraire_notes_de_bas_de_page(self.lignes)
        appels = set(re.findall(r"\[\^([A-Za-z0-9_-]+)\]", "\n".join(corps)))
        self.assertEqual(appels, set(notes))
        self.assertEqual(set(notes), {str(index) for index in range(1, 13)})
        self.assertNotIn("[^1]:", "\n".join(corps))

    def test_html_rend_des_notes_cliquables_a_l_occurrence_exacte(self) -> None:
        """Chaque note HTML possède un aller-retour interne et un identifiant unique."""
        rendu = render_html(SOURCE.read_text(encoding="utf-8"), "../../")
        identifiants = re.findall(r'\sid="([^"]+)"', rendu)
        self.assertEqual(len(identifiants), len(set(identifiants)))
        self.assertIn('href="#note-1-1" id="appel-note-1-1">[1]</a>', rendu)
        self.assertIn('id="note-1-1"', rendu)
        self.assertIn("<em>Sujet officiel SAÉ 302", rendu)
        self.assertIn('<h1>Table des annexes</h1>', rendu)
        self.assertIn('href="#annexe-H"', rendu)
        self.assertNotRegex(rendu, r"\[\^[A-Za-z0-9_-]+\]")
        self.assertNotIn("[^1]:", rendu)

    def test_html_rend_aussi_une_note_placee_dans_une_liste(self) -> None:
        """Les notes restent exploitables si une ressource est citée dans une liste."""
        rendu = insert_footnotes(
            "<ul><li>Élément documenté[^source].</li></ul>",
            {"source": "Auteur, *source de référence*."},
        )
        self.assertIn('href="#note-source-1" id="appel-note-source-1">[source]</a>', rendu)
        self.assertIn('<aside class="footnote" id="note-source-1">', rendu)
        self.assertIn("<em>source de référence</em>", rendu)


if __name__ == "__main__":
    unittest.main()
