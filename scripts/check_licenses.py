"""Vérifie que les licences des dépendances sont compatibles avec la GPL-3.0."""

import argparse
import json
import subprocess
import sys
import tomllib
from dataclasses import dataclass
from importlib import metadata
from pathlib import Path

ALLOWED = (
    "MIT",
    "BSD",
    "APACHE",
    "ISC",
    "PSF",
    "PYTHON SOFTWARE FOUNDATION",
    "MPL",
    "MOZILLA PUBLIC",
    "LGPL",
    "GPL",
    "UNLICENSE",
    "ZLIB",
    "HPND",
    "CC0",
    "0BSD",
    "BLUEOAK",
    "PUBLIC DOMAIN",
    "ARTISTIC",
)
FORBIDDEN = ("NON-COMMERCIAL", "NONCOMMERCIAL", "-NC", "PROPRIETARY", "COMMERCIAL", "BUSL", "SSPL")
EXCEPTIONS_FILE = Path(__file__).with_name("license_exceptions.toml")


@dataclass(frozen=True)
class Package:
    """Une dépendance et la licence déclarée."""

    name: str
    license: str


def verdict(license_text: str) -> str:
    """Classe une licence : « allowed », « forbidden » ou « unknown »."""
    upper = license_text.upper()
    if any(word in upper for word in FORBIDDEN):
        return "forbidden"
    if any(word in upper for word in ALLOWED):
        return "allowed"
    return "unknown"


def python_packages() -> list[Package]:
    """Licences des paquets installés dans l'environnement Python courant."""
    packages: list[Package] = []
    for dist in metadata.distributions():
        meta = dist.metadata
        classifiers = [
            c.split("::")[-1].strip()
            for c in meta.get_all("Classifier") or []
            if c.startswith("License ::")
        ]
        declared = meta.get("License-Expression") or "; ".join(classifiers)
        if not declared:
            lines = (meta.get("License") or "").strip().splitlines()
            declared = lines[0] if lines else ""
        packages.append(Package(meta["Name"], declared or "UNKNOWN"))
    return packages


def npm_packages(frontend: Path) -> list[Package]:
    """Licences des dépendances de production de l'interface."""
    listing = subprocess.run(
        ["npm", "ls", "--omit=dev", "--all", "--json", "--long"],
        cwd=frontend,
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
        shell=sys.platform == "win32",
    )
    tree = json.loads(listing.stdout)
    found: dict[str, Package] = {}

    def walk(deps: dict[str, dict[str, object]]) -> None:
        for name, info in deps.items():
            if info.get("missing") or not info.get("path"):
                continue
            license_field = info.get("license")
            text = license_field if isinstance(license_field, str) else "UNKNOWN"
            found[name] = Package(name, text)
            children = info.get("dependencies")
            if isinstance(children, dict):
                walk(children)

    dependencies = tree.get("dependencies")
    if isinstance(dependencies, dict):
        walk(dependencies)
    return sorted(found.values(), key=lambda p: p.name)


def exceptions() -> dict[str, str]:
    """Paquets dont la licence a été vérifiée à la main (nom → licence constatée)."""
    if not EXCEPTIONS_FILE.exists():
        return {}
    data = tomllib.loads(EXCEPTIONS_FILE.read_text("utf-8"))
    reviewed = data.get("reviewed", {})
    return {str(k).lower(): str(v) for k, v in reviewed.items()}


def main() -> int:
    """Affiche les licences refusées ou inconnues et renvoie 1 s'il y en a."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--npm", type=Path, help="dossier de l'interface (dépendances npm)")
    args = parser.parse_args()
    packages = npm_packages(args.npm) if args.npm else python_packages()
    reviewed = exceptions()
    problems = [
        (p, verdict(p.license))
        for p in packages
        if verdict(p.license) != "allowed" and p.name.lower() not in reviewed
    ]
    for package, status in problems:
        print(f"{status}: {package.name} ({package.license})")
    print(f"{len(packages)} paquets vérifiés, {len(problems)} problème(s).")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
