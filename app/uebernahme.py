"""Beim ersten Start einmal die Bibel-Daten aus Walter übernehmen (Wunsch Jim, 23.12.2026: „Alles übernehmen“).

Markierungen, Notizen, Lesepläne, eingefügte Übersetzungen und die Bibelschule werden kopiert – danach haben Walter und
die Omega-Bibel getrennte Daten. Läuft nie zweimal (uebernommen.json), überschreibt nie etwas, kaputte Dateien werden
übersprungen und gemeldet.
"""
import datetime
import json
import os
import shutil
from pathlib import Path

import orte

DATEIEN = ("bibel_markierungen.json", "bibel_notizen.json", "bibel_leseplaene.json", "bibliothek_de.json",
           "bibliothek_de_herkunft.json")
ORDNER = ("bibelschule",)


def _json_ok(p):
    try:
        json.loads(p.read_text(encoding="utf-8"))
        return True
    except (OSError, ValueError):
        return False


def einmal(walter=None, ziel=None):
    walter = Path(walter) if walter else Path(os.environ.get("LOCALAPPDATA", ".")) / "Watson"
    ziel = Path(ziel) if ziel else orte.NUTZER
    marke = ziel / "uebernommen.json"
    if marke.exists():
        return {"uebernommen": [], "fehler": [], "schon_frueher": True}
    ziel.mkdir(parents=True, exist_ok=True)
    uebernommen, fehler = [], []
    for name in DATEIEN:
        q, z = walter / name, ziel / name
        if not q.is_file() or z.exists():
            continue
        if not _json_ok(q):
            fehler.append(name)
            continue
        try:
            shutil.copy2(q, z.with_suffix(".tmp"))
            os.replace(z.with_suffix(".tmp"), z)
            uebernommen.append(name)
        except OSError:
            fehler.append(name)
    for name in ORDNER:
        q, z = walter / name, ziel / name
        if not q.is_dir() or z.exists():
            continue
        try:
            shutil.copytree(q, z)
            uebernommen.append(name)
        except OSError:
            shutil.rmtree(z, ignore_errors=True)
            fehler.append(name)
    marke.write_text(json.dumps({"datum": datetime.datetime.now().isoformat(timespec="seconds"), "von": str(walter),
                                 "uebernommen": uebernommen, "fehler": fehler}, ensure_ascii=False, indent=1),
                     encoding="utf-8")
    return {"uebernommen": uebernommen, "fehler": fehler}
