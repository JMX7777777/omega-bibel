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
