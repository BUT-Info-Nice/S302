"""Tests des index automatiques du rapport universitaire MiniShop."""

from __future__ import annotations

import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPTS = ROOT / "scripts"
sys.path.insert(0, str(SCRIPTS))

from md_to_pdf import (  # noqa: E402
    construire_ancres,
    entrees_reperes_automatiques,
    entrees_sommaire_automatique,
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
        """Les trois repères signalent au moteur de régénérer les index."""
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


if __name__ == "__main__":
    unittest.main()
