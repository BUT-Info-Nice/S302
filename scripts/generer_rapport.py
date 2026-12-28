#!/usr/bin/env python3
"""Régénère en une commande les livrables navigables du rapport MiniShop.

Le sommaire, la table des figures et la table des tableaux sont reconstruits à
partir du Markdown à chaque lancement. Le rendu WeasyPrint est préféré lorsqu'il
est disponible ; le moteur FPDF2 du dépôt prend automatiquement le relais sur
un poste qui ne fournit pas les bibliothèques Pango/Cairo.

    python3 scripts/generer_rapport.py
    python3 scripts/generer_rapport.py --engine fpdf
    python3 scripts/generer_rapport.py --html-only
"""

from __future__ import annotations

import argparse
import os
from pathlib import Path

from generer_rapport_weasyprint import HTML_PREVIEW, OUTPUT, ROOT, SOURCE, render_html
from md_to_pdf import convertir


ENGINES = ("auto", "weasyprint", "fpdf")


def chemin_absolu(chemin: Path) -> Path:
    """Résout un chemin CLI relativement à la racine du dépôt.

    Args:
        chemin: Chemin absolu ou chemin relatif fourni par la ligne de commande.

    Returns:
        Chemin absolu correspondant.
    """
    return chemin if chemin.is_absolute() else ROOT / chemin


def ecrire_previsualisation(source: Path, sortie: Path) -> str:
    """Rend l'aperçu HTML avec les trois index automatiquement reconstruits.

    Args:
        source: Markdown du rapport.
        sortie: Fichier HTML de prévisualisation à écrire.

    Returns:
        HTML complet, réutilisé ensuite par le moteur WeasyPrint si nécessaire.
    """
    sortie.parent.mkdir(parents=True, exist_ok=True)
    base_relative = Path(os.path.relpath(ROOT, sortie.parent)).as_posix()
    base_href = "./" if base_relative == "." else f"{base_relative}/"
    rendu = render_html(source.read_text(encoding="utf-8"), base_href)
    sortie.write_text(rendu, encoding="utf-8")
    return rendu


def chemin_affiche(chemin: Path) -> Path:
    """Retourne un chemin lisible relativement au dépôt lorsque cela est possible.

    Args:
        chemin: Chemin absolu à présenter dans la sortie console.

    Returns:
        Chemin relatif au dépôt, ou le chemin absolu hors dépôt.
    """
    try:
        return chemin.relative_to(ROOT)
    except ValueError:
        return chemin


def ecrire_pdf_weasyprint(source: Path, sortie: Path) -> None:
    """Produit le PDF par WeasyPrint à partir de la source Markdown.

    Args:
        source: Markdown du rapport.
        sortie: PDF cible.

    Raises:
        Exception: Si WeasyPrint ou une de ses dépendances natives est indisponible.
    """
    from weasyprint import HTML

    sortie.parent.mkdir(parents=True, exist_ok=True)
    rendu = render_html(source.read_text(encoding="utf-8"), ROOT.as_uri() + "/")
    HTML(string=rendu, base_url=ROOT.as_uri() + "/").write_pdf(str(sortie))


def generer_pdf(source: Path, sortie: Path, moteur: str) -> str:
    """Produit le PDF par le moteur demandé, avec repli FPDF2 si autorisé.

    Args:
        source: Markdown du rapport.
        sortie: PDF cible.
        moteur: ``weasyprint``, ``fpdf`` ou ``auto``.

    Returns:
        Nom du moteur qui a effectivement produit le PDF.

    Raises:
        RuntimeError: Si le moteur imposé ne peut pas produire le PDF.
    """
    if moteur in {"auto", "weasyprint"}:
        try:
            ecrire_pdf_weasyprint(source, sortie)
        except Exception as erreur:
            if moteur == "weasyprint":
                raise RuntimeError(f"WeasyPrint ne peut pas produire le PDF : {erreur}") from erreur
            print(f"WeasyPrint indisponible ({erreur}) ; repli automatique vers FPDF2.")
        else:
            return "WeasyPrint"

    pages = convertir(source, sortie)
    print(f"PDF FPDF2 généré : {pages} pages.")
    return "FPDF2"


def main() -> int:
    """Analyse les options puis régénère le HTML et le PDF automatiquement."""
    analyseur = argparse.ArgumentParser(
        description="Régénérer le rapport MiniShop et ses index automatiques."
    )
    analyseur.add_argument("--source", type=Path, default=SOURCE, help="Markdown source du rapport")
    analyseur.add_argument("--html-output", type=Path, default=HTML_PREVIEW, help="Aperçu HTML cible")
    analyseur.add_argument("--pdf-output", type=Path, default=OUTPUT, help="PDF cible")
    analyseur.add_argument("--engine", choices=ENGINES, default="auto", help="Moteur PDF à utiliser")
    analyseur.add_argument("--html-only", action="store_true", help="Écrire seulement l'aperçu HTML")
    arguments = analyseur.parse_args()

    source = chemin_absolu(arguments.source)
    html_output = chemin_absolu(arguments.html_output)
    pdf_output = chemin_absolu(arguments.pdf_output)
    if not source.is_file():
        analyseur.error(f"source introuvable : {source}")

    ecrire_previsualisation(source, html_output)
    print(f"HTML avec index automatiques : {chemin_affiche(html_output)}")
    if arguments.html_only:
        return 0

    moteur = generer_pdf(source, pdf_output, arguments.engine)
    print(f"PDF avec index automatiques ({moteur}) : {chemin_affiche(pdf_output)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
