#!/usr/bin/env python3
"""Génère le rapport MiniShop SAÉ 302 avec WeasyPrint depuis son Markdown.

Usage depuis n'importe quel répertoire :

    python3 scripts/generer_rapport_weasyprint.py
    python3 scripts/generer_rapport_weasyprint.py --html-preview

Le rendu PDF est écrit dans ``livrables/pdf/`` et la prévisualisation HTML
paginée dans ``livrables/html/``. WeasyPrint requiert les bibliothèques Pango,
Cairo et GDK-Pixbuf du système, en plus des paquets Python de
``requirements-docs.txt``.
"""
from __future__ import annotations

import argparse
import html
import re
from pathlib import Path
from typing import Final

try:
    import markdown
except ImportError as exc:  # pragma: no cover - dépendance d'outillage
    raise SystemExit("Le module markdown est requis : pip install -r requirements-docs.txt") from exc

ROOT: Final = Path(__file__).resolve().parent.parent
SOURCE: Final = ROOT / "docs" / "27-rapport-universitaire-projet-minishop.md"
OUTPUT: Final = ROOT / "livrables" / "pdf" / "27-rapport-universitaire-projet-minishop.pdf"
HTML_PREVIEW: Final = ROOT / "livrables" / "html" / "27-rapport-universitaire-projet-minishop.html"

MARKDOWN_EXTENSIONS: Final = ["tables", "fenced_code", "toc", "attr_list", "sane_lists"]
MARKDOWN_EXTENSION_CONFIGS: Final = {
    "toc": {"title": "", "toc_depth": "1-4", "permalink": False},
}
# Le Markdown source contient déjà ces pages frontales pour les convertisseurs
# historiques. Elles sont remplacées ici par un sommaire et une liste de figures
# avec numéros de pages calculés par WeasyPrint.
FRONT_MATTER_TO_REPLACE: Final = {
    "Sommaire", "Table des figures", "Table des tableaux", "Table des annexes",
}
TABLE_CAPTION: Final = re.compile(r"^\*Tableau\s+(\d+)\s+[—-]")
FIGURE_CAPTION: Final = re.compile(r"^\*Figure\s+(\d+)\s+[—-]")
FOOTNOTE_CALL: Final = re.compile(r"\[\^([A-Za-z0-9_-]+)\]")
FOOTNOTE_DEFINITION: Final = re.compile(r"^\s*\[\^([A-Za-z0-9_-]+)\]:\s*(.+?)\s*$")


def anchor_for_number(number: str) -> str:
    """Retourne l'identifiant stable d'un titre numéroté."""
    return "ref-" + number.replace(".", "-")


def link_cross_references(line: str) -> str:
    """Lie les références de chapitres, sections, tableaux et annexes hors code."""
    if TABLE_CAPTION.match(line.strip()) or FIGURE_CAPTION.match(line.strip()):
        return line
    if re.search(r"\bchapitres?\s+", line, flags=re.IGNORECASE):
        line = re.sub(r"`(\d+(?:\.\d+)*)`", r"\1", line)
    pieces = re.split(r"(`[^`]*`)", line)
    for index in range(0, len(pieces), 2):
        text = pieces[index]

        def reference(number: str) -> str:
            return f"[{number}](#{anchor_for_number(number)})"

        def chapter_sequence(match: re.Match[str]) -> str:
            numbers = re.sub(r"\d+(?:\.\d+)*", lambda item: reference(item.group(0)), match.group(2))
            return f"{match.group(1)} {numbers}"

        text = re.sub(
            r"\b(chapitres?)\s+(\d+(?:\.\d+)*(?:\s*(?:,|et|à|–|-)\s*\d+(?:\.\d+)*)*)",
            chapter_sequence,
            text,
            flags=re.IGNORECASE,
        )
        text = re.sub(
            r"\b(section|sections)\s+(\d+(?:\.\d+)*)",
            lambda match: f"{match.group(1)} {reference(match.group(2))}",
            text,
            flags=re.IGNORECASE,
        )
        text = re.sub(
            r"\b(annexe|annexes)\s+([A-Z])\b",
            lambda match: f"{match.group(1)} [{match.group(2)}](#annexe-{match.group(2).upper()})",
            text,
            flags=re.IGNORECASE,
        )
        text = re.sub(
            r"\b(tableau)\s+(\d+)\b",
            lambda match: f"[{match.group(1)} {match.group(2)}](#table-{match.group(2)})",
            text,
            flags=re.IGNORECASE,
        )
        text = re.sub(
            r"\b(figure)\s+(\d+)\b",
            lambda match: f"[{match.group(1)} {match.group(2)}](#figure-{match.group(2)})",
            text,
            flags=re.IGNORECASE,
        )
        pieces[index] = text
    return "".join(pieces)


def heading_with_anchor(line: str) -> str:
    """Ajoute un attribut Markdown stable aux sections numérotées et annexes."""
    match = re.match(r"^(#{1,6})\s+(.+?)\s*$", line)
    if not match:
        return line
    marks, title = match.groups()
    chapter = re.match(r"^Chapitre\s+(\d+)\b", title, flags=re.IGNORECASE)
    if chapter:
        return f"{marks} {title} {{#{anchor_for_number(chapter.group(1))}}}"
    # Les sous-sections structurantes commencent par au moins deux niveaux
    # (``1.2`` ou ``1.2.3``). Les titres de listes numérotées placés en h4
    # (``1. Dépendances…``) ne doivent pas réutiliser l’ancre du chapitre 1.
    number = re.match(r"^(\d+\.\d+(?:\.\d+)*)\b", title)
    if number:
        return f"{marks} {title} {{#{anchor_for_number(number.group(1))}}}"
    appendix = re.match(r"^Annexe\s+([A-Z])\b", title, re.IGNORECASE)
    if appendix:
        return f"{marks} {title} {{#annexe-{appendix.group(1).upper()}}}"
    return line


def process_figures(lines: list[str]) -> tuple[list[str], list[tuple[str, str]]]:
    """Transforme une image Markdown suivie de sa légende en figure sémantique."""
    output: list[str] = []
    entries: list[tuple[str, str]] = []
    cursor = 0
    figure_index = 0
    image_pattern = re.compile(r"^!\[([^\]]*)\]\(([^)]+)\)\s*$")

    while cursor < len(lines):
        image_match = image_pattern.match(lines[cursor].strip())
        if not image_match:
            output.append(lines[cursor])
            cursor += 1
            continue

        alt, target = image_match.groups()
        figure_index += 1
        figure_id = f"figure-{figure_index}"
        caption = alt
        if cursor + 1 < len(lines):
            possible_caption = lines[cursor + 1].strip()
            if possible_caption.startswith("*") and possible_caption.endswith("*"):
                caption = possible_caption.strip("*").strip()
                cursor += 1

        output.extend([
            "",
            f'<figure id="{figure_id}"><img src="{html.escape(target, quote=True)}" '
            f'alt="{html.escape(alt, quote=True)}">',
            f"<figcaption>{html.escape(caption)}</figcaption></figure>",
            "",
        ])
        entries.append((figure_id, caption))
        cursor += 1
    return output, entries


def collect_table_entries(lines: list[str]) -> list[tuple[str, str]]:
    """Collecte les légendes numérotées qui alimentent la table des tableaux."""
    entries: list[tuple[str, str]] = []
    for line in lines:
        match = TABLE_CAPTION.match(line.strip())
        if not match:
            continue
        caption = line.strip().strip("*").strip()
        entries.append((match.group(1), caption))
    return entries


def collect_appendix_entries(lines: list[str]) -> list[tuple[str, str]]:
    """Collecte les annexes titrées pour la table des annexes automatique."""
    entries: list[tuple[str, str]] = []
    pattern = re.compile(r"^#{3,4}\s+(Annexe\s+([A-Z])\s+[—-]\s+.+?)\s*$", re.IGNORECASE)
    for line in lines:
        match = pattern.match(line.rstrip())
        if not match:
            continue
        title, letter = match.groups()
        entries.append((f"annexe-{letter.upper()}", title))
    return entries


def anchor_tables_in_html(body_html: str) -> str:
    """Place une cible HTML stable sur chaque légende de tableau rendue."""
    return re.sub(
        r"<p><em>(Tableau\s+(\d+)\s+[—-].*?)</em></p>",
        lambda match: f'<p id="table-{match.group(2)}"><em>{match.group(1)}</em></p>',
        body_html,
    )


def extract_report_body(
    source: str,
) -> tuple[str, list[tuple[str, str]], list[tuple[str, str]], list[tuple[str, str]], dict[str, str]]:
    """Prépare le corps et collecte figures, tableaux, annexes et notes."""
    notes: dict[str, str] = {}
    lignes_sans_definitions: list[str] = []
    for line in source.splitlines():
        definition = FOOTNOTE_DEFINITION.match(line)
        if definition:
            notes[definition.group(1)] = definition.group(2)
        else:
            lignes_sans_definitions.append(line)
    lines = lignes_sans_definitions
    start = next((index for index, line in enumerate(lines) if line.strip() == "## Remerciements"), 0)
    end = next((index for index in range(start, len(lines)) if lines[index].strip() == "## Fin du rapport"), len(lines))
    body_lines = lines[start:end]

    transformed: list[str] = []
    in_fence = False
    skip_front_matter = False
    for line in body_lines:
        stripped = line.strip()
        if stripped.startswith("```"):
            in_fence = not in_fence
            transformed.append(line)
            continue
        if in_fence:
            transformed.append(line)
            continue

        heading = re.match(r"^##\s+(.+?)\s*$", line)
        if heading:
            skip_front_matter = heading.group(1) in FRONT_MATTER_TO_REPLACE
        if skip_front_matter:
            continue
        if stripped == r"\newpage":
            transformed.extend(["", '<div class="page-break"></div>', ""])
            continue

        line = heading_with_anchor(line)
        line = link_cross_references(line)
        transformed.append(line)

    tables = collect_table_entries(transformed)
    appendices = collect_appendix_entries(body_lines)
    transformed, figures = process_figures(transformed)
    return "\n".join(transformed), figures, tables, appendices, notes


def inline_markdown_to_html(texte: str) -> str:
    """Convertit le marquage inline autorisé dans une note en HTML sûr.

    Les notes sont stockées dans le Markdown source, mais ne doivent pas laisser
    apparaître leurs astérisques ou leurs accents graves dans la version HTML.
    L’échappement est réalisé avant le remplacement des balises contrôlées.
    """
    contenu = html.escape(texte)
    contenu = re.sub(r"`([^`]+)`", r"<code>\1</code>", contenu)
    contenu = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", contenu)
    return re.sub(r"(?<![\w*])\*([^*\n]+)\*(?![\w*])", r"<em>\1</em>", contenu)


def render_footnotes(notes: dict[str, str], appels: list[tuple[str, str, str]]) -> str:
    """Construit les notes rendues juste après le paragraphe de leur appel."""
    rendered: list[str] = []
    for identifiant, identifiant_appel, identifiant_note in appels:
        reference = notes[identifiant]
        rendered.append(
            f'<aside class="footnote" id="{identifiant_note}">'
            f'<a class="footnote-back" href="#{identifiant_appel}">'
            f'Note {html.escape(identifiant)} —</a> {inline_markdown_to_html(reference)}</aside>'
        )
    return "".join(rendered)


def insert_footnotes(body_html: str, notes: dict[str, str]) -> str:
    """Transforme les appels Markdown et insère chaque source après son paragraphe.

    Chaque occurrence reçoit des identifiants HTML distincts : une même source
    peut ainsi être appelée dans plusieurs passages sans doublon d’``id`` ni
    retour ambigu lorsque le lecteur active le lien de la note.
    """
    occurrences: dict[str, int] = {}

    def transform_paragraph(match: re.Match[str]) -> str:
        """Insère les renvois dans un paragraphe ou un élément de liste."""
        paragraph = match.group(0)
        appels: list[tuple[str, str, str]] = []

        def replace_call(call: re.Match[str]) -> str:
            identifiant = call.group(1)
            if identifiant not in notes:
                return call.group(0)
            occurrences[identifiant] = occurrences.get(identifiant, 0) + 1
            occurrence = occurrences[identifiant]
            suffixe = f"{identifiant}-{occurrence}"
            identifiant_appel = f"appel-note-{suffixe}"
            identifiant_note = f"note-{suffixe}"
            appels.append((identifiant, identifiant_appel, identifiant_note))
            return (
                f'<sup class="footnote-call"><a href="#{identifiant_note}" '
                f'id="{identifiant_appel}">[{html.escape(identifiant)}]</a></sup>'
            )

        paragraph = FOOTNOTE_CALL.sub(replace_call, paragraph)
        return paragraph + render_footnotes(notes, appels)

    return re.sub(
        r"<(?P<bloc>p|li)(?:\s[^>]*)?>.*?</(?P=bloc)>",
        transform_paragraph,
        body_html,
        flags=re.DOTALL,
    )


def make_figure_list(entries: list[tuple[str, str]]) -> str:
    """Construit la table des figures avec numéros de pages résolus au rendu."""
    if not entries:
        return '<p class="empty-figure-list">Aucune figure illustrée dans cette édition.</p>'
    rows = []
    for figure_id, caption in entries:
        rows.append(
            f'<li><a href="#{figure_id}"><span class="figure-label">{html.escape(caption)}</span>'
            f'<span class="page-number" data-target="#{figure_id}"></span></a></li>'
        )
    return '<ol class="figure-list">' + "".join(rows) + "</ol>"


def make_table_list(entries: list[tuple[str, str]]) -> str:
    """Construit la table des tableaux avec des destinations PDF internes."""
    if not entries:
        return '<p class="empty-figure-list">Aucun tableau dans cette édition.</p>'
    rows = []
    for number, caption in entries:
        rows.append(
            f'<li><a href="#table-{number}"><span class="figure-label">'
            f'{html.escape(caption)}</span><span class="page-number" '
            f'data-target="#table-{number}"></span></a></li>'
        )
    return '<ol class="figure-list table-list">' + "".join(rows) + "</ol>"


def make_appendix_list(entries: list[tuple[str, str]]) -> str:
    """Construit la table des annexes avec titres, pages et ancres internes."""
    if not entries:
        return '<p class="empty-figure-list">Aucune annexe dans cette édition.</p>'
    rows = []
    for appendix_id, caption in entries:
        rows.append(
            f'<li><a href="#{appendix_id}"><span class="figure-label">'
            f'{html.escape(caption)}</span><span class="page-number" '
            f'data-target="#{appendix_id}"></span></a></li>'
        )
    return '<ol class="figure-list appendix-list">' + "".join(rows) + "</ol>"


def make_report_toc(tokens: list[dict[str, object]]) -> str:
    """Construit le plan publié à partir des titres effectivement rendus.

    Le module Markdown fournit les identifiants qui seront présents dans le
    HTML/PDF ; les liens et les numéros calculés par ``target-counter`` suivent
    donc toujours le contenu mis en page. Le plan commence à l'introduction,
    exclut les avant-textes et présente au plus trois niveaux (chapitres,
    sections ``1.1``, sous-sections ``1.1.1`` et annexes) afin de tenir sur deux
    pages.
    """
    titres: list[tuple[int, str, str]] = []

    def parcourir(elements: list[dict[str, object]]) -> None:
        for element in elements:
            titres.append((
                int(element["level"]), str(element["name"]), str(element["id"]),
            ))
            enfants = element.get("children", [])
            if isinstance(enfants, list):
                parcourir(enfants)

    parcourir(tokens)
    lignes: list[str] = []
    apres_introduction = False
    for niveau, titre, identifiant in titres:
        titre_normalise = re.sub(r"\s+", " ", titre).strip().casefold()
        if titre_normalise == "introduction générale":
            apres_introduction = True
        if not apres_introduction:
            continue
        if titre_normalise == "quatrième de couverture":
            break
        chapitre = re.match(r"^Chapitre\s+(\d+)\s+[—-]\s+(.+)$", titre, flags=re.IGNORECASE)
        if chapitre:
            libelle, profondeur = f"{chapitre.group(1)}. {chapitre.group(2)}", 0
        elif niveau == 2 and titre_normalise in {
            "introduction générale", "conclusion générale et perspectives",
            "bibliographie et sitographie", "annexes techniques",
        }:
            libelle, profondeur = titre, 0
        elif niveau == 3 and re.match(r"^\d+\.\d+\b", titre):
            libelle, profondeur = titre, 1
        elif niveau == 4 and re.match(r"^\d+\.\d+\.\d+\b", titre):
            libelle, profondeur = titre, 2
        elif niveau == 3 and titre_normalise.startswith("annexe "):
            libelle, profondeur = titre, 1
        else:
            continue
        lignes.append(
            f'<li class="toc-level-{profondeur}"><a href="#{html.escape(identifiant, quote=True)}">'
            f'{html.escape(libelle)}</a></li>'
        )
    return '<ol>' + "".join(lignes) + "</ol>"


def report_css() -> str:
    """Retourne la feuille A4 WeasyPrint du rapport SAÉ 302."""
    return r'''
@font-face { font-family: "DejaVu Sans"; src: url("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"); }
@font-face { font-family: "DejaVu Sans"; font-weight: 700; src: url("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"); }
@font-face { font-family: "DejaVu Mono"; src: url("/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"); }
:root { --navy:#14283f; --blue:#2867a8; --ink:#202833; --muted:#667085; --pale:#edf3f8; --line:#d8e1ea; }
* { box-sizing: border-box; }
html { font-family:"DejaVu Sans", sans-serif; color:var(--ink); font-size:9.2pt; line-height:1.48; }
body { margin:0; }
@page {
  size:A4; margin:22mm 22mm 20mm 24mm;
  @top-left { content:element(running-header); }
  @bottom-left { content:"MiniShop — SAÉ 302 — décembre 2026"; color:#667085; font-size:7.5pt; }
  @bottom-right { content:counter(page); color:#667085; font-size:8pt; }
}
@page cover { size:A4; margin:0; @top-left { content:none } @bottom-left { content:none } @bottom-right { content:none } }
@page guard { size:A4; margin:0; @top-left { content:none } @bottom-left { content:none } @bottom-right { content:none } }
@page titlepage { size:A4; margin:0; @top-left { content:none } @bottom-left { content:none } @bottom-right { content:none } }
@page backcover { size:A4; margin:0; @top-left { content:none } @bottom-left { content:none } @bottom-right { content:none } }
.cover { page:cover; height:297mm; padding:14mm 25mm 22mm; position:relative; page-break-after:always; color:var(--navy); text-align:center; }
.cover-identities { display:flex; justify-content:space-between; align-items:center; min-height:26mm; padding-bottom:6mm; border-bottom:.8pt solid var(--navy); }
.cover-logo { display:block; width:auto; height:auto; object-fit:contain; }
.cover-logo--uca { width:53mm; }
.cover-logo--iut { width:18mm; }
.cover-type { margin:10mm 0 7mm; color:var(--blue); font-size:9pt; font-weight:700; letter-spacing:.08em; }
.cover h1 { margin:0 0 4mm; font-size:31pt; line-height:1.04; color:var(--navy); }
.cover .subtitle { margin:0 auto; max-width:145mm; color:var(--navy); font-size:14pt; line-height:1.34; }
.cover-illustration { width:130mm; height:67mm; object-fit:cover; display:block; margin:11mm auto 8mm; border:.6pt solid var(--line); }
.cover-people { color:var(--navy); font-size:10pt; font-weight:700; line-height:1.65; }
.cover-people__label { color:var(--muted); font-size:7.5pt; letter-spacing:.06em; }
.cover-bottom { width:84mm; margin:13mm auto 0; padding-top:5mm; border-top:.5pt solid var(--line); color:var(--navy); font-size:9pt; font-weight:700; line-height:1.5; }
.cover-bottom span { display:block; color:var(--muted); font-size:8.5pt; font-weight:400; }
.guard { page:guard; height:297mm; page-break-after:always; }
.title-page { page:titlepage; height:297mm; padding:30mm 20mm; display:flex; flex-direction:column; align-items:center; text-align:center; page-break-after:always; }
.title-eyebrow { margin:0 0 20mm; color:var(--blue); font-weight:700; font-size:13pt; letter-spacing:.04em; }
.title-page h1 { margin:0 0 8mm; color:var(--navy); font-size:34pt; line-height:1.14; }
.title-page .subtitle { color:var(--blue); font-size:15pt; line-height:1.45; }
.title-page .people { margin-top:18mm; font-size:10pt; line-height:1.8; }
.title-page .date { margin-top:18mm; color:var(--blue); font-size:10pt; }
.running-header { position:running(running-header); color:var(--muted); font-size:7.5pt; border-bottom:.4pt solid #d9e1ea; width:100%; padding-bottom:3mm; }
.front-section { page-break-before:always; }
.front-section h1 { margin:0 0 7mm; color:var(--navy); font-size:20pt; }
#table-of-contents ol { list-style:none; margin:0; padding:0; }
#table-of-contents li { margin:1.3mm 0; }
#table-of-contents .toc-level-1 { margin-left:5mm; color:var(--muted); font-size:8.2pt; }
#table-of-contents .toc-level-2 { margin-left:10mm; color:var(--muted); font-size:7.4pt; }
#table-of-contents a, .figure-list a { color:inherit; text-decoration:none; display:flex; gap:2mm; align-items:baseline; }
#table-of-contents a::after { content:leader(".") " " target-counter(attr(href), page); flex:1; color:var(--muted); }
.figure-list a::after { content:leader(".") " " target-counter(attr(href), page); flex:1; color:var(--muted); }
.figure-list { list-style:none; padding:0; margin:0; }
.figure-list li { margin:2mm 0; }
main.report { page-break-before:always; }
.page-break { break-before:page; }
h1, h2, h3, h4 { break-after:avoid; color:var(--navy); line-height:1.25; }
h1 { font-size:18pt; margin:11mm 0 5mm; }
h2 { font-size:13pt; color:var(--blue); margin:8mm 0 3mm; }
h3 { font-size:10.5pt; margin:5mm 0 2mm; }
h4 { font-size:9.3pt; margin:4mm 0 2mm; }
p { margin:0 0 3mm; text-align:left; orphans:3; widows:3; }
strong { color:var(--navy); }
a { color:var(--blue); text-decoration:underline; }
code { font-family:"DejaVu Mono", monospace; font-size:8.2pt; color:#2e3338; background:#ebedf0; border:.6pt solid #d2d6db; border-radius:3pt; padding:.6pt 2.4pt; }
pre { white-space:pre-wrap; overflow-wrap:anywhere; padding:4mm; margin:3mm 0 4mm; color:#202833; background:#edf3f8; border:.6pt solid #d4dfe9; border-radius:3pt; font:7.5pt/1.4 "DejaVu Mono", monospace; break-inside:avoid; }
pre code { border:0; padding:0; background:transparent; color:inherit; font-size:inherit; }
ul, ol { margin:5.1mm 0; }
ul { list-style:none; padding-left:10.35mm; }
ul > li { position:relative; margin:2.1mm 0; line-height:1.5; }
ul > li::before { content:"–"; position:absolute; left:-6.35mm; color:var(--blue); }
ol { padding-left:10.35mm; }
ol > li { margin:2.1mm 0; line-height:1.5; }
li { margin:1mm 0; }
table { width:100%; border-collapse:collapse; margin:3mm 0 5mm; font-size:7.7pt; line-height:1.35; break-inside:auto; }
thead { display:table-header-group; }
th { background:var(--pale); color:var(--navy); font-weight:700; text-align:left; }
th, td { border:.5pt solid #d8e0e8; padding:1.6mm 1.8mm; vertical-align:top; }
tr { break-inside:avoid; }
figure { margin:4mm auto 6mm; text-align:center; break-inside:avoid; }
figure img { display:block; max-width:100%; max-height:150mm; object-fit:contain; margin:0 auto 2mm; }
figcaption { color:var(--muted); font-size:8pt; line-height:1.35; }
blockquote { margin:3mm 0; padding:2mm 4mm; color:var(--muted); border-left:2px solid var(--blue); }
.footnote-call { margin-left:1pt; font-size:7pt; line-height:0; vertical-align:super; }
.footnote-call a { color:var(--blue); text-decoration:none; font-weight:700; }
.footnote { margin:-1.5mm 0 3.5mm; padding:1.8mm 0 0; border-top:.45pt solid var(--line); color:var(--muted); font-size:7.2pt; line-height:1.38; break-inside:avoid; }
.footnote + .footnote { margin-top:-3.5mm; padding-top:1.1mm; border-top:0; }
.footnote-back { color:var(--muted); text-decoration:none; font-weight:700; }
hr { border:0; border-top:.6pt solid var(--line); margin:5mm 0; }
.back-cover { page:backcover; height:297mm; padding:34mm 28mm; display:flex; flex-direction:column; justify-content:center; color:var(--navy); text-align:left; }
.back-cover h2 { margin:0 0 18mm; font-size:24pt; color:var(--navy); text-align:center; }
.back-cover h3 { margin:7mm 0 3mm; color:var(--blue); }
.back-cover p { max-width:150mm; }
'''


def render_html(source: str, base_href: str) -> str:
    """Rend le Markdown complet avec navigations internes et listes cliquables."""
    markdown_text, figures, tables, appendices, notes = extract_report_body(source)
    parser = markdown.Markdown(
        extensions=MARKDOWN_EXTENSIONS,
        extension_configs=MARKDOWN_EXTENSION_CONFIGS,
    )
    body_html = anchor_tables_in_html(parser.convert(markdown_text))
    body_html = insert_footnotes(body_html, notes)
    back_cover_heading = re.search(r"<h2(?:\s+[^>]*)?>Quatrième de couverture</h2>", body_html)
    if back_cover_heading is not None:
        back_cover_marker = back_cover_heading.group(0)
        body_html, back_cover_html = body_html.split(back_cover_marker, maxsplit=1)
        # Le h2 est un repère Markdown pour isoler la quatrième de couverture ;
        # il ne doit pas apparaître devant le résumé imprimé.
        back_cover_html = f'<section class="back-cover">{back_cover_html}</section>'
    else:
        back_cover_html = ""
    toc_html = make_report_toc(parser.toc_tokens)
    figure_html = make_figure_list(figures)
    table_html = make_table_list(tables)
    appendix_html = make_appendix_list(appendices)
    return f"""<!doctype html>
<html lang="fr"><head><meta charset="utf-8"><base href="{html.escape(base_href, quote=True)}">
<title>Rapport SAÉ 302 — MiniShop</title><style>{report_css()}</style></head><body>
<section class="cover">
  <div class="cover-identities">
    <img class="cover-logo cover-logo--uca" src="public/img/logo-universite-cote-azur.png" alt="Université Côte d’Azur">
    <img class="cover-logo cover-logo--iut" src="public/img/logo-iut-nice-cote-azur.png" alt="IUT Nice Côte d’Azur">
  </div>
  <p class="cover-type">RAPPORT DE PROJET</p>
  <h1>MiniShop</h1>
  <p class="subtitle">Conception, sécurisation et validation d’une architecture e-commerce transactionnelle sans framework</p>
  <img class="cover-illustration" src="public/img/illustration-achat.jpg" alt="Ordinateur portable, casque audio et accessoires MiniShop">
  <div class="cover-people"><span class="cover-people__label">RÉALISÉ PAR</span><br>Johan POLSINELLI&nbsp;&nbsp;·&nbsp;&nbsp;Chahd GOUIAA<br><br><span class="cover-people__label">SOUS LA DIRECTION DE</span><br>Thanh-Phuong NGUYEN</div>
  <div class="cover-bottom">BUT Informatique · SAÉ 302<span>Année universitaire 2026 – 2027</span></div>
</section>
<div class="guard"></div>
<section class="title-page">
  <p class="title-eyebrow">PAGE DE TITRE</p>
  <h1>Rapport de projet<br>MiniShop</h1>
  <p class="subtitle">SAÉ 302 · Site e-commerce transactionnel et back-office d’administration</p>
  <p class="people">Johan Polsinelli · Chahd Gouiaa<br>Encadrant : Thanh-Phuong Nguyen</p>
  <p class="date">BUT Informatique · Semestre 3<br>Décembre 2026</p>
</section>
<div class="running-header">SAÉ 302&nbsp;&nbsp;|&nbsp;&nbsp;MiniShop — Rapport de projet universitaire</div>
<section class="front-section"><h1>Sommaire</h1><nav id="table-of-contents">{toc_html}</nav></section>
<section class="front-section"><h1>Table des figures</h1>{figure_html}</section>
<section class="front-section"><h1>Table des tableaux</h1>{table_html}</section>
<section class="front-section"><h1>Table des annexes</h1>{appendix_html}</section>
<main class="report">{body_html}</main>
{back_cover_html}
</body></html>"""


def main() -> None:
    """Parse les arguments et écrit soit le PDF, soit la prévisualisation HTML."""
    parser = argparse.ArgumentParser(description="Générer le rapport MiniShop SAÉ 302 avec WeasyPrint")
    parser.add_argument("--html-preview", action="store_true", help="Écrire l'HTML paginé sans lancer WeasyPrint")
    parser.add_argument("--source", type=Path, default=SOURCE, help="Markdown source (défaut : rapport MiniShop)")
    parser.add_argument("--output", type=Path, default=OUTPUT, help="PDF cible")
    parser.add_argument("--preview-output", type=Path, default=HTML_PREVIEW, help="HTML cible pour --html-preview")
    args = parser.parse_args()

    source = args.source.resolve()
    if not source.exists():
        raise SystemExit(f"Markdown source introuvable : {source}")

    if args.html_preview:
        args.preview_output.parent.mkdir(parents=True, exist_ok=True)
        preview_html = render_html(source.read_text(encoding="utf-8"), "../../")
        args.preview_output.write_text(preview_html, encoding="utf-8")
        try:
            relative = args.preview_output.relative_to(ROOT)
        except ValueError:
            relative = args.preview_output
        print(f"HTML de prévisualisation généré : {relative}")
        return

    try:
        from weasyprint import HTML
    except Exception as exc:  # pragma: no cover - dépendance native de l'environnement
        raise SystemExit(
            "WeasyPrint ne peut pas démarrer. Installez les dépendances Pango/Cairo du système, "
            "puis exécutez pip install -r requirements-docs.txt.\nDétail : " + str(exc)
        ) from exc

    args.output.parent.mkdir(parents=True, exist_ok=True)
    pdf_html = render_html(source.read_text(encoding="utf-8"), ROOT.as_uri() + "/")
    HTML(string=pdf_html, base_url=ROOT.as_uri() + "/").write_pdf(str(args.output))
    try:
        relative = args.output.relative_to(ROOT)
    except ValueError:
        relative = args.output
    print(f"PDF généré avec WeasyPrint : {relative} ({args.output.stat().st_size:,} octets)")


if __name__ == "__main__":
    main()
