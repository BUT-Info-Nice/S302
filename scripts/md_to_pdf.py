#!/usr/bin/env python3
"""MiniShop — convertit un ou plusieurs documents Markdown en PDF académique A4 (fpdf2).

    python3 scripts/md_to_pdf.py docs/27-rapport-universitaire-projet-minishop.md --livrable
    python3 scripts/md_to_pdf.py docs/01-cahier-des-charges-MiniShop.md \
        --out dist/pdf/01-cahier-des-charges-MiniShop.pdf

Mise en page académique / grandes écoles (« format très droit ») :
* marges A4 strictes (20 mm gauche/droite, 20 mm haut/bas) ;
* cartouche institutionnel en page 1 (Université Côte d'Azur · SAÉ 302) ;
* corps en DejaVu Serif (9,8 pt), titres en DejaVu Sans Bold marine (#0F294A)
  avec protection anti-titre orphelin et code en DejaVu Sans Mono ;
* tableaux de style LaTeX booktabs (filets horizontaux uniquement) ;
* encadrés droits multi-lignes à barre latérale marine ;
* en-tête courant avec « Page X / Y » et pied de page normalisé ;
* sommaire, tables des figures, tableaux et annexes rendus comme liens internes cliquables ;
* renvois de chapitres, sections, tableaux, annexes et URL présents dans les tableaux activés.
"""

from __future__ import annotations

import argparse
import os
import re
import sys
import textwrap
from pathlib import Path
from urllib.parse import unquote, urlparse

try:
    from fpdf import FPDF
    from fpdf.enums import CharVPos, XPos, YPos
    from pygments import lex
    from pygments.lexers import TextLexer, get_lexer_by_name
    from pygments.styles import get_style_by_name
except ImportError:  # pragma: no cover
    print("✘ modules absents : pip install fpdf2 Pygments", file=sys.stderr)
    raise SystemExit(2)

RACINE = Path(__file__).resolve().parent.parent
BASE_CLOUDINARY_IMAGES = "https://res.cloudinary.com/deh8oeyl0/image/upload/"
DOSSIERS_IMAGES_CLOUDINARY = (
    RACINE / "docs" / "diagrams",
    RACINE / "docs" / "images" / "manuel",
    RACINE / "docs" / "img" / "logos",
    RACINE / "public" / "img",
    RACINE / "public" / "img" / "produits",
)


def resoudre_image_locale(source: Path, chemin: str) -> Path | None:
    """Résout une image locale, y compris le miroir local des assets Cloudinary.

    Les sources Markdown utilisent les URLs Cloudinary afin que les rendus Web
    ne dépendent plus des binaires versionnés. Lors d'une génération PDF locale,
    la copie de travail garde un miroir hors ligne des diagrammes, captures du
    manuel, logos et visuels produits déjà téléversés.
    """
    if chemin.startswith(BASE_CLOUDINARY_IMAGES):
        nom = Path(unquote(urlparse(chemin).path)).name
        for dossier in DOSSIERS_IMAGES_CLOUDINARY:
            candidat = dossier / nom
            if candidat.is_file():
                return candidat
        return None
    for base in (source.parent, RACINE):
        candidat = (base / chemin).resolve()
        if candidat.is_file():
            return candidat
    return None


MARINE = (15, 41, 74)          # #0F294A
MARINE_DOUX = (30, 58, 95)     # #1E3A5F
ENCRE = (15, 23, 42)           # #0F172A
ENCRE_DOUCE = (71, 85, 105)    # #475569
TRAIT = (203, 213, 225)        # #CBD5E1
TRAIT_FIN = (226, 232, 240)    # #E2E8F0
FOND_CODE = (248, 250, 252)    # #F8FAFC
FOND_ENTETE = (238, 242, 246)  # #EEF2F6
# Palette claire des éléments Markdown `code`, conservés comme texte PDF.
FOND_CODE_INLINE = (235, 237, 240)     # #EBEDF0
BORDURE_CODE_INLINE = (210, 214, 219)  # #D2D6DB
ENCRE_CODE_INLINE = (46, 51, 56)       # #2E3338
FOND_BLOC_CODE = (237, 243, 248)       # #EDF3F8
BORDURE_BLOC_CODE = (212, 223, 233)    # #D4DFE9
FOND_GOUTTIERE_CODE = (226, 232, 240)  # #E2E8F0
STYLE_CODE = get_style_by_name("friendly")
# Les repères déclarent qu'un document délègue ses index au générateur.
# Les listes elles-mêmes ne figurent donc jamais dans la source Markdown : elles
# sont reconstruites à chaque rendu, après ajout ou retrait d'un titre, d'une
# figure ou d'un tableau.
MARQUEUR_NAVIGATION_AUTOMATIQUE = re.compile(
    r"^\s*<!--\s*(?:sommaire-automatique|reperes-automatiques)\s*:\s*.+?\s*-->\s*$",
    re.IGNORECASE,
)
# Typographie des listes : interligne 1,5 et retrait suspendu d'un quart de
# pouce (6,35 mm), références usuelles pour les listes longues lisibles.
TAILLE_LISTE = 9.6
INTERLIGNE_LISTE = 5.1
RETRAIT_SUSPENDU_LISTE = 6.35
ESPACEMENT_LISTE = 7.2

SUBSTITUTIONS = {
    "✅": "[OK]", "✔": "[OK]", "☐": "[ ]", "⬜": "[ ]", "◐": "[~]",
    "⚠️": "!", "⚠": "!", "✘": "x", "✓": "v",
    "→": "->", "←": "<-", "↔": "<->", "⇄": "<->",
    "≤": "<=", "≥": ">=", "≠": "!=", "…": "...", "€": "EUR",
    "—": "-", "–": "-", "’": "'", "‘": "'", "“": '"', "”": '"',
    "•": "-", "·": "·", " ": " ", "−": "-",
}


def nettoyer(texte: str) -> str:
    """Remplace les caractères Unicode typographiques hors Latin-1 et les émojis.

    # Voir ADR-0004 : les polices DejaVu intégrées couvrent le jeu cible, mais
    # les tirets longs et guillemets courbes sont normalisés pour la lisibilité.

    Args:
        texte: Chaîne Unicode brute à normaliser pour FPDF2.

    Returns:
        Chaîne normalisée sans émojis hors plage.

    Example:
        >>> nettoyer("MiniShop — « Achat » ✅")
        'MiniShop - « Achat » [OK]'
    """
    for source, cible in SUBSTITUTIONS.items():
        texte = texte.replace(source, cible)
    return re.sub(r"[\U0001F000-\U0001FAFF\u2600-\u27BF\uFE0F]", "", texte)


def couleur_syntaxe(token: object) -> tuple[tuple[int, int, int], bool]:
    """Retourne la couleur et la graisse Pygments d'un jeton de code.

    La palette ``friendly`` est conçue pour les fonds clairs : elle garde un
    contraste confortable dans le PDF tout en distinguant commentaires,
    mots-clés, chaînes et noms de fonctions.
    """
    style = STYLE_CODE.style_for_token(token)
    couleur = style.get("color") or ""
    try:
        rgb = tuple(int(couleur[index:index + 2], 16) for index in (0, 2, 4))
    except ValueError:
        rgb = ENCRE_CODE_INLINE
    return rgb, bool(style.get("bold"))


def navigation_automatique_active(lignes: list[str]) -> bool:
    """Indique si le Markdown confie ses index au moteur de rendu.

    Un des marqueurs ``sommaire-automatique`` ou ``reperes-automatiques`` suffit
    à activer le calcul en deux passes. Cette détection évite de réserver le
    mécanisme au seul nom du rapport MiniShop et permet de régénérer les trois
    index depuis toute source Markdown qui adopte ces marqueurs.

    Args:
        lignes: Lignes brutes du document Markdown.

    Returns:
        ``True`` lorsqu'au moins un marqueur de navigation automatique est présent.
    """
    return any(MARQUEUR_NAVIGATION_AUTOMATIQUE.match(ligne) for ligne in lignes)


def normaliser_titre(texte: str) -> str:
    """Normalise un titre Markdown afin de l'utiliser comme clé de navigation.

    Args:
        texte: Titre ou entrée de sommaire pouvant contenir du Markdown inline.

    Returns:
        Clé insensible à la casse et aux espaces superflus.
    """
    texte = enlever_marquage_inline(texte)
    return re.sub(r"\s+", " ", texte).strip().casefold()


def normaliser_references_navigation(texte: str) -> str:
    """Retire le code Markdown des numéros cités après un chapitre ou une section.

    Cette normalisation limitée laisse les identifiants techniques intacts mais permet
    de reconnaître ``Chapitres `4.4`, `5.1` et `6``` comme une référence navigable.

    Args:
        texte: Texte Markdown inline à préparer avant son rendu.

    Returns:
        Texte dont les numéros de chapitre ou de section sont exploitables.
    """
    if not re.search(r"\b(?:chapitre|chapitres|section|sections)\s+", texte, flags=re.IGNORECASE):
        return texte
    return re.sub(r"`(\d+(?:\.\d+)*)`", r"\1", texte)


def construire_ancres(lignes: list[str], pdf: "Document") -> dict[str, int]:
    """Préalloue les destinations internes des titres, figures, tableaux et annexes.

    Args:
        lignes: Lignes Markdown complètes du document.
        pdf: Document FPDF cible dans lequel créer les destinations.

    Returns:
        Dictionnaire associant titres, numéros de sections, figures, tableaux
        et annexes à leurs liens PDF.
    """
    ancres: dict[str, int] = {}
    nombre_figures = 0
    for ligne in lignes:
        titre_trouve = re.match(r"^(#{1,4})\s+(.+)$", ligne.rstrip())
        if titre_trouve:
            titre = enlever_marquage_inline(titre_trouve.group(2))
            lien = pdf.add_link()
            cle = normaliser_titre(titre)
            ancres.setdefault(cle, lien)
            numero = re.match(r"^(\d+(?:\.\d+)*)\b", titre)
            if numero:
                ancres.setdefault(numero.group(1), lien)
            chapitre = re.match(r"^chapitre\s+(\d+)\b", titre, flags=re.IGNORECASE)
            if chapitre:
                ancres.setdefault(f"chapitre {chapitre.group(1)}", lien)
            annexe = re.match(r"^annexe\s+([a-z])\b", titre, flags=re.IGNORECASE)
            if annexe:
                ancres.setdefault(f"annexe {annexe.group(1).upper()}", lien)
            continue

        tableau_trouve = re.match(r"^\*Tableau\s+(\d+[a-z]?)\s+[—-]", ligne.rstrip(), re.IGNORECASE)
        if tableau_trouve:
            ancres.setdefault(f"tableau {tableau_trouve.group(1)}", pdf.add_link())
            continue

        if re.match(r"^\s*!\[[^\]]*\]\([^)\s]+[^)]*\)\s*$", ligne):
            nombre_figures += 1
            ancres.setdefault(f"figure {nombre_figures}", pdf.add_link())
    return ancres


def lien_sommaire(texte: str, ancres: dict[str, int]) -> int | None:
    """Résout une entrée du sommaire Markdown vers sa destination PDF.

    Args:
        texte: Texte de l'item de sommaire.
        ancres: Destinations créées à partir des titres du document.

    Returns:
        Identifiant FPDF de destination, ou ``None`` si aucun titre ne correspond.
    """
    cle = normaliser_titre(texte)
    if cle in ancres:
        return ancres[cle]
    # Une entrée de sommaire peut détailler son contenu après un tiret long,
    # alors que le titre cible est volontairement plus court (« Annexes
    # techniques — A : ... »). Le libellé principal reste la destination.
    cle_principale = normaliser_titre(re.split(r"\s+[—-]\s+", texte, maxsplit=1)[0])
    if cle_principale in ancres:
        return ancres[cle_principale]
    numero = re.match(r"^(\d+(?:\.\d+)*)\b", enlever_marquage_inline(texte).strip())
    if numero:
        return ancres.get(numero.group(1))
    chapitre = re.match(r"^chapitre\s+(\d+)\b", enlever_marquage_inline(texte).strip(), flags=re.IGNORECASE)
    if chapitre:
        return ancres.get(f"chapitre {chapitre.group(1)}")
    return None


def lien_chapitre(texte: str, ancres: dict[str, int]) -> int | None:
    """Résout une mention de chapitre ou de sous-section vers son ancre PDF.

    Args:
        texte: Fragment contenant « Chapitre 4 » ou « Chapitres 4.4, 5.1 et 6 ».
        ancres: Destinations internes préallouées.

    Returns:
        Identifiant FPDF de destination, ou ``None`` sans chapitre résoluble.
    """
    trouve = re.search(r"\bchapitres?\s+(\d+(?:\.\d+)*)", texte, flags=re.IGNORECASE)
    if not trouve:
        return None
    numero = trouve.group(1)
    return ancres.get(f"chapitre {numero}") or ancres.get(numero)


def lien_figure(texte: str, ancres: dict[str, int]) -> int | None:
    """Résout un libellé contenant « Figure N » vers son illustration PDF.

    Args:
        texte: Libellé de la table des figures.
        ancres: Destinations internes préallouées.

    Returns:
        Identifiant FPDF de destination, ou ``None`` sans numéro de figure.
    """
    trouve = re.search(r"\bfigure\s+(\d+)\b", enlever_marquage_inline(texte), flags=re.IGNORECASE)
    return ancres.get(f"figure {trouve.group(1)}") if trouve else None


def lien_tableau(texte: str, ancres: dict[str, int]) -> int | None:
    """Résout un libellé contenant « Tableau N » vers son tableau PDF.

    Args:
        texte: Libellé de la table des tableaux ou d'une cellule.
        ancres: Destinations internes préallouées.

    Returns:
        Identifiant FPDF de destination, ou ``None`` sans numéro de tableau.
    """
    trouve = re.search(r"\btableau\s+(\d+[a-z]?)\b", enlever_marquage_inline(texte), flags=re.IGNORECASE)
    return ancres.get(f"tableau {trouve.group(1)}") if trouve else None


def lien_reference(texte: str, ancres: dict[str, int]) -> int | str | None:
    """Résout la première référence navigable présente dans un texte.

    Les paragraphes et cellules peuvent pointer vers une figure, un tableau,
    une section (``§ 4.1.4``), une annexe ou une URL HTTP(S). Le rendu conserve
    le texte mais le rend activable dans un lecteur PDF.

    Args:
        texte: Contenu Markdown brut du paragraphe ou de la cellule.
        ancres: Destinations internes préallouées.

    Returns:
        Lien interne FPDF, URL externe, ou ``None`` si la cellule ne référence
        aucune destination connue.
    """
    lien = lien_chapitre(texte, ancres)
    if lien is not None:
        return lien

    lien = lien_figure(texte, ancres)
    if lien is not None:
        return lien

    lien = lien_tableau(texte, ancres)
    if lien is not None:
        return lien

    brut = enlever_marquage_inline(texte)
    section = re.search(r"§\s*(\d+(?:\.\d+)+)", brut)
    if section:
        lien = ancres.get(section.group(1))
        if lien is not None:
            return lien

    annexe = re.search(r"\bannexe\s+([a-z])\b", brut, flags=re.IGNORECASE)
    if annexe:
        lien = ancres.get(f"annexe {annexe.group(1).upper()}")
        if lien is not None:
            return lien

    url = re.search(r"https?://[^\s`|)]+", brut)
    return url.group(0).rstrip(".,;:") if url else None


def chiffres_romains(nombre: int) -> str:
    """Convertit un numéro de page positif en chiffres romains minuscules."""
    if nombre < 1:
        raise ValueError("Un numéro romain doit être strictement positif")
    valeurs = (
        (1000, "m"), (900, "cm"), (500, "d"), (400, "cd"),
        (100, "c"), (90, "xc"), (50, "l"), (40, "xl"),
        (10, "x"), (9, "ix"), (5, "v"), (4, "iv"), (1, "i"),
    )
    resultat: list[str] = []
    for valeur, symbole in valeurs:
        repetitions, nombre = divmod(nombre, valeur)
        resultat.append(symbole * repetitions)
    return "".join(resultat)


def trouver_polices() -> str:
    """Recherche le dossier contenant les polices DejaVu TrueType sur le système.

    Returns:
        Chemin absolu du premier dossier contenant ``DejaVuSans.ttf``.

    Raises:
        SystemExit: Si aucune police DejaVu n'est disponible localement.
    """
    for candidat in (
        "/usr/share/fonts/truetype/dejavu",
        "/usr/share/fonts/dejavu",
        "/usr/local/share/fonts/dejavu",
        os.path.expanduser("~/.fonts"),
    ):
        if os.path.isdir(candidat) and os.path.isfile(os.path.join(candidat, "DejaVuSans.ttf")):
            return candidat
    print("✘ polices DejaVu introuvables : installez fonts-dejavu-core", file=sys.stderr)
    raise SystemExit(2)


class Document(FPDF):
    """PDF A4 académique avec cartouche initial, en-tête paginé et pied de page."""

    MARGE_BAS_STANDARD = 20.0

    def __init__(self, titre_courant: str) -> None:
        """Initialise la géométrie A4, les marges et les polices embarquées.

        Args:
            titre_courant: Titre affiché dans l'en-tête des pages intérieures.
        """
        super().__init__(orientation="P", unit="mm", format="A4")
        self.titre_courant = nettoyer(titre_courant)
        self.premiere_page_corps: int | None = None
        self.premiere_page_posttexte: int | None = None
        self.page_quatrieme_couverture: int | None = None
        self.notes_par_page: dict[int, list[tuple[str, str]]] = {}
        self.set_auto_page_break(auto=True, margin=self.MARGE_BAS_STANDARD)
        self.set_margins(20, 20, 20)

        dossier = trouver_polices()
        sans = os.path.join(dossier, "DejaVuSans.ttf")
        sans_b = os.path.join(dossier, "DejaVuSans-Bold.ttf")
        serif = os.path.join(dossier, "DejaVuSerif.ttf")
        serif_b = os.path.join(dossier, "DejaVuSerif-Bold.ttf")
        mono = os.path.join(dossier, "DejaVuSansMono.ttf")
        mono_b = os.path.join(dossier, "DejaVuSansMono-Bold.ttf")

        self.add_font("Sans", "", sans)
        self.add_font("Sans", "B", sans_b)
        self.add_font("Sans", "I", sans)
        if os.path.isfile(serif):
            self.add_font("Doc", "", serif)
            self.add_font("Doc", "B", serif_b if os.path.isfile(serif_b) else serif)
            self.add_font("Doc", "I", serif)
        else:
            self.add_font("Doc", "", sans)
            self.add_font("Doc", "B", sans_b)
            self.add_font("Doc", "I", sans)
        self.add_font("Mono", "", mono)
        self.add_font("Mono", "B", mono_b if os.path.isfile(mono_b) else mono)

        self.set_font("Doc", "", 9.8)
        self.set_text_color(*ENCRE)

    def preparer_premiere_page_corps(self) -> None:
        """Déclare que la prochaine page sera la page arabe 1 du corps."""
        if self.premiere_page_corps is None:
            self.premiere_page_corps = self.page_no() + 1

    def preparer_premiere_page_posttexte(self) -> None:
        """Déclare que la prochaine page ouvre les post-textes en chiffres romains."""
        if self.premiere_page_posttexte is None:
            self.premiere_page_posttexte = self.page_no() + 1

    def preparer_quatrieme_couverture(self) -> None:
        """Déclare que la prochaine page est la quatrième de couverture non numérotée."""
        if self.page_quatrieme_couverture is None:
            self.page_quatrieme_couverture = self.page_no() + 1

    def est_page_sans_numerotation(self) -> bool:
        """Indique si la page active est une couverture sans en-tête ni pied de page."""
        return self.page_no() == 1 or self.page_no() == self.page_quatrieme_couverture

    def numero_page_pour(self, numero_physique: int) -> str:
        """Retourne le libellé de pagination correspondant à une page physique donnée."""
        if numero_physique == 1 or numero_physique == self.page_quatrieme_couverture:
            return ""
        if self.premiere_page_posttexte is not None and numero_physique >= self.premiere_page_posttexte:
            return chiffres_romains(numero_physique - self.premiere_page_posttexte + 1)
        if self.premiere_page_corps is None or numero_physique < self.premiere_page_corps:
            # La couverture physique est exclue du décompte des avant-textes.
            return chiffres_romains(numero_physique - 1)
        return str(numero_physique - self.premiere_page_corps + 1)

    def numero_page_affiche(self) -> str:
        """Retourne le numéro romain des avant/post-textes ou arabe du corps."""
        return self.numero_page_pour(self.page_no())

    def header(self) -> None:
        """Trace l'en-tête, hors couvertures, avec la numérotation adaptée."""
        if self.est_page_sans_numerotation():
            return
        self.set_font("Sans", "", 7.8)
        self.set_text_color(*ENCRE_DOUCE)
        largeur = self.w - self.l_margin - self.r_margin
        self.cell(largeur * 0.78, 5, self.titre_courant[:82], align="L")
        self.cell(largeur * 0.22, 5, f"Page {self.numero_page_affiche()}", align="R",
                  new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        self.set_draw_color(*TRAIT)
        self.set_line_width(0.2)
        self.line(self.l_margin, self.get_y() + 0.5, self.w - self.r_margin, self.get_y() + 0.5)
        self.ln(4.5)
        self.set_text_color(*ENCRE)

    def hauteur_notes(self, notes: list[tuple[str, str]]) -> float:
        """Estime la zone à réserver sous le texte pour un groupe de notes.

        Les références comportent parfois une URL longue : l'estimation conserve
        une marge de sécurité afin que la note et le pied institutionnel ne se
        recouvrent pas lorsque FPDF coupe l'URL sur deux lignes.
        """
        hauteur = 2.8
        for _, contenu in notes:
            lignes = max(1, (len(enlever_marquage_inline(contenu)) + 119) // 120)
            hauteur += lignes * 3.05 + 0.65
        return hauteur

    def reserver_notes_de_bas_de_page(self, appels: list[tuple[str, str]]) -> None:
        """Réserve le bas de la page active et mémorise ses sources.

        Le texte courant ne continue jamais dans la zone de note. Les références
        sont ensuite écrites par :meth:`footer`, à la place attendue dans une
        publication universitaire, et non entre deux paragraphes du corps.
        """
        if not appels:
            return
        page = self.page_no()
        existantes = self.notes_par_page.get(page, [])
        toutes_les_notes = [*existantes, *appels]
        marge_requise = self.MARGE_BAS_STANDARD + self.hauteur_notes(toutes_les_notes) + 2.0
        # Un paragraphe courant peut encore prendre quelques lignes. Lorsqu'il
        # est trop proche de la zone réservée, il repart avec ses notes sur une
        # page fraîche plutôt que de chevaucher le pied de page.
        if self.get_y() > self.h - marge_requise - 27.0:
            self.add_page()
            page = self.page_no()
            existantes = []
            toutes_les_notes = list(appels)
            marge_requise = self.MARGE_BAS_STANDARD + self.hauteur_notes(toutes_les_notes) + 2.0
        self.notes_par_page[page] = toutes_les_notes
        self.set_auto_page_break(auto=True, margin=marge_requise)

    def rendre_notes_de_bas_de_page(self) -> None:
        """Écrit les notes associées à la page juste au-dessus de son pied."""
        notes = self.notes_par_page.get(self.page_no(), [])
        if not notes:
            return
        hauteur = self.hauteur_notes(notes)
        self.set_y(self.h - self.MARGE_BAS_STANDARD - hauteur)
        self.set_draw_color(*TRAIT)
        self.set_line_width(0.16)
        y = self.get_y()
        self.line(self.l_margin, y, self.w - self.r_margin, y)
        self.ln(1.6)
        self.set_font("Sans", "I", 6.7)
        self.set_text_color(*ENCRE_DOUCE)
        for position, (identifiant, contenu) in enumerate(notes):
            note = f"Note {identifiant} — {enlever_marquage_inline(contenu)}"
            self.multi_cell(
                0,
                3.05,
                nettoyer(note),
                align="L",
                new_x=XPos.LMARGIN,
                new_y=YPos.NEXT,
            )
            if position < len(notes) - 1:
                self.ln(0.65)
        self.set_text_color(*ENCRE)

    def footer(self) -> None:
        """Trace les notes sources et le pied institutionnel hors couvertures."""
        if self.est_page_sans_numerotation():
            return
        self.rendre_notes_de_bas_de_page()
        self.set_y(-14)
        self.set_draw_color(*TRAIT)
        self.set_line_width(0.2)
        self.line(self.l_margin, self.get_y() - 1.2, self.w - self.r_margin, self.get_y() - 1.2)
        self.set_font("Sans", "", 7.3)
        self.set_text_color(*ENCRE_DOUCE)
        largeur = self.w - self.l_margin - self.r_margin
        self.cell(largeur * 0.7, 5, "Université Côte d'Azur · BUT Informatique · SAÉ 302 — MiniShop", align="L")
        self.cell(largeur * 0.3, 5, "Dossier technique", align="R")
        # La marge étendue ne concerne que la page dont les notes viennent
        # d'être écrites ; les pages suivantes retrouvent leur zone de texte.
        self.set_auto_page_break(auto=True, margin=self.MARGE_BAS_STANDARD)

    def cartouche_initial(self) -> None:
        """Dessine le bandeau institutionnel d'ouverture des documents génériques."""
        self.set_font("Sans", "B", 7.8)
        self.set_text_color(*MARINE)
        self.cell(0, 4.2, "UNIVERSITÉ CÔTE D'AZUR  ·  IUT DE NICE  ·  BUT INFORMATIQUE (SAÉ 302)",
                  new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        self.set_font("Sans", "", 8)
        self.set_text_color(*ENCRE_DOUCE)
        self.cell(0, 4.4, "Projet MiniShop  ·  Johan Polsinelli & Chahd Gouiaa",
                  new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        y = self.get_y() + 1.2
        self.set_draw_color(*MARINE)
        self.set_line_width(0.55)
        self.line(self.l_margin, y, self.w - self.r_margin, y)
        self.set_line_width(0.18)
        self.line(self.l_margin, y + 1.0, self.w - self.r_margin, y + 1.0)
        self.set_y(y + 4.5)
        self.set_text_color(*ENCRE)

    def couverture_rapport(self, titre: str, auteurs: str, encadrant: str, formation: str, annee: str) -> None:
        """Dessine une couverture de rapport projet autonome et non numérotée.

        Les signatures graphiques de tête matérialisent l'identité choisie par
        l'utilisateur : Université Côte d'Azur et IUT Nice Côte d'Azur. Elles
        remplacent les marques de l'exemple UM2/Montpellier, inexactes ici.
        """
        largeur = self.w - self.l_margin - self.r_margin
        logo_uca = RACINE / "public" / "img" / "logo-universite-cote-azur.png"
        logo_iut = RACINE / "public" / "img" / "logo-iut-nice-cote-azur.png"
        if logo_uca.is_file() and logo_iut.is_file():
            # Les fichiers fournis reprennent les signatures institutionnelles
            # complètes, plutôt qu'une reconstruction typographique approchée.
            self.image(str(logo_uca), x=self.l_margin, y=12.7, w=50.0)
            self.image(str(logo_iut), x=self.w - self.r_margin - 18.0, y=8.5, w=18.0)
        else:
            self.set_fill_color(*MARINE)
            self.rect(self.l_margin, 13.5, 7.2, 7.2, style="F")
            self.set_font("Sans", "B", 15)
            self.set_text_color(255, 255, 255)
            self.text(self.l_margin + 1.0, 18.8, "U")
            self.set_font("Sans", "B", 11.5)
            self.set_text_color(*MARINE)
            self.text(self.l_margin + 9.4, 17.6, "UNIVERSITÉ")
            self.set_font("Sans", "B", 8.5)
            self.text(self.l_margin + 9.4, 22.0, "CÔTE D'AZUR")

            x_iut = self.w - self.r_margin - 49
            self.set_draw_color(*MARINE_DOUX)
            self.set_line_width(0.75)
            self.line(x_iut, 15.1, x_iut, 23.2)
            self.set_font("Sans", "B", 14)
            self.set_text_color(*MARINE_DOUX)
            self.text(x_iut + 3.2, 18.8, "IUT")
            self.set_font("Sans", "B", 7.4)
            self.text(x_iut + 3.2, 22.3, "NICE CÔTE D'AZUR")

        self.set_draw_color(*MARINE)
        self.set_line_width(0.42)
        self.line(self.l_margin, 34.0, self.w - self.r_margin, 34.0)
        self.set_draw_color(*TRAIT)
        self.set_line_width(0.18)
        self.line(self.l_margin, 35.1, self.w - self.r_margin, 35.1)

        self.set_y(39)
        self.set_font("Sans", "B", 8.6)
        self.set_text_color(*MARINE_DOUX)
        self.cell(0, 5, "RAPPORT DE PROJET", align="C", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        self.set_y(50)
        self.set_font("Sans", "B", 16.5)
        self.set_text_color(*MARINE)
        self.multi_cell(largeur, 8.2, nettoyer(titre), align="C", new_x=XPos.LMARGIN, new_y=YPos.NEXT)

        illustration = RACINE / "public" / "img" / "illustration-achat.jpg"
        if illustration.is_file():
            self.set_draw_color(*TRAIT)
            self.set_line_width(0.35)
            self.rect(42, 89, 126, 68.8)
            self.image(str(illustration), x=42.6, y=89.6, w=124.8)

        self.set_y(166)
        self.set_font("Sans", "B", 8.1)
        self.set_text_color(*ENCRE_DOUCE)
        self.cell(0, 4.5, "RÉALISÉ PAR", align="C", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        self.set_font("Sans", "B", 11)
        self.set_text_color(*MARINE)
        self.multi_cell(largeur, 5.4, nettoyer(auteurs), align="C", new_x=XPos.LMARGIN, new_y=YPos.NEXT)

        self.set_y(188)
        self.set_font("Sans", "", 8.1)
        self.set_text_color(*ENCRE_DOUCE)
        self.cell(0, 4.5, "SOUS LA DIRECTION DE", align="C", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        self.set_font("Sans", "B", 9.8)
        self.set_text_color(*MARINE)
        self.cell(0, 5, nettoyer(encadrant), align="C", new_x=XPos.LMARGIN, new_y=YPos.NEXT)

        self.set_y(218)
        self.set_draw_color(*TRAIT)
        self.set_line_width(0.2)
        self.line(58, 218, 152, 218)
        self.set_y(224)
        self.set_font("Sans", "B", 9.2)
        self.set_text_color(*MARINE)
        self.cell(0, 5, nettoyer(formation), align="C", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        self.set_font("Sans", "", 8.8)
        self.set_text_color(*ENCRE_DOUCE)
        self.cell(0, 5, f"Année universitaire {nettoyer(annee)}", align="C",
                  new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        self.set_text_color(*ENCRE)


# Les liens sont utiles dans les sources Markdown et les rendus HTML, mais un
# PDF imprimé ne doit jamais exposer sa syntaxe ``[libellé](cible)``. Les liens
# d'images/badges sont traités avant les liens textuels car leur libellé contient
# lui-même une paire de crochets.
MOTIF_LIEN_IMAGE = re.compile(
    r"\[!\[([^\]\n]*)\]\((?:[^()]|\([^()]*\))*\)\]\((?:[^()]|\([^()]*\))*\)"
)
MOTIF_LIEN_MARKDOWN = re.compile(
    r"(?<!!)\[([^\]\n]+)\]\((?:[^()]|\([^()]*\))*\)"
)


def aplatir_liens_markdown(texte: str) -> str:
    """Conserve le libellé d'un lien Markdown sans imprimer sa cible dans le PDF.

    Les chemins et URL restent actifs dans les sources et les exports HTML. Le
    PDF académique affiche en revanche seulement le libellé, notamment le nom
    d'un fichier quand la source emploie ``[`guide.md`](guide.md)``. Le retrait
    des accents graves évite de dessiner une pastille de code grise autour de
    ces simples renvois documentaires.

    Args:
        texte: Texte Markdown inline potentiellement porteur de liens.

    Returns:
        Texte sans la syntaxe ``[...](...)`` des liens Markdown.

    Example:
        >>> aplatir_liens_markdown("Lire [`guide.md`](guide.md) et [la référence](https://example.test/a).")
        'Lire guide.md et la référence.'
        >>> aplatir_liens_markdown("[![CI](badge.svg)](https://example.test)")
        'CI'
    """
    def libelle(trouve: re.Match[str]) -> str:
        return re.sub(r"`([^`]+)`", r"\1", trouve.group(1)).strip()

    texte = MOTIF_LIEN_IMAGE.sub(lambda trouve: trouve.group(1).strip() or "Illustration", texte)
    return MOTIF_LIEN_MARKDOWN.sub(libelle, texte)


MOTIFS = [
    ("appel_note", re.compile(r"\uFFF0note:([A-Za-z0-9_-]+)\uFFF1")),
    ("code", re.compile(r"`([^`]+)`")),
    ("gras_ital", re.compile(r"\*\*\*([^*\n]+?)\*\*\*")),
    ("gras_ital_final", re.compile(r"\*\*(.+?)\*\*\*")),
    ("gras", re.compile(r"\*\*(.+?)\*\*")),
    ("ital", re.compile(r"(?<![\w*])\*([^*\n]+)\*(?![\w*])")),
]
REFERENCES_INTERNES = re.compile(
    r"\bchapitres?\s+\d+(?:\.\d+)*(?:\s*(?:,|et|à|–|-)\s*\d+(?:\.\d+)*)*"
    r"|\b(?:figure|tableau)\s+\d+[a-z]?\b|§\s*\d+(?:\.\d+)+|\bannexe\s+[a-z]\b",
    flags=re.IGNORECASE,
)
MOTIF_APPEL_NOTE = re.compile(r"\[\^([A-Za-z0-9_-]+)\]")
MOTIF_DEFINITION_NOTE = re.compile(r"^\s*\[\^([A-Za-z0-9_-]+)\]:\s*(.+?)\s*$")


def extraire_notes_de_bas_de_page(lignes: list[str]) -> tuple[list[str], dict[str, str]]:
    """Sépare les définitions de notes de bas de page du corps Markdown.

    La syntaxe compacte ``[^1]`` et ``[^1]: source`` conserve les appels au
    plus près de l'affirmation documentée. Les définitions sont retirées du
    flux normal afin que le moteur PDF les rende, en petit corps, sous le
    paragraphe qui les appelle plutôt que dans la bibliographie.

    Args:
        lignes: Lignes Markdown complètes du document source.

    Returns:
        Les lignes sans définitions et le dictionnaire ``identifiant -> note``.

    Raises:
        ValueError: Si un même identifiant reçoit deux définitions différentes.
    """
    corps: list[str] = []
    notes: dict[str, str] = {}
    for ligne in lignes:
        trouve = MOTIF_DEFINITION_NOTE.match(ligne)
        if trouve is None:
            corps.append(ligne)
            continue
        identifiant, contenu = trouve.groups()
        if identifiant in notes and notes[identifiant] != contenu:
            raise ValueError(f"Note de bas de page dupliquée : {identifiant}")
        notes[identifiant] = contenu
    return corps, notes


def segments(texte: str) -> list[tuple[str, str]]:
    """Découpe une ligne Markdown en segments (texte, appel, code, gras, italique).

    Args:
        texte: Chaîne Markdown inline à segmenter.

    Returns:
        Liste de couples ``(genre, contenu)``.

    Example:
        >>> segments("Règle **RB-01** (`SQL`)")
        [('texte', 'Règle '), ('gras', 'RB-01'), ('texte', ' ('), ('code', 'SQL'), ('texte', ')')]
    """
    sortie: list[tuple[str, str]] = []
    reste = texte
    while reste:
        meilleur = None
        for genre, motif in MOTIFS:
            trouve = motif.search(reste)
            if trouve and (meilleur is None or trouve.start() < meilleur[0].start()):
                meilleur = (trouve, genre)
        if meilleur is None:
            sortie.append(("texte", reste))
            break
        trouve, genre = meilleur
        if trouve.start() > 0:
            sortie.append(("texte", reste[: trouve.start()]))
        contenu = trouve.group(1)
        if genre in {"gras", "gras_ital", "gras_ital_final"}:
            # Les italiques imbriqués dans un gras (ex. **titre *terme**)
            # ne doivent jamais laisser leurs marqueurs Markdown dans le PDF.
            contenu = contenu.replace("*", "")
        sortie.append((genre, contenu))
        reste = reste[trouve.end():]
    return sortie


def enlever_marquage_inline(texte: str) -> str:
    """Retire le marquage inline gras, italique et code d'une chaîne.

    Args:
        texte: Texte pouvant contenir du formatage Markdown inline.

    Returns:
        Texte brut sans délimiteurs Markdown.

    Example:
        >>> enlever_marquage_inline("**Titre** avec *accent* et `code`")
        'Titre avec accent et code'
    """
    texte = aplatir_liens_markdown(texte)
    texte = re.sub(r"`([^`]+)`", r"\1", texte)
    texte = re.sub(r"\*\*(.+?)\*\*", r"\1", texte)
    return re.sub(r"(?<![\w*])\*([^*\n]+)\*(?![\w*])", r"\1", texte)


def nom_avec_nom_en_majuscules(texte: str) -> str:
    """Met le nom de famille final en capitales pour la couverture académique."""
    morceaux = [partie.strip() for partie in re.split(r"\s*(?:&| et )\s*", texte) if partie.strip()]
    formatés = []
    for morceau in morceaux:
        mots = morceau.split()
        if mots:
            mots[-1] = mots[-1].upper()
        formatés.append(" ".join(mots))
    return "  ·  ".join(formatés)


def donnees_couverture(markdown: str, titre: str) -> dict[str, str]:
    """Extrait les éléments factuels de la fiche académique pour la couverture."""
    champs = {
        "auteurs": "Johan POLSINELLI  ·  Chahd GOUIAA",
        "encadrant": "Thanh-Phuong NGUYEN",
        "formation": "BUT Informatique · SAÉ 302",
        "annee": "2026 – 2027",
    }
    for ligne in markdown.splitlines():
        trouve = re.match(r"^\|\s*\*\*(.+?)\*\*\s*\|\s*(.+?)\s*\|$", ligne)
        if not trouve:
            continue
        cle, valeur = trouve.groups()
        valeur = enlever_marquage_inline(valeur)
        if cle == "Auteurs (binôme)":
            champs["auteurs"] = nom_avec_nom_en_majuscules(valeur)
        elif cle == "Encadrant pédagogique":
            valeur = re.sub(r"\s*\([^)]*\)", "", valeur)
            valeur = re.sub(r"^M(?:r|me)?\.?\s+", "", valeur, flags=re.IGNORECASE)
            champs["encadrant"] = nom_avec_nom_en_majuscules(valeur)
        elif cle == "Formation & Unité":
            champs["formation"] = "BUT Informatique · SAÉ 302"
        elif cle == "Année universitaire":
            champs["annee"] = valeur
    titre_sans_type = re.sub(r"^Rapport de projet universitaire\s+[—-]\s*", "", titre)
    champs["titre"] = titre_sans_type
    return champs


def entrees_sommaire_automatique(lignes: list[str], ancres: dict[str, int]) -> list[tuple[str, int, int]]:
    """Construit le plan réellement publié, depuis l'introduction jusqu'aux annexes.

    Les avant-textes et la quatrième de couverture sont exclus. Les chapitres
    utilisent ``1.``, les sections conservent leur identifiant ``1.1`` et les
    sous-sections numérotées ``1.1.1`` forment le troisième et dernier niveau.
    Cette sélection donne une vue globale fidèle qui tient sur deux pages, même
    pour un rapport long.
    """
    entrees: list[tuple[str, int, int]] = []
    apres_introduction = False
    titres_racines = {
        "introduction générale",
        "conclusion générale et perspectives",
        "bibliographie et sitographie",
        "annexes techniques",
    }
    for ligne in lignes:
        trouve = re.match(r"^(#{2,4})\s+(.+)$", ligne.rstrip())
        if not trouve:
            continue
        niveau, titre = len(trouve.group(1)), trouve.group(2)
        titre_normalise = normaliser_titre(titre)
        if titre_normalise == "introduction générale":
            apres_introduction = True
        if not apres_introduction or titre_normalise == "quatrième de couverture":
            if titre_normalise == "quatrième de couverture":
                break
            continue
        lien = ancres.get(titre_normalise)
        if lien is None:
            continue
        chapitre = re.match(r"^Chapitre\s+(\d+)\s+[—-]\s+(.+)$", titre, flags=re.IGNORECASE)
        if chapitre:
            entrees.append((f"{chapitre.group(1)}. {enlever_marquage_inline(chapitre.group(2))}", 0, lien))
            continue
        if titre_normalise in titres_racines:
            entrees.append((enlever_marquage_inline(titre), 0, lien))
            continue
        if niveau == 3 and re.match(r"^\d+\.\d+\b", titre):
            entrees.append((enlever_marquage_inline(titre), 1, lien))
            continue
        if niveau == 4 and re.match(r"^\d+\.\d+\.\d+\b", titre):
            entrees.append((enlever_marquage_inline(titre), 2, lien))
            continue
        if niveau == 3 and titre_normalise.startswith("annexe "):
            entrees.append((enlever_marquage_inline(titre), 1, lien))
    return entrees


def entrees_reperes_automatiques(
    lignes: list[str], ancres: dict[str, int], genre: str
) -> list[tuple[str, int, int]]:
    """Construit une table de figures ou de tableaux à partir des légendes réelles.

    Args:
        lignes: Contenu Markdown complet du rapport.
        ancres: Destinations internes déjà réservées.
        genre: Libellé singulier recherché, ``Figure`` ou ``Tableau``.

    Returns:
        Légendes, niveau visuel et destinations internes dans l'ordre du rapport.
    """
    entree = re.compile(rf"^\*{genre}\s+(\d+[a-z]?)\s+[—-]\s+(.+?)\*\s*$", re.IGNORECASE)
    resultats: list[tuple[str, int, int]] = []
    for ligne in lignes:
        trouve = entree.match(ligne.strip())
        if not trouve:
            continue
        numero, legende = trouve.groups()
        lien = ancres.get(f"{genre.casefold()} {numero}")
        if lien is None:
            continue
        texte = f"{genre} {numero} — {enlever_marquage_inline(legende)}"
        resultats.append((texte, 0, lien))
    return resultats


def entrees_annexes_automatiques(
    lignes: list[str], ancres: dict[str, int]
) -> list[tuple[str, int, int]]:
    """Construit la table des annexes depuis leurs titres effectivement publiés.

    Args:
        lignes: Contenu Markdown complet du rapport.
        ancres: Destinations internes déjà réservées.

    Returns:
        Titres d'annexes, niveau visuel et destinations internes dans l'ordre.
    """
    entree = re.compile(r"^#{3,4}\s+(Annexe\s+([A-Z])\s+[—-]\s+.+?)\s*$", re.IGNORECASE)
    resultats: list[tuple[str, int, int]] = []
    for ligne in lignes:
        trouve = entree.match(ligne.rstrip())
        if not trouve:
            continue
        titre, lettre = trouve.groups()
        lien = ancres.get(f"annexe {lettre.upper()}")
        if lien is None:
            continue
        resultats.append((enlever_marquage_inline(titre), 0, lien))
    return resultats


class Redacteur:
    """Moteur de mise en page des blocs Markdown vers un objet Document FPDF."""

    def __init__(
        self,
        pdf: Document,
        source: Path,
        ancres: dict[str, int],
        notes_de_bas_de_page: dict[str, str] | None = None,
    ) -> None:
        """Associe le moteur de rédaction à la source, ses ancres et ses notes.

        Args:
            pdf: Instance ``Document`` dans laquelle écrire.
            source: Chemin du fichier source servant de référence aux images.
            ancres: Destinations internes préallouées pour la navigation.
            notes_de_bas_de_page: Définitions appelées par la syntaxe ``[^n]``.
        """
        self.pdf = pdf
        self.source = source
        self.ancres = ancres
        self.definitions_notes_de_bas_de_page = notes_de_bas_de_page or {}

    def _police(self, genre: str, taille: float) -> None:
        if genre == "code":
            self.pdf.set_font("Mono", "", max(taille - 1.1, 6.5))
            self.pdf.set_text_color(*ENCRE_CODE_INLINE)
        elif genre in {"gras", "gras_ital", "gras_ital_final"}:
            self.pdf.set_font("Doc", "B", taille)
            self.pdf.set_text_color(*ENCRE)
        elif genre == "ital":
            self.pdf.set_font("Doc", "I", taille)
            self.pdf.set_text_color(*ENCRE)
        else:
            self.pdf.set_font("Doc", "", taille)
            self.pdf.set_text_color(*ENCRE)

    def _pastille_code(self, x: float, y: float, largeur: float, hauteur: float) -> None:
        """Dessine une pastille de code à coins arrondis avec bordure fine.

        FPDF2 2.7 ne propose pas de primitive publique de rectangle arrondi. La
        forme est donc constituée de rectangles et de disques pleins : elle reste
        vectorielle et compatible avec la version minimale documentée du dépôt.
        """
        rayon = min(1.05, largeur / 2, hauteur / 2)
        epaisseur_bordure = 0.2

        def forme_arrondie(
            origine_x: float,
            origine_y: float,
            largeur_forme: float,
            hauteur_forme: float,
            rayon_forme: float,
            couleur: tuple[int, int, int],
        ) -> None:
            self.pdf.set_fill_color(*couleur)
            self.pdf.rect(
                origine_x + rayon_forme,
                origine_y,
                largeur_forme - 2 * rayon_forme,
                hauteur_forme,
                style="F",
            )
            self.pdf.rect(
                origine_x,
                origine_y + rayon_forme,
                largeur_forme,
                hauteur_forme - 2 * rayon_forme,
                style="F",
            )
            for cercle_x, cercle_y in (
                (origine_x, origine_y),
                (origine_x + largeur_forme - 2 * rayon_forme, origine_y),
                (origine_x, origine_y + hauteur_forme - 2 * rayon_forme),
                (origine_x + largeur_forme - 2 * rayon_forme, origine_y + hauteur_forme - 2 * rayon_forme),
            ):
                self.pdf.ellipse(cercle_x, cercle_y, 2 * rayon_forme, 2 * rayon_forme, style="F")

        forme_arrondie(x, y, largeur, hauteur, rayon, BORDURE_CODE_INLINE)
        forme_arrondie(
            x + epaisseur_bordure,
            y + epaisseur_bordure,
            largeur - 2 * epaisseur_bordure,
            hauteur - 2 * epaisseur_bordure,
            max(rayon - epaisseur_bordure, 0),
            FOND_CODE_INLINE,
        )

    def ligne_riche(
        self,
        texte: str,
        taille: float,
        hauteur_ligne: float,
        lien: int | None = None,
        retrait_continuation: float = 0,
    ) -> None:
        """Écrit un texte riche, des renvois et du code Markdown sans image.

        Les fragments Markdown peuvent changer de police au milieu d'une phrase.
        FPDF scinde un fragment non sécable qui arrive en fin de ligne ; chaque
        mot est donc placé explicitement sur la ligne suivante lorsqu'il ne
        tient pas dans l'espace restant.

        Args:
            texte: Chaîne Markdown inline à rendre.
            taille: Taille de police en points.
            hauteur_ligne: Hauteur de ligne en millimètres.
            lien: Destination PDF appliquée à tout le fragment, si définie.
            retrait_continuation: Retrait en millimètres conservé après un retour
                à la ligne ou un saut de page, pour les listes à retrait suspendu.
        """
        espace_en_attente = ""
        # ``FPDF.write`` réserve une marge interne de cellule de chaque côté.
        # On anticipe ces 2 × ``c_margin`` pour qu'il ne scinde jamais le mot.
        limite_droite = self.pdf.w - self.pdf.r_margin - 2 * self.pdf.c_margin - 0.1
        x_continuation = self.pdf.l_margin + retrait_continuation

        def commencer_ligne_suivante() -> None:
            """Passe à la ligne en gardant le retrait suspendu de l'élément."""
            self.pdf.ln(hauteur_ligne)
            self.pdf.set_x(x_continuation)

        def fragmenter_code(contenu: str, largeur_max: float) -> list[str]:
            """Découpe un code inline trop long sans laisser dépasser sa pastille."""
            morceaux: list[str] = []
            courant = ""
            for element in re.findall(r"\s+|\S+", contenu):
                candidat = courant + element
                if courant and self.pdf.get_string_width(candidat) > largeur_max:
                    morceaux.append(courant)
                    courant = element
                else:
                    courant = candidat
                while self.pdf.get_string_width(courant) > largeur_max:
                    coupe = ""
                    reste = courant
                    for position, caractere in enumerate(reste):
                        if coupe and self.pdf.get_string_width(coupe + caractere) > largeur_max:
                            morceaux.append(coupe)
                            courant = reste[position:]
                            break
                        coupe += caractere
                    else:
                        courant = coupe
            if courant:
                morceaux.append(courant)
            return morceaux

        def ecrire_fragment(
            fragment: str, destination: int | str | None, est_code: bool = False
        ) -> None:
            """Écrit des mots entiers ; un code Markdown garde sa pastille unique."""
            nonlocal espace_en_attente
            marge_horizontale_pastille = 0.85
            largeur_max_code = (
                limite_droite - x_continuation - self.pdf.c_margin - marge_horizontale_pastille
            )
            if est_code and self.pdf.get_string_width(fragment) > largeur_max_code:
                morceaux = fragmenter_code(fragment, largeur_max_code)
            elif est_code:
                morceaux = [fragment]
            else:
                morceaux = re.findall(r"[^ \t\r\n]+|[ \t\r\n]+", fragment)
            for index, morceau in enumerate(morceaux):
                if morceau.isspace():
                    espace_en_attente += morceau
                    continue

                if self.pdf.will_page_break(hauteur_ligne):
                    self.pdf.add_page()
                    self.pdf.set_x(x_continuation)
                x = self.pdf.get_x()
                est_debut_ligne = x <= x_continuation + 0.01
                marge_pastille = (
                    self.pdf.c_margin + marge_horizontale_pastille if est_code else 0.0
                )
                largeur = self.pdf.get_string_width(espace_en_attente + morceau) + marge_pastille
                if not est_debut_ligne and x + largeur > limite_droite:
                    commencer_ligne_suivante()
                    espace_en_attente = ""
                elif not est_debut_ligne and espace_en_attente:
                    self.pdf.write(hauteur_ligne, espace_en_attente)

                # Une espace en tête de ligne est volontairement abandonnée.
                if self.pdf.get_x() <= x_continuation + 0.01:
                    espace_en_attente = ""
                if est_code:
                    largeur_code = self.pdf.get_string_width(morceau)
                    hauteur_pastille = min(hauteur_ligne - 0.4, self.pdf.font_size + 0.85)
                    self._pastille_code(
                        self.pdf.get_x() + self.pdf.c_margin - marge_horizontale_pastille,
                        self.pdf.get_y() + (hauteur_ligne - hauteur_pastille) / 2,
                        largeur_code + 2 * marge_horizontale_pastille,
                        hauteur_pastille,
                    )
                self.pdf.write(hauteur_ligne, morceau, link=destination)
                espace_en_attente = ""
                if est_code and index < len(morceaux) - 1:
                    commencer_ligne_suivante()

        texte = normaliser_references_navigation(texte)
        for genre, contenu in segments(nettoyer(aplatir_liens_markdown(texte))):
            if genre == "appel_note":
                # FPDF2 applique l'élévation et l'échelle dans ce contexte local
                # sans modifier la police ou la ligne de base du texte suivant.
                with self.pdf.local_context(
                    char_vpos=CharVPos.SUP,
                    font_family="Sans",
                    font_style="B",
                    font_size_pt=max(6.0, taille * 0.68),
                    text_color=MARINE,
                ):
                    ecrire_fragment(f"[{contenu}]", lien)
                continue
            self._police(genre, taille)
            if genre == "code":
                ecrire_fragment(contenu, lien, est_code=True)
                continue
            if lien is not None:
                ecrire_fragment(contenu, lien)
                continue

            position = 0
            for reference in REFERENCES_INTERNES.finditer(contenu):
                ecrire_fragment(contenu[position:reference.start()], None)
                ecrire_fragment(reference.group(0), lien_reference(reference.group(0), self.ancres))
                position = reference.end()
            ecrire_fragment(contenu[position:], None)

    def titre(self, texte: str, niveau: int, lien: int | None = None) -> None:
        """Rend un titre hiérarchique avec garde anti-titre orphelin et filet.

        Args:
            texte: Intitulé du titre Markdown.
            niveau: Niveau de titre de 1 à 4.
            lien: Destination interne préallouée pour ce titre, si définie.
        """
        tailles = {1: 16.5, 2: 12.5, 3: 10.8, 4: 9.8}
        taille = tailles.get(niveau, 9.8)
        # Garde anti-titre orphelin
        if niveau >= 2 and self.pdf.get_y() > self.pdf.h - self.pdf.b_margin - 24:
            self.pdf.add_page()
        if lien is not None:
            self.pdf.set_link(lien, page=self.pdf.page_no(), y=self.pdf.get_y())
        if niveau > 1:
            self.pdf.ln(3.2 if niveau == 2 else 2.2)
        self.pdf.set_font("Sans", "B", taille)
        self.pdf.set_text_color(*(MARINE if niveau <= 2 else MARINE_DOUX))
        self.pdf.multi_cell(0, taille * 0.52, nettoyer(enlever_marquage_inline(texte)),
                            new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        if niveau == 1:
            self.pdf.set_draw_color(*MARINE)
            self.pdf.set_line_width(0.45)
            y = self.pdf.get_y() + 0.8
            self.pdf.line(self.pdf.l_margin, y, self.pdf.w - self.pdf.r_margin, y)
            self.pdf.ln(3.5)
        elif niveau == 2:
            self.pdf.set_draw_color(*TRAIT)
            self.pdf.set_line_width(0.22)
            y = self.pdf.get_y() + 0.5
            self.pdf.line(self.pdf.l_margin, y, self.pdf.w - self.pdf.r_margin, y)
            self.pdf.ln(2.6)
        else:
            self.pdf.ln(1.4)
        self.pdf.set_text_color(*ENCRE)

    def _appels_de_note(self, texte: str) -> tuple[str, list[tuple[str, str]]]:
        """Remplace les appels Markdown par des renvois PDF et retrouve leur texte.

        Args:
            texte: Paragraphe pouvant contenir des appels ``[^n]``.

        Returns:
            Le texte affichable et les notes, dans leur ordre d'apparition.
        """
        appels: list[tuple[str, str]] = []
        deja_vus: set[str] = set()

        def remplacer(trouve: re.Match[str]) -> str:
            identifiant = trouve.group(1)
            contenu = self.definitions_notes_de_bas_de_page.get(identifiant)
            if contenu is None:
                return trouve.group(0)
            if identifiant not in deja_vus:
                appels.append((identifiant, contenu))
                deja_vus.add(identifiant)
            # Ce marqueur non imprimable est ensuite rendu par ``ligne_riche``
            # comme un appel en exposant, sans confondre son numéro avec le
            # texte courant ni avec une référence de figure ou de tableau.
            return f"\uFFF0note:{identifiant}\uFFF1"

        return MOTIF_APPEL_NOTE.sub(remplacer, texte), appels

    def preparer_notes_de_bas_de_page(self, appels: list[tuple[str, str]]) -> None:
        """Réserve au pied de la page la zone des notes appelées par le bloc.

        Args:
            appels: Notes, dans l'ordre où elles ont été rencontrées dans le bloc.
        """
        self.pdf.reserver_notes_de_bas_de_page(appels)

    def paragraphe(self, texte: str, retrait: float = 0, destination: int | None = None) -> None:
        """Rend un paragraphe justifié à gauche avec retrait optionnel.

        Args:
            texte: Contenu du paragraphe Markdown.
            retrait: Décalage horizontal en millimètres depuis la marge gauche.
            destination: Ancre interne positionnée au début du paragraphe.
        """
        texte, appels = self._appels_de_note(texte)
        if destination is not None and self.pdf.get_y() > self.pdf.h - self.pdf.b_margin - 12:
            self.pdf.add_page()
        self.preparer_notes_de_bas_de_page(appels)
        if destination is not None:
            self.pdf.set_link(destination, page=self.pdf.page_no(), y=self.pdf.get_y())
        self.pdf.set_x(self.pdf.l_margin + retrait)
        self.ligne_riche(texte, 9.8, 4.9, retrait_continuation=retrait)
        self.pdf.ln(6.2)

    def puce(self, texte: str, niveau: int = 0, lien: int | None = None) -> None:
        """Rend un élément de liste à puces, cliquable lorsqu'il vise une ancre.

        Args:
            texte: Texte de l'item Markdown.
            niveau: Profondeur d'imbrication (0 ou 1).
            lien: Destination PDF interne, utile pour les entrées de sommaire.
        """
        texte, appels = self._appels_de_note(texte)
        self.preparer_notes_de_bas_de_page(appels)
        retrait = 4 + niveau * RETRAIT_SUSPENDU_LISTE
        x_marqueur = self.pdf.l_margin + retrait
        self.pdf.set_x(x_marqueur)
        self.pdf.set_font("Sans", "B", TAILLE_LISTE)
        self.pdf.set_text_color(*MARINE)
        self.pdf.write(INTERLIGNE_LISTE, "•" if niveau == 0 else "–", link=lien)
        # Un retrait suspendu fixe sépare le marqueur de son texte. Les retours
        # à la ligne et les changements de page conservent ce même alignement.
        retrait_continuation = retrait + RETRAIT_SUSPENDU_LISTE
        self.pdf.set_x(self.pdf.l_margin + retrait_continuation)
        self.ligne_riche(
            texte,
            TAILLE_LISTE,
            INTERLIGNE_LISTE,
            lien=lien,
            retrait_continuation=retrait_continuation,
        )
        self.pdf.ln(ESPACEMENT_LISTE)

    def reperes_automatiques(
        self,
        entrees: list[tuple[str, int, int]],
        numeros_pages: dict[int, str],
        titre_suite: str,
        est_sommaire: bool = False,
    ) -> None:
        """Rend une navigation propre avec points de conduite et pages cliquables.

        Cette mise en page est commune au sommaire, à la table des figures et à
        la table des tableaux. Chaque libellé et son numéro de page sont des
        liens internes, avec des points de conduite entre les deux, comme dans
        une publication académique.
        """
        tailles = {0: 8.25, 1: 7.55, 2: 6.65} if est_sommaire else {0: 8.0}
        interlignes = {0: 4.15, 1: 3.85, 2: 3.25} if est_sommaire else {0: 4.15}
        espacements = {0: 1.2, 1: 0.45, 2: 0.15} if est_sommaire else {0: 0.65}

        def titre_de_suite() -> None:
            self.pdf.set_font("Sans", "B", 9.2)
            self.pdf.set_text_color(*MARINE)
            self.pdf.cell(0, 5.0, titre_suite, new_x=XPos.LMARGIN, new_y=YPos.NEXT)
            self.pdf.set_draw_color(*TRAIT)
            self.pdf.set_line_width(0.2)
            y = self.pdf.get_y() + 0.35
            self.pdf.line(self.pdf.l_margin, y, self.pdf.w - self.pdf.r_margin, y)
            self.pdf.ln(2.0)

        for texte, niveau, lien in entrees:
            taille = tailles[niveau]
            interligne = interlignes[niveau]
            retrait = niveau * 5.5 if est_sommaire else 0.0
            police = "Sans" if est_sommaire else "Doc"
            style = "B" if est_sommaire and niveau == 0 else ""
            numero_page = numeros_pages.get(lien, "000")
            style_numero = "B" if est_sommaire and niveau == 0 else ""
            self.pdf.set_font("Sans", style_numero, taille)
            largeur_numero = self.pdf.get_string_width(numero_page)
            x_numero = self.pdf.w - self.pdf.r_margin - largeur_numero
            largeur_ligne = x_numero - (self.pdf.l_margin + retrait) - 4.0
            self.pdf.set_font(police, style, taille)
            mots = re.findall(r"\S+", nettoyer(texte))
            lignes: list[str] = []
            courante = ""
            for mot in mots:
                candidate = f"{courante} {mot}".strip()
                if courante and self.pdf.get_string_width(candidate) > largeur_ligne:
                    lignes.append(courante)
                    courante = mot
                else:
                    courante = candidate
            if courante:
                lignes.append(courante)
            hauteur = interligne * len(lignes) + espacements[niveau] + 1.2
            if self.pdf.will_page_break(hauteur):
                self.pdf.add_page()
                titre_de_suite()

            for position, ligne in enumerate(lignes):
                self.pdf.set_x(self.pdf.l_margin + retrait)
                self.pdf.set_font(police, style, taille)
                self.pdf.set_text_color(*(MARINE if est_sommaire and niveau == 0 else ENCRE))
                largeur_texte = self.pdf.get_string_width(ligne)
                self.pdf.cell(largeur_texte, interligne, ligne, link=lien)
                if position == len(lignes) - 1:
                    ecart = x_numero - self.pdf.get_x()
                    self.pdf.set_font("Doc", "", taille)
                    largeur_point = self.pdf.get_string_width(".")
                    repetitions = max(0, int(ecart / largeur_point))
                    if repetitions:
                        self.pdf.cell(
                            repetitions * largeur_point,
                            interligne,
                            "." * repetitions,
                            link=lien,
                        )
                    self.pdf.set_x(x_numero)
                    self.pdf.set_font("Sans", style_numero, taille)
                    self.pdf.set_text_color(*MARINE)
                    self.pdf.cell(largeur_numero, interligne, numero_page, link=lien)
                self.pdf.ln(interligne)
            self.pdf.ln(espacements[niveau])
        self.pdf.set_text_color(*ENCRE)

    def sommaire_automatique(
        self, entrees: list[tuple[str, int, int]], numeros_pages: dict[int, str]
    ) -> None:
        """Rend le sommaire hiérarchique et ses numéros de pages calculés."""
        self.reperes_automatiques(entrees, numeros_pages, "Sommaire — suite", est_sommaire=True)

    def table_figures_automatique(
        self, entrees: list[tuple[str, int, int]], numeros_pages: dict[int, str]
    ) -> None:
        """Rend la table des figures au format académique à points de conduite."""
        self.reperes_automatiques(entrees, numeros_pages, "Table des figures — suite")

    def table_tableaux_automatique(
        self, entrees: list[tuple[str, int, int]], numeros_pages: dict[int, str]
    ) -> None:
        """Rend la table des tableaux au format académique à points de conduite."""
        self.reperes_automatiques(entrees, numeros_pages, "Table des tableaux — suite")

    def table_annexes_automatique(
        self, entrees: list[tuple[str, int, int]], numeros_pages: dict[int, str]
    ) -> None:
        """Rend la table des annexes numérotée, paginée et cliquable."""
        self.reperes_automatiques(entrees, numeros_pages, "Table des annexes — suite")

    def numerotee(self, numero: int, texte: str) -> None:
        """Rend un élément de liste numérotée.

        Args:
            numero: Numéro d'ordre affiché.
            texte: Contenu de l'élément de liste.
        """
        texte, appels = self._appels_de_note(texte)
        self.preparer_notes_de_bas_de_page(appels)
        retrait = 4.0
        x_marqueur = self.pdf.l_margin + retrait
        self.pdf.set_x(x_marqueur)
        self.pdf.set_font("Sans", "B", TAILLE_LISTE)
        self.pdf.set_text_color(*MARINE)
        self.pdf.write(INTERLIGNE_LISTE, f"{numero}.")
        retrait_continuation = retrait + RETRAIT_SUSPENDU_LISTE
        self.pdf.set_x(self.pdf.l_margin + retrait_continuation)
        self.ligne_riche(
            texte,
            TAILLE_LISTE,
            INTERLIGNE_LISTE,
            retrait_continuation=retrait_continuation,
        )
        self.pdf.ln(ESPACEMENT_LISTE)

    def _colorer_code(
        self, lignes: list[str], langage: str
    ) -> list[list[tuple[str, tuple[int, int, int], bool]]]:
        """Découpe un bloc en fragments Pygments colorés, ligne par ligne."""
        options: dict[str, bool] = {"stripnl": False, "ensurenl": False}
        if langage.casefold() in {"php", "php3", "php4", "php5"}:
            # Les extraits Markdown n'ont généralement pas leur balise ``<?php``.
            options["startinline"] = True
        try:
            lexer = get_lexer_by_name(langage or "text", **options)
        except ValueError:
            lexer = TextLexer(**options)

        resultat: list[list[tuple[str, tuple[int, int, int], bool]]] = [[]]
        source = "\n".join(nettoyer(ligne).replace("\t", "    ") for ligne in lignes)
        for token, valeur in lex(source, lexer):
            couleur, gras = couleur_syntaxe(token)
            fragments = valeur.splitlines(keepends=True)
            for fragment in fragments:
                contenu = fragment.rstrip("\r\n")
                if contenu:
                    resultat[-1].append((contenu, couleur, gras))
                if fragment.endswith(("\n", "\r")):
                    resultat.append([])
        return resultat[:len(lignes)] or [[]]

    def _envelopper_code(
        self,
        fragments: list[tuple[str, tuple[int, int, int], bool]],
        largeur_max: float,
    ) -> list[list[tuple[str, tuple[int, int, int], bool]]]:
        """Enveloppe les fragments colorés sans dissocier leur style Pygments."""
        resultat: list[list[tuple[str, tuple[int, int, int], bool]]] = [[]]
        largeur_courante = 0.0

        def ajouter(contenu: str, couleur: tuple[int, int, int], gras: bool) -> None:
            if resultat[-1] and resultat[-1][-1][1:] == (couleur, gras):
                precedent, _, _ = resultat[-1][-1]
                resultat[-1][-1] = (precedent + contenu, couleur, gras)
            else:
                resultat[-1].append((contenu, couleur, gras))

        for contenu, couleur, gras in fragments:
            self.pdf.set_font("Mono", "B" if gras else "", 7.8)
            for caractere in contenu:
                largeur_caractere = self.pdf.get_string_width(caractere)
                if largeur_courante and largeur_courante + largeur_caractere > largeur_max:
                    resultat.append([])
                    largeur_courante = 0.0
                ajouter(caractere, couleur, gras)
                largeur_courante += largeur_caractere
        return resultat

    def code(self, lignes: list[str], langage: str = "text") -> None:
        """Rend un bloc de code coloré avec Pygments et des numéros de ligne.

        Chaque fragment de page reçoit un fond uniforme : aucun filet horizontal
        ne sépare les lignes. Les numéros restent associés à la ligne source,
        même si une ligne longue doit être enveloppée visuellement.

        Args:
            lignes: Lignes brutes du bloc de code Markdown.
            langage: Identifiant du lexer Pygments indiqué après ````` Markdown.
        """
        if not lignes:
            return
        self.pdf.ln(1.2)
        largeur = self.pdf.w - self.pdf.l_margin - self.r_margin_val
        hauteur_ligne = 4.1
        gouttiere = 7.2
        marge_verticale = 1.6
        marge_horizontale = 1.4
        largeur_code = largeur - gouttiere - 2 * marge_horizontale
        lignes_colorees = self._colorer_code(lignes, langage)
        lignes_visuelles: list[tuple[int | None, list[tuple[str, tuple[int, int, int], bool]]]] = []
        for numero, fragments in enumerate(lignes_colorees, start=1):
            for index, ligne in enumerate(self._envelopper_code(fragments, largeur_code)):
                lignes_visuelles.append((numero if index == 0 else None, ligne))

        index = 0
        marge_initiale = self.pdf.c_margin
        self.pdf.c_margin = 0
        try:
            while index < len(lignes_visuelles):
                bas_page = self.pdf.h - self.pdf.b_margin
                disponibles = int((bas_page - self.pdf.get_y() - 2 * marge_verticale) // hauteur_ligne)
                if disponibles < 1:
                    self.pdf.add_page()
                    continue
                compteur = min(disponibles, len(lignes_visuelles) - index)
                hauteur_bloc = compteur * hauteur_ligne + 2 * marge_verticale
                y_bloc = self.pdf.get_y()
                self.pdf.set_fill_color(*FOND_BLOC_CODE)
                self.pdf.set_draw_color(*BORDURE_BLOC_CODE)
                self.pdf.set_line_width(0.2)
                self.pdf.rect(self.pdf.l_margin, y_bloc, largeur, hauteur_bloc, style="DF")
                self.pdf.set_fill_color(*FOND_GOUTTIERE_CODE)
                self.pdf.rect(self.pdf.l_margin, y_bloc, gouttiere, hauteur_bloc, style="F")
                self.pdf.set_draw_color(*BORDURE_BLOC_CODE)
                self.pdf.line(
                    self.pdf.l_margin + gouttiere,
                    y_bloc,
                    self.pdf.l_margin + gouttiere,
                    y_bloc + hauteur_bloc,
                )

                for position in range(compteur):
                    numero, fragments = lignes_visuelles[index + position]
                    y_ligne = y_bloc + marge_verticale + position * hauteur_ligne
                    if numero is not None:
                        self.pdf.set_xy(self.pdf.l_margin + 0.3, y_ligne)
                        self.pdf.set_font("Sans", "", 6.6)
                        self.pdf.set_text_color(*ENCRE_DOUCE)
                        self.pdf.cell(gouttiere - 0.6, hauteur_ligne, str(numero), align="C")
                    self.pdf.set_xy(self.pdf.l_margin + gouttiere + marge_horizontale, y_ligne)
                    for contenu, couleur, gras in fragments:
                        self.pdf.set_font("Mono", "B" if gras else "", 7.8)
                        self.pdf.set_text_color(*couleur)
                        self.pdf.write(hauteur_ligne, contenu)

                self.pdf.set_xy(self.pdf.l_margin, y_bloc + hauteur_bloc)
                index += compteur
        finally:
            self.pdf.c_margin = marge_initiale
        self.pdf.ln(2.6)
        self.pdf.set_font("Doc", "", 9.8)
        self.pdf.set_text_color(*ENCRE)

    @property
    def r_margin_val(self) -> float:
        """Retourne la marge droite courante du document PDF en millimètres."""
        return self.pdf.r_margin

    def citation(self, lignes: list[str]) -> None:
        """Rend un bloc de citation encadré sur fond clair avec barre latérale.

        Args:
            lignes: Lignes composant la citation.
        """
        if not lignes:
            return
        largeur = self.pdf.w - self.pdf.l_margin - self.pdf.r_margin
        texte_complet = "\n".join(nettoyer(enlever_marquage_inline(l)) for l in lignes if l.strip())
        if not texte_complet:
            return
        lignes_wrap: list[str] = []
        for bloc in texte_complet.split("\n"):
            lignes_wrap.extend(textwrap.wrap(bloc, width=90) or [""])
        hauteur_ligne = 4.6
        hauteur_totale = len(lignes_wrap) * hauteur_ligne + 3.2
        if self.pdf.get_y() + hauteur_totale > self.pdf.h - self.pdf.b_margin:
            self.pdf.add_page()
        y = self.pdf.get_y()
        self.pdf.set_fill_color(*FOND_CODE)
        self.pdf.set_draw_color(*TRAIT)
        self.pdf.set_line_width(0.2)
        self.pdf.rect(self.pdf.l_margin, y, largeur, hauteur_totale, style="DF")
        self.pdf.set_fill_color(*MARINE)
        self.pdf.rect(self.pdf.l_margin, y, 1.1, hauteur_totale, style="F")
        self.pdf.set_font("Doc", "", 9.1)
        self.pdf.set_text_color(*ENCRE)
        for idx, ligne in enumerate(lignes_wrap):
            self.pdf.set_xy(self.pdf.l_margin + 3.8, y + 1.6 + idx * hauteur_ligne)
            self.pdf.cell(largeur - 5.5, hauteur_ligne, ligne)
        self.pdf.set_xy(self.pdf.l_margin, y + hauteur_totale + 2.2)

    def tableau(self, lignes: list[list[str]]) -> None:
        """Rend un tableau Markdown avec largeurs proportionnelles et filets booktabs.

        Args:
            lignes: Lignes découpées du tableau (en-tête, séparateur, données).
        """
        if len(lignes) < 2:
            return
        entetes_bruts = lignes[0]
        corps_bruts = lignes[2:]
        entetes = [nettoyer(enlever_marquage_inline(c)).strip() for c in entetes_bruts]
        corps = [[nettoyer(enlever_marquage_inline(c)).strip() for c in ligne] for ligne in corps_bruts]
        colonnes = len(entetes)
        largeur = self.pdf.w - self.pdf.l_margin - self.pdf.r_margin

        poids = []
        for index in range(colonnes):
            longueur = max([len(entetes[index])] + [len(l[index]) if index < len(l) else 0 for l in corps])
            poids.append(max(7, min(longueur, 45)))
        total = sum(poids)
        reserve_cellule = 2.6 + 2 * self.pdf.c_margin + 0.1
        minimums: list[float] = []
        for index in range(colonnes):
            largeur_mot = 0.0
            contenus = [(entetes[index], True)] + [(ligne[index], False) for ligne in corps if index < len(ligne)]
            for contenu, est_entete in contenus:
                self.pdf.set_font("Sans", "B" if est_entete else "", 7.4 if est_entete else 7.8)
                for mot in re.findall(r"[A-Za-zÀ-ÖØ-öø-ÿ0-9]+", contenu):
                    largeur_mot = max(largeur_mot, self.pdf.get_string_width(mot))
            minimums.append(max(7.0, largeur_mot + reserve_cellule))
        if sum(minimums) < largeur:
            reste = largeur - sum(minimums)
            largeurs = [minimums[index] + reste * poids[index] / total for index in range(colonnes)]
        else:
            largeurs = [largeur * p / total for p in poids]

        def envelopper_cellule(valeur: str, largeur_case: float, est_entete: bool) -> list[str]:
            """Découpe une cellule selon la largeur réelle de la police FPDF.

            Le calcul par nombre de caractères est insuffisant pour les en-têtes
            gras : « MongoDB » est bien plus large que « SQLite ». La mesure
            typographique évite donc tout chevauchement entre colonnes.
            """
            taille = 7.4 if est_entete else 7.8
            self.pdf.set_font("Sans", "B" if est_entete else "", taille)
            disponible = largeur_case - reserve_cellule
            resultat: list[str] = []
            courante = ""

            def ajouter_mot(mot: str) -> None:
                """Ajoute un mot, en le fractionnant seulement s'il dépasse sa case."""
                nonlocal courante
                if self.pdf.get_string_width(mot) <= disponible:
                    courante = mot
                    return
                fragment = ""
                for caractere in mot:
                    if fragment and self.pdf.get_string_width(fragment + caractere) > disponible:
                        resultat.append(fragment)
                        fragment = caractere
                    else:
                        fragment += caractere
                courante = fragment

            for mot in re.findall(r"\S+", valeur):
                if not courante:
                    ajouter_mot(mot)
                    continue
                candidate = f"{courante} {mot}"
                if self.pdf.get_string_width(candidate) <= disponible:
                    courante = candidate
                    continue
                resultat.append(courante)
                ajouter_mot(mot)
            if courante:
                resultat.append(courante)
            return resultat or [""]

        def preparer_ligne(
            valeurs: list[str], sources: list[str], est_entete: bool
        ) -> tuple[list[list[str]], list[int | str | None], float]:
            """Calcule les lignes visuelles, liens et hauteur d'une ligne de tableau."""
            hauteurs = [
                envelopper_cellule(valeur, largeurs[index], est_entete)
                for index, valeur in enumerate(valeurs)
            ]
            destinations = [lien_reference(source, self.ancres) for source in sources]
            hauteur = max(len(cellule) for cellule in hauteurs) * 3.95 + 2.2
            return hauteurs, destinations, hauteur

        def tracer_ligne(
            hauteurs: list[list[str]], destinations: list[int | str | None], hauteur: float,
            est_entete: bool, pair: bool,
        ) -> None:
            """Trace une ligne préparée sans déclencher de saut de page implicite."""
            hauteur_ligne = 3.95
            y = self.pdf.get_y()
            x = self.pdf.l_margin
            fond = FOND_ENTETE if est_entete else (FOND_CODE if pair else None)
            if fond:
                self.pdf.set_fill_color(*fond)
                self.pdf.rect(self.pdf.l_margin, y, largeur, hauteur, style="F")
            # Filets booktabs (horizontaux uniquement)
            if est_entete:
                self.pdf.set_draw_color(*MARINE)
                self.pdf.set_line_width(0.45)
                self.pdf.line(self.pdf.l_margin, y, self.pdf.l_margin + largeur, y)
                self.pdf.set_line_width(0.32)
                self.pdf.line(self.pdf.l_margin, y + hauteur, self.pdf.l_margin + largeur, y + hauteur)
            else:
                self.pdf.set_draw_color(*TRAIT_FIN)
                self.pdf.set_line_width(0.18)
                self.pdf.line(self.pdf.l_margin, y + hauteur, self.pdf.l_margin + largeur, y + hauteur)

            for index, contenu in enumerate(hauteurs):
                self.pdf.set_font("Sans", "B" if est_entete else "", 7.4 if est_entete else 7.8)
                self.pdf.set_text_color(*(MARINE if est_entete else ENCRE))
                for numero, ligne in enumerate(contenu):
                    self.pdf.set_xy(x + 1.4, y + 1.1 + numero * hauteur_ligne)
                    self.pdf.cell(largeurs[index] - 2.6, hauteur_ligne, ligne, link=destinations[index])
                x += largeurs[index]
            self.pdf.set_xy(self.pdf.l_margin, y + hauteur)
            self.pdf.set_text_color(*ENCRE)

        entete_prepare = preparer_ligne(entetes, entetes_bruts, True)
        bas_page = self.pdf.h - self.pdf.b_margin
        premier_corps_prepare = None
        if corps:
            valeurs = (corps[0] + [""] * colonnes)[:colonnes]
            sources = (corps_bruts[0] + [""] * colonnes)[:colonnes]
            premier_corps_prepare = preparer_ligne(valeurs, sources, False)

        # Un en-tête ne doit jamais finir seul en bas de page : dans ce cas,
        # il est déplacé avec sa première ligne de données sur la page suivante.
        espace_initial = entete_prepare[2] + (premier_corps_prepare[2] if premier_corps_prepare else 0)
        if self.pdf.get_y() + espace_initial > bas_page:
            self.pdf.add_page()
        tracer_ligne(*entete_prepare, True, False)

        for index, ligne in enumerate(corps):
            if index == 0 and premier_corps_prepare is not None:
                corps_prepare = premier_corps_prepare
            else:
                valeurs = (ligne + [""] * colonnes)[:colonnes]
                sources = (corps_bruts[index] + [""] * colonnes)[:colonnes]
                corps_prepare = preparer_ligne(valeurs, sources, False)
            if self.pdf.get_y() + corps_prepare[2] > bas_page:
                self.pdf.add_page()
                tracer_ligne(*entete_prepare, True, False)
            tracer_ligne(*corps_prepare, False, bool(index % 2))
        # Filet bas booktabs
        y_fin = self.pdf.get_y()
        self.pdf.set_draw_color(*MARINE)
        self.pdf.set_line_width(0.45)
        self.pdf.line(self.pdf.l_margin, y_fin, self.pdf.l_margin + largeur, y_fin)
        self.pdf.ln(3.2)

    def image(self, chemin: str, legende: str, destination: int | None = None) -> None:
        """Insère une image centrée, sa légende et son ancre de navigation.

        Args:
            chemin: Chemin relatif vers le fichier image.
            legende: Texte de légende affiché sous la figure.
            destination: Ancre interne atteinte depuis la table des figures.
        """
        cible = resoudre_image_locale(self.source, chemin)
        if cible is None:
            self.pdf.set_font("Doc", "I", 8.5)
            self.pdf.set_text_color(*ENCRE_DOUCE)
            self.pdf.multi_cell(0, 4.5, f"[figure absente : {chemin}]", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
            return
        largeur = self.pdf.w - self.pdf.l_margin - self.pdf.r_margin
        if self.pdf.get_y() > self.pdf.h - self.pdf.b_margin - 55:
            self.pdf.add_page()
        if destination is not None:
            self.pdf.set_link(destination, page=self.pdf.page_no(), y=self.pdf.get_y())
        try:
            self.pdf.image(str(cible), w=min(largeur, 165), x=self.pdf.l_margin)
        except Exception as erreur:
            print(f"  ⚠ image ignorée ({cible.name}) : {erreur}", file=sys.stderr)
            return
        self.pdf.ln(2)
        if legende:
            self.pdf.set_font("Sans", "", 8.2)
            self.pdf.set_text_color(*ENCRE_DOUCE)
            self.pdf.multi_cell(0, 4.2, f"Figure — {nettoyer(legende)}", align="C",
                                new_x=XPos.LMARGIN, new_y=YPos.NEXT)
            self.pdf.set_text_color(*ENCRE)
        self.pdf.ln(3)


def convertir(
    source: Path,
    sortie: Path,
    titre: str | None = None,
    numeros_navigation: dict[int, str] | None = None,
) -> int:
    """Convertit un document Markdown en PDF A4 structuré.

    Le rapport MiniShop est composé deux fois : la première composition localise
    chaque titre, figure et tableau ; la seconde injecte leurs numéros de page
    réels dans les navigations. Leur géométrie reste identique entre les deux
    passages, ce qui rend les numéros et liens stables au moment du rendu.

    Args:
        source: Chemin du fichier Markdown source.
        sortie: Chemin du PDF à créer.
        titre: Titre courant optionnel remplaçant le premier H1.
        numeros_navigation: Pagination calculée au premier passage, interne.

    Returns:
        Nombre total de pages générées.
    """
    markdown = source.read_text(encoding="utf-8")
    premier_titre = re.search(r"^#\s+(.+)$", markdown, flags=re.M)
    titre_document = titre or (premier_titre.group(1).strip() if premier_titre else source.stem)
    lignes, notes_de_bas_de_page = extraire_notes_de_bas_de_page(markdown.splitlines())
    pdf = Document(titre_document)
    pdf.add_page()
    est_rapport_minishop = source.name == "27-rapport-universitaire-projet-minishop.md"
    navigation_automatique = navigation_automatique_active(lignes)
    if est_rapport_minishop:
        fiche = donnees_couverture(markdown, titre_document)
        pdf.couverture_rapport(
            fiche["titre"], fiche["auteurs"], fiche["encadrant"], fiche["formation"], fiche["annee"]
        )
    else:
        pdf.cartouche_initial()
    ancres = construire_ancres(lignes, pdf)
    entrees_sommaire = (
        entrees_sommaire_automatique(lignes, ancres) if navigation_automatique else []
    )
    entrees_figures = (
        entrees_reperes_automatiques(lignes, ancres, "Figure") if navigation_automatique else []
    )
    entrees_tableaux = (
        entrees_reperes_automatiques(lignes, ancres, "Tableau") if navigation_automatique else []
    )
    entrees_annexes = (
        entrees_annexes_automatiques(lignes, ancres) if navigation_automatique else []
    )
    redacteur = Redacteur(pdf, source, ancres, notes_de_bas_de_page)

    index = 0
    if est_rapport_minishop:
        debut_rapport = next(
            (position for position, ligne in enumerate(lignes) if ligne.strip() == "## Remerciements"),
            None,
        )
        if debut_rapport is not None:
            index = debut_rapport
            pdf.add_page()
    dans_code = False
    code: list[str] = []
    langage_code = "text"
    table: list[list[str]] = []
    citation: list[str] = []
    numero = 0
    dans_sommaire = False
    dans_table_des_figures = False
    dans_table_des_tableaux = False
    dans_table_des_annexes = False
    numero_figure = 0

    def vider_table() -> None:
        """Écrit le tableau accumulé puis vide le tampon."""
        nonlocal table
        if table:
            redacteur.tableau(table)
            table = []

    def vider_citation() -> None:
        """Écrit la citation accumulée puis vide le tampon."""
        nonlocal citation
        if citation:
            redacteur.citation(citation)
            citation = []

    def prochaine_section_est(debut: int, titre: str) -> bool:
        """Indique si le prochain bloc significatif ouvre le titre Markdown attendu."""
        for ligne in lignes[debut:]:
            if ligne.strip():
                titre_suivant = re.sub(r"^#{1,4}\s+", "", ligne.strip())
                return normaliser_titre(titre_suivant) == titre
        return False

    while index < len(lignes):
        brute = lignes[index].rstrip()

        if brute.startswith("```"):
            vider_table(); vider_citation()
            if dans_code:
                redacteur.code(code, langage_code)
                code = []
                dans_code = False
            else:
                indication = brute[3:].strip().split(maxsplit=1)
                # Les blocs Markdown sans langage (``` seul) sont valides :
                # les rendre comme texte plutôt que provoquer un IndexError.
                langage_code = indication[0].lstrip(".") if indication else "text"
                dans_code = True
            index += 1
            continue
        if dans_code:
            code.append(brute)
            index += 1
            continue

        if brute.startswith("|") and brute.rstrip().endswith("|"):
            vider_citation()
            table.append([c for c in brute.strip().strip("|").split("|")])
            index += 1
            continue
        vider_table()

        if brute.startswith(">"):
            citation.append(brute.lstrip("> ").strip())
            index += 1
            continue
        vider_citation()

        if re.match(
            r"^\s*<!--\s*(?:logos|row-images|layout)\s*:\s*.+?\s*-->\s*$",
            brute,
        ) or MARQUEUR_NAVIGATION_AUTOMATIQUE.match(brute):
            index += 1
            continue

        if re.match(r"^\s*(\\newpage|<!--\s*pagebreak\s*-->)\s*$", brute):
            if prochaine_section_est(index + 1, "introduction générale"):
                pdf.preparer_premiere_page_corps()
            elif prochaine_section_est(index + 1, "bibliographie et sitographie"):
                pdf.preparer_premiere_page_posttexte()
            pdf.add_page()
            index += 1
            numero = 0
            continue

        if re.match(r"^\s*(---|\*\*\*)\s*$", brute):
            pdf.ln(2)
            pdf.set_draw_color(*TRAIT)
            pdf.set_line_width(0.25)
            y = pdf.get_y()
            pdf.line(pdf.l_margin, y, pdf.w - pdf.r_margin, y)
            pdf.ln(3.5)
            index += 1
            continue

        trouve = re.match(r"^(#{1,4})\s+(.*)$", brute)
        if trouve:
            niveau_titre = len(trouve.group(1))
            texte_titre = trouve.group(2)
            titre_normalise = normaliser_titre(texte_titre)
            if titre_normalise == "introduction générale" and pdf.premiere_page_corps is None:
                pdf.preparer_premiere_page_corps()
                pdf.add_page()
            elif titre_normalise == "bibliographie et sitographie" and pdf.premiere_page_posttexte is None:
                pdf.preparer_premiere_page_posttexte()
                pdf.add_page()
            elif titre_normalise == "quatrième de couverture" and pdf.page_quatrieme_couverture is None:
                # Ce titre sert de repère de structure dans le Markdown ; la quatrième
                # affiche directement le résumé, sans imprimer ce libellé interne.
                pdf.preparer_quatrieme_couverture()
                pdf.add_page()
                index += 1
                numero = 0
                continue
            if niveau_titre == 2:
                cle_titre = normaliser_titre(texte_titre)
                dans_sommaire = cle_titre == "sommaire"
                dans_table_des_figures = cle_titre == "table des figures"
                dans_table_des_tableaux = cle_titre == "table des tableaux"
                dans_table_des_annexes = cle_titre == "table des annexes"
            redacteur.titre(
                texte_titre,
                niveau_titre,
                lien=ancres.get(normaliser_titre(texte_titre)),
            )
            if navigation_automatique and titre_normalise == "sommaire":
                redacteur.sommaire_automatique(entrees_sommaire, numeros_navigation or {})
            elif navigation_automatique and titre_normalise == "table des figures":
                redacteur.table_figures_automatique(entrees_figures, numeros_navigation or {})
            elif navigation_automatique and titre_normalise == "table des tableaux":
                redacteur.table_tableaux_automatique(entrees_tableaux, numeros_navigation or {})
            elif navigation_automatique and titre_normalise == "table des annexes":
                redacteur.table_annexes_automatique(entrees_annexes, numeros_navigation or {})
            index += 1
            numero = 0
            continue

        trouve_image = re.match(r'^\s*!\[([^\]]*)\]\(([^)\s]+)[^)]*\)\s*$', brute)
        if trouve_image:
            numero_figure += 1
            redacteur.image(
                trouve_image.group(2),
                trouve_image.group(1),
                destination=ancres.get(f"figure {numero_figure}"),
            )
            index += 1
            continue

        trouve = re.match(r"^(\s*)[-*+]\s+(.*)$", brute)
        if trouve:
            texte_puce = trouve.group(2)
            if dans_sommaire:
                lien = lien_sommaire(texte_puce, ancres)
            elif dans_table_des_figures:
                lien = lien_figure(texte_puce, ancres)
            elif dans_table_des_tableaux:
                lien = lien_tableau(texte_puce, ancres)
            elif dans_table_des_annexes:
                lien = lien_reference(texte_puce, ancres)
            else:
                lien = None
            redacteur.puce(texte_puce, 1 if len(trouve.group(1)) >= 2 else 0, lien=lien)
            index += 1
            numero = 0
            continue

        trouve = re.match(r"^\s*\d+[.)]\s+(.*)$", brute)
        if trouve:
            numero += 1
            redacteur.numerotee(numero, trouve.group(1))
            index += 1
            continue

        if not brute.strip():
            pdf.ln(1.4)
            index += 1
            numero = 0
            continue

        paragraphe = [brute.strip()]
        suivant = index + 1
        while suivant < len(lignes):
            candidat = lignes[suivant].rstrip()
            if (not candidat.strip() or candidat.startswith("#") or candidat.startswith("```")
                    or candidat.startswith("|") or candidat.startswith(">")
                    or re.match(r"^\s*[-*+]\s+", candidat) or re.match(r"^\s*\d+[.)]\s+", candidat)
                    or re.match(r"^\s*(---|\*\*\*)\s*$", candidat)
                    or re.match(r'^\s*!\[', candidat)):
                break
            paragraphe.append(candidat.strip())
            suivant += 1
        texte_paragraphe = " ".join(paragraphe)
        tableau_trouve = re.match(r"^\*Tableau\s+(\d+[a-z]?)\s+[—-]", texte_paragraphe, re.IGNORECASE)
        destination = ancres.get(f"tableau {tableau_trouve.group(1)}") if tableau_trouve else None
        redacteur.paragraphe(texte_paragraphe, destination=destination)
        index = suivant
        numero = 0

    vider_table()
    vider_citation()
    if code:
        redacteur.code(code, langage_code)

    if navigation_automatique and numeros_navigation is None:
        pagination_navigation: dict[int, str] = {}
        for _, _, lien in entrees_sommaire + entrees_figures + entrees_tableaux + entrees_annexes:
            destination = pdf.links.get(lien)
            numero_physique = getattr(destination, "page_number", None)
            if numero_physique is not None:
                pagination_navigation[lien] = pdf.numero_page_pour(numero_physique)
        # Le premier passage ne produit aucun fichier : il ne sert qu'à relever
        # les positions réellement composées avant d'écrire la version finale.
        return convertir(source, sortie, titre, pagination_navigation)

    sortie.parent.mkdir(parents=True, exist_ok=True)
    pdf.output(str(sortie))
    return pdf.page_no()


def main(argv: list[str] | None = None) -> int:
    """Point d'entrée CLI pour la conversion Markdown vers PDF A4.

    Args:
        argv: Arguments de ligne de commande optionnels.

    Returns:
        Code de sortie 0 en cas de succès, 2 en cas d'argument invalide ou absent.
    """
    analyseur = argparse.ArgumentParser(description="Markdown → PDF académique (SAÉ 302 — MiniShop).")
    analyseur.add_argument("sources", nargs="+", type=Path, help="Fichier(s) Markdown source(s)")
    analyseur.add_argument("--out", type=Path, help="Chemin du PDF cible (pour un seul fichier)")
    analyseur.add_argument("--livrable", action="store_true",
                           help="Écrit directement dans livrables/pdf/<nom>.pdf")
    analyseur.add_argument("--titre", help="Titre courant personnalisé")
    arguments = analyseur.parse_args(argv)

    if arguments.out and len(arguments.sources) > 1:
        print("✘ --out ne s'utilise qu'avec un seul fichier source", file=sys.stderr)
        return 2

    for entree in arguments.sources:
        source = entree if entree.is_absolute() else Path.cwd() / entree
        if not source.is_file():
            print(f"✘ source introuvable : {source}", file=sys.stderr)
            return 2
        if arguments.livrable:
            sortie = RACINE / "livrables" / "pdf" / f"{source.stem}.pdf"
        elif arguments.out:
            sortie = arguments.out if arguments.out.is_absolute() else Path.cwd() / arguments.out
        else:
            sortie = source.with_suffix(".pdf")

        pages = convertir(source, sortie, arguments.titre)
        print(f"✓ {sortie}  ({pages} pages, {sortie.stat().st_size // 1024} Ko)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
