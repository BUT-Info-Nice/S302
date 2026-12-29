#!/usr/bin/env python3
"""Vérifie les URLs d'images Cloudinary de MiniShop, sans dépendance externe.

Exemples (Windows, macOS ou Linux) :

    python scripts/test_cloudinary_urls.py
    python scripts/test_cloudinary_urls.py --manifest C:\\Users\\moi\\Downloads\\cloudinary-images.txt
    python scripts/test_cloudinary_urls.py --scan . --expected 0
    python scripts/test_cloudinary_urls.py --report rapport-cloudinary.json

Le manifeste attendu est un fichier UTF-8 avec une ligne par image :
    nom-fichier.png<TAB>https://res.cloudinary.com/.../image/upload/v123/nom-fichier.png

Le script fait un HEAD HTTP, puis utilise un GET partiel (Range: bytes=0-0) si le
serveur ne permet pas HEAD. Il ne télécharge donc pas les images en entier.
"""

from __future__ import annotations

import argparse
import concurrent.futures
import json
import re
import sys
import time
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Iterable
from urllib.error import HTTPError, URLError
from urllib.parse import unquote, urlsplit
from urllib.request import Request, urlopen

URL_PATTERN = re.compile(
    r"https://res\.cloudinary\.com/[^\s'\"`<>()]+/image/upload/v\d+/[^\s'\"`<>()]+",
    re.IGNORECASE,
)
CLOUDINARY_PATH = re.compile(
    r"^/(?P<cloud_name>[A-Za-z0-9_-]+)/image/upload/"
    r"v(?P<version>\d+)/(?P<asset>[A-Za-z0-9][A-Za-z0-9._-]*)$"
)
TEXT_EXTENSIONS = {
    ".css", ".csv", ".html", ".js", ".json", ".md", ".mjs", ".php",
    ".py", ".sql", ".svg", ".ts", ".txt", ".xml", ".yml", ".yaml",
}
IGNORED_DIRECTORIES = {
    ".git", ".mypy_cache", ".pytest_cache", ".venv", "__pycache__", "build",
    "coverage", "dist", "node_modules", "vendor",
}
USER_AGENT = "MiniShop-Cloudinary-URL-check/1.0 (+local verification)"


@dataclass(frozen=True)
class UrlEntry:
    """Une URL versionnée et, si connu, le nom de l'asset du manifeste."""

    name: str
    url: str
    source: str


@dataclass
class CheckResult:
    """Résultat sérialisable d'une vérification locale ou HTTP."""

    name: str
    url: str
    source: str
    ok: bool
    status: int | None = None
    method: str | None = None
    content_type: str | None = None
    content_length: str | None = None
    elapsed_ms: int | None = None
    error: str | None = None


def default_manifest() -> Path:
    """Retourne le manifeste livré avec le dépôt, sans dépendre du répertoire courant."""
    return Path(__file__).resolve().parents[1] / "data" / "cloudinary-images.tsv"


def normalized_url(value: str) -> str:
    """Supprime les ponctuations fréquentes autour d'une URL Markdown."""
    return value.rstrip(".,;:!?)]}>")


def read_manifest(path: Path) -> list[UrlEntry]:
    """Lit le manifeste TSV fourni par Cloudinary ou une simple liste d'URLs."""
    if not path.is_file():
        raise ValueError(f"Manifeste introuvable : {path}")

    entries: list[UrlEntry] = []
    for number, raw_line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        if "\t" in line:
            name, candidate = line.split("\t", 1)
            name = name.strip()
            candidate = candidate.strip()
        else:
            matches = URL_PATTERN.findall(line)
            if len(matches) != 1:
                raise ValueError(
                    f"{path}:{number} : une URL Cloudinary ou une ligne TSV est attendue."
                )
            candidate = matches[0]
            name = Path(unquote(urlsplit(candidate).path)).name
        if not name:
            raise ValueError(f"{path}:{number} : nom d'asset absent.")
        entries.append(UrlEntry(name=name, url=normalized_url(candidate), source=f"{path}:{number}"))
    return entries


def scan_repository(root: Path) -> list[UrlEntry]:
    """Extrait les URLs Cloudinary d'un arbre de sources textuelles local."""
    if not root.is_dir():
        raise ValueError(f"Répertoire à analyser introuvable : {root}")

    entries: list[UrlEntry] = []
    for path in sorted(root.rglob("*")):
        if not path.is_file() or path.suffix.lower() not in TEXT_EXTENSIONS:
            continue
        if any(part in IGNORED_DIRECTORIES for part in path.parts):
            continue
        try:
            content = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        for match in URL_PATTERN.finditer(content):
            url = normalized_url(match.group(0))
            entries.append(
                UrlEntry(
                    name=Path(unquote(urlsplit(url).path)).name,
                    url=url,
                    source=str(path),
                )
            )
    return entries


def deduplicate(entries: Iterable[UrlEntry]) -> list[UrlEntry]:
    """Conserve une seule vérification par URL tout en signalant les conflits de nom."""
    by_url: dict[str, UrlEntry] = {}
    for entry in entries:
        by_url.setdefault(entry.url, entry)
    return sorted(by_url.values(), key=lambda entry: (entry.name.lower(), entry.url))


def validate_structure(entries: list[UrlEntry]) -> list[CheckResult]:
    """Vérifie localement l'origine, le chemin versionné et le nom d'asset."""
    problems: list[CheckResult] = []
    seen_names: dict[str, str] = {}
    for entry in entries:
        parsed = urlsplit(entry.url)
        match = CLOUDINARY_PATH.fullmatch(parsed.path)
        error: str | None = None
        if parsed.scheme != "https":
            error = "URL non HTTPS"
        elif parsed.netloc.lower() != "res.cloudinary.com":
            error = f"origine non autorisée : {parsed.netloc}"
        elif parsed.query or parsed.fragment:
            error = "URL non immuable : query string ou fragment présent"
        elif not match:
            error = "chemin attendu : /<cloud>/image/upload/v<version>/<asset>"
        elif entry.name != match.group("asset"):
            error = f"nom manifeste différent de l'asset URL ({entry.name} != {match.group('asset')})"
        elif entry.name in seen_names and seen_names[entry.name] != entry.url:
            error = f"asset {entry.name} associé à plusieurs URLs"
        else:
            seen_names[entry.name] = entry.url

        if error:
            problems.append(
                CheckResult(
                    name=entry.name,
                    url=entry.url,
                    source=entry.source,
                    ok=False,
                    error=error,
                )
            )
    return problems


def network_reason(error: BaseException) -> str:
    """Produit un message exploitable pour les erreurs réseau hétérogènes."""
    return str(getattr(error, "reason", error))


def request_url(entry: UrlEntry, timeout: float) -> CheckResult:
    """Teste l'existence et le type MIME en limitant au maximum le transfert."""
    started = time.perf_counter()
    method = "HEAD"
    try:
        request = Request(entry.url, method="HEAD", headers={"User-Agent": USER_AGENT})
        with urlopen(request, timeout=timeout) as response:
            status = response.getcode()
            headers = response.headers
    except HTTPError as error:
        # Certains proxys ou CDN refusent HEAD : un octet suffit alors pour vérifier l'asset.
        if error.code not in {403, 405, 501}:
            return CheckResult(
                name=entry.name,
                url=entry.url,
                source=entry.source,
                ok=False,
                status=error.code,
                method=method,
                elapsed_ms=round((time.perf_counter() - started) * 1000),
                error=f"HTTP {error.code} {error.reason}",
            )
        method = "GET (Range)"
        try:
            request = Request(
                entry.url,
                method="GET",
                headers={"User-Agent": USER_AGENT, "Range": "bytes=0-0"},
            )
            with urlopen(request, timeout=timeout) as response:
                status = response.getcode()
                headers = response.headers
                response.read(1)
        except HTTPError as fallback_error:
            return CheckResult(
                name=entry.name,
                url=entry.url,
                source=entry.source,
                ok=False,
                status=fallback_error.code,
                method=method,
                elapsed_ms=round((time.perf_counter() - started) * 1000),
                error=f"HTTP {fallback_error.code} {fallback_error.reason}",
            )
        except (URLError, OSError) as fallback_error:
            return CheckResult(
                name=entry.name,
                url=entry.url,
                source=entry.source,
                ok=False,
                method=method,
                elapsed_ms=round((time.perf_counter() - started) * 1000),
                error=f"réseau : {network_reason(fallback_error)}",
            )
    except (URLError, OSError) as error:
        return CheckResult(
            name=entry.name,
            url=entry.url,
            source=entry.source,
            ok=False,
            method=method,
            elapsed_ms=round((time.perf_counter() - started) * 1000),
            error=f"réseau : {network_reason(error)}",
        )

    content_type = headers.get_content_type()
    is_image = content_type.startswith("image/")
    is_success = 200 <= status < 300
    return CheckResult(
        name=entry.name,
        url=entry.url,
        source=entry.source,
        ok=is_success and is_image,
        status=status,
        method=method,
        content_type=headers.get("Content-Type"),
        content_length=headers.get("Content-Length"),
        elapsed_ms=round((time.perf_counter() - started) * 1000),
        error=None if is_success and is_image else f"réponse HTTP {status}, type {content_type}",
    )


def write_report(path: Path, results: list[CheckResult]) -> None:
    """Écrit un rapport JSON pouvant être joint à une recette."""
    path.parent.mkdir(parents=True, exist_ok=True)
    report = {
        "checked_at_epoch": int(time.time()),
        "total": len(results),
        "ok": sum(result.ok for result in results),
        "failed": sum(not result.ok for result in results),
        "results": [asdict(result) for result in results],
    }
    path.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def parse_args() -> argparse.Namespace:
    """Construit l'interface en ligne de commande portable du contrôleur."""
    parser = argparse.ArgumentParser(
        description="Teste les URLs Cloudinary versionnées de MiniShop sans télécharger les images entières."
    )
    source = parser.add_mutually_exclusive_group()
    source.add_argument(
        "--manifest",
        type=Path,
        default=default_manifest(),
        help="fichier TSV nom<TAB>URL ou liste d'URLs (défaut : data/cloudinary-images.tsv)",
    )
    source.add_argument(
        "--scan",
        type=Path,
        metavar="RÉPERTOIRE",
        help="analyse les fichiers texte du répertoire au lieu du manifeste",
    )
    parser.add_argument(
        "--expected",
        type=int,
        default=61,
        help="nombre d'URLs distinctes attendu ; 0 désactive ce contrôle (défaut : 61)",
    )
    parser.add_argument("--timeout", type=float, default=15.0, help="délai réseau par URL, en secondes (défaut : 15)")
    parser.add_argument("--workers", type=int, default=8, help="requêtes parallèles (défaut : 8, maximum : 32)")
    parser.add_argument("--report", type=Path, help="écrit aussi les résultats détaillés dans ce fichier JSON")
    return parser.parse_args()


def main() -> int:
    """Valide l'inventaire, vérifie les URLs en parallèle et retourne le code CLI."""
    args = parse_args()
    if args.expected < 0:
        print("ERREUR : --expected doit être positif ou nul.", file=sys.stderr)
        return 2
    if args.timeout <= 0:
        print("ERREUR : --timeout doit être strictement positif.", file=sys.stderr)
        return 2
    if not 1 <= args.workers <= 32:
        print("ERREUR : --workers doit être compris entre 1 et 32.", file=sys.stderr)
        return 2

    try:
        raw_entries = scan_repository(args.scan) if args.scan else read_manifest(args.manifest)
    except ValueError as error:
        print(f"ERREUR : {error}", file=sys.stderr)
        return 2

    entries = deduplicate(raw_entries)
    local_problems = validate_structure(entries)
    if args.expected and len(entries) != args.expected:
        local_problems.append(
            CheckResult(
                name="(inventaire)",
                url="",
                source=str(args.scan or args.manifest),
                ok=False,
                error=f"{len(entries)} URLs distinctes trouvées ; {args.expected} attendues",
            )
        )

    print(f"MiniShop — contrôle Cloudinary : {len(entries)} URL(s) distincte(s)")
    if local_problems:
        print(f"  {len(local_problems)} erreur(s) de structure :")
        for result in local_problems:
            print(f"  ✗ {result.name} — {result.error}")
        if args.report:
            write_report(args.report, local_problems)
        return 1

    results: list[CheckResult] = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as executor:
        futures = [executor.submit(request_url, entry, args.timeout) for entry in entries]
        for future in concurrent.futures.as_completed(futures):
            results.append(future.result())

    results.sort(key=lambda result: (result.name.lower(), result.url))
    for result in results:
        if result.ok:
            details = f"HTTP {result.status}, {result.content_type or 'type absent'}, {result.elapsed_ms} ms"
            print(f"  ✓ {result.name} — {details}")
        else:
            print(f"  ✗ {result.name} — {result.error}")

    failures = [result for result in results if not result.ok]
    print(f"\nRésultat : {len(results) - len(failures)}/{len(results)} URL(s) accessibles et de type image.")
    if args.report:
        write_report(args.report, results)
        print(f"Rapport JSON : {args.report}")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
