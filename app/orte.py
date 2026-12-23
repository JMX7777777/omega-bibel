"""Wo die Omega-Bibel ihre Daten findet.

INHALT  – mitgelieferte, freie Daten (im Projekt, app/daten)
NUTZER  – eigene Daten des Nutzers: Markierungen, Notizen, Lektionen, eingefügte Übersetzungen, Zusatz-Module
          (%LOCALAPPDATA%\\OmegaBibel)
"""
import os
from pathlib import Path

INHALT = Path(__file__).resolve().parent / "daten"
NUTZER = Path(os.environ.get("LOCALAPPDATA") or Path.home()) / "OmegaBibel"
NUTZER.mkdir(parents=True, exist_ok=True)


def nutzer(name):
    """Pfad einer Nutzer-Datei bzw. eines Nutzer-Ordners."""
    return NUTZER / name


def json_lesen(pfad, leer):
    """JSON-Datei lesen, ohne Daten zu verlieren (23.12.2026, Prüfungs-Fund):
    fehlt die Datei -> leer; ist sie kaputt -> Sicherungskopie *.kaputt-<Zeit>, dann leer;
    ist sie gerade gesperrt (anderes Fenster schreibt) -> kurz warten und neu versuchen, sonst Fehler – NIE als leer
    behandeln, sonst überschreibt das nächste Speichern alle Notizen."""
    import json
    import time
    pfad = Path(pfad)
    for versuch in range(6):
        try:
            return json.loads(pfad.read_text(encoding="utf-8"))
        except FileNotFoundError:
            return leer
        except ValueError:
            try:
                pfad.replace(pfad.with_name(f"{pfad.name}.kaputt-{time.strftime('%Y%m%d-%H%M%S')}"))
            except OSError:
                pass
            return leer
        except PermissionError:
            if versuch == 5:
                raise
            time.sleep(0.05 * (versuch + 1))
