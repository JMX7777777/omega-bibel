"""Lizenz-Prüfung vor jedem Hochladen: jede Datei unter app/daten/ muss in erlaubt.json stehen – mit freier Lizenz.

Aufruf:  python tools/pruefen.py   -> Exit 0 = alles frei, Exit 1 = Funde (werden aufgelistet)
"""
import fnmatch
import json
import sys
from pathlib import Path

FREI = ("gemeinfrei", "public domain", "cc0", "cc by 4.0", "cc by-sa 4.0", "cc by", "eigene arbeit", "gpl")


def _frei(lizenz):
    l = lizenz.lower()
    return any(l.startswith(f) for f in FREI) and "nc" not in l.replace("cc0", "").split() and "nicht-kommerziell" not in l


def unbekannte_dateien(wurzel):
    """Liste der Dateien unter app/daten/, die keine bekannte, freie Quelle haben (leer = alles in Ordnung)."""
    wurzel = Path(wurzel)
    erlaubt = json.loads((wurzel / "erlaubt.json").read_text(encoding="utf-8"))
    funde = []
    for p in sorted((wurzel / "app" / "daten").rglob("*")):
        if not p.is_file():
            continue
        rel = p.relative_to(wurzel).as_posix()
        treffer = next((v for m, v in erlaubt.items() if fnmatch.fnmatchcase(rel, m)), None)
        if treffer is None:
            funde.append(rel)
        elif not _frei(treffer.get("lizenz", "")):
            funde.append(f"{rel} (Lizenz nicht frei: {treffer.get('lizenz', '')})")
    return funde


if __name__ == "__main__":
    funde = unbekannte_dateien(Path(__file__).resolve().parent.parent)
    for f in funde:
        print("NICHT ERLAUBT:", f)
    print("Alles frei." if not funde else f"{len(funde)} Datei(en) ohne freie Quelle – bitte nicht hochladen.")
    sys.exit(1 if funde else 0)
