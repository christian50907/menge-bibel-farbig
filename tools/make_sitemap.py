"""Erzeugt sitemap.xml aus annotationen/manifest.json.

Enthält die Startseite und jedes Kapitel aus dem Manifest. lastmod ist das
Datum des letzten Commits der Kapitel-JSON; Dateien, die gerade für einen
Commit vorgemerkt sind, bekommen das heutige Datum.

Läuft automatisch über den pre-commit-Hook in tools/hooks/, sobald sich etwas
unter annotationen/ ändert. Hook einmalig pro Klon aktivieren mit:
    git config core.hooksPath tools/hooks

Manuell: python tools/make_sitemap.py
"""
import json
import subprocess
import sys
from datetime import date
from pathlib import Path

BASIS_URL = "https://christian50907.github.io/menge-bibel-farbig/"
ROOT = Path(__file__).resolve().parent.parent


def git(*args):
    out = subprocess.run(["git", *args], cwd=ROOT, capture_output=True,
                         text=True, encoding="utf-8", check=True)
    return out.stdout


def letzte_commit_daten():
    """Pfad -> Datum (YYYY-MM-DD) des jüngsten Commits, in einem git-Aufruf."""
    daten = {}
    aktuelles = None
    for zeile in git("log", "--format=@%cs", "--name-only", "--",
                     "annotationen", "index.html").splitlines():
        if zeile.startswith("@"):
            aktuelles = zeile[1:]
        elif zeile and zeile not in daten:
            daten[zeile] = aktuelles
    return daten


def main():
    manifest = json.loads((ROOT / "annotationen" / "manifest.json")
                          .read_text(encoding="utf-8"))
    heute = date.today().isoformat()
    vorgemerkt = set(git("diff", "--cached", "--name-only").splitlines())
    daten = letzte_commit_daten()

    def lastmod(pfad):
        if pfad in vorgemerkt:
            return heute
        return daten.get(pfad, heute)

    eintraege = []
    for buch in manifest["buecher"]:
        for k in buch["kapitel"]:
            pfad = f"annotationen/{buch['id']}/kapitel-{k}.json"
            url = f"{BASIS_URL}kapitel.html?buch={buch['id']}&amp;kapitel={k}"
            eintraege.append((url, lastmod(pfad)))

    start_datum = max([lastmod("index.html"), lastmod("annotationen/manifest.json")]
                      + [d for _, d in eintraege])
    eintraege.insert(0, (BASIS_URL, start_datum))

    zeilen = ['<?xml version="1.0" encoding="UTF-8"?>',
              '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for url, datum in eintraege:
        zeilen.append(f"  <url><loc>{url}</loc><lastmod>{datum}</lastmod></url>")
    zeilen.append("</urlset>")
    inhalt = "\n".join(zeilen) + "\n"

    ziel = ROOT / "sitemap.xml"
    if ziel.exists() and ziel.read_text(encoding="utf-8") == inhalt:
        return 0
    ziel.write_text(inhalt, encoding="utf-8", newline="\n")
    print(f"sitemap.xml aktualisiert ({len(eintraege)} URLs)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
