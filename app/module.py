"""Zusatz-Module zum Selbst-Herunterladen (23.12.2026).

Diese Werke dürfen nur privat und nicht-kommerziell benutzt (oder nur von CrossWire verteilt) werden. Sie sind deshalb
NICHT Teil der Omega-Bibel. Der Nutzer lädt sie selbst bei CrossWire, nachdem er die Lizenz gelesen und bestätigt hat.
Gespeichert wird nur im eigenen Nutzer-Ordner: %LOCALAPPDATA%\\OmegaBibel\\module\\<id>\\
"""
import gzip
import http.client
import io
import json
import re
import shutil
import tempfile
import threading
import urllib.error
import urllib.request
import zipfile
import zlib
from pathlib import Path

import bibel
import bibliothek
import orte
import sword
import zld

URL = "https://www.crosswire.org/ftpmirror/pub/sword/packages/rawzip/{}.zip"
PERSOENLICH = "nur persönlich – nicht weitergeben"
KATALOG = [
    {"id": "GerKingComments", "art": "kommentar", "titel": "KingComments (deutsch) – Kommentar zur ganzen Bibel",
     "lizenz": "Copyrighted; Free non-commercial distribution",
     "hinweis": "Ger de Koning, Vers-für-Vers-Kommentar in heutigem Deutsch. Nur für den persönlichen, nicht-kommerziellen Gebrauch."},
    {"id": "GerStrongsGreek", "art": "lexikon", "titel": "Griechisch-Strong-Lexikon (Gerhard Kautz)",
     "lizenz": "Creative Commons: BY-NC-ND 4.0",
     "hinweis": "Ausführliche deutsche Erklärungen zu jedem griechischen Wort. Nicht kommerziell, nicht verändern."},
    {"id": "GerSch", "art": "bibel", "titel": "Schlachter 1951",
     "lizenz": "Copyrighted; Free non-commercial distribution",
     "hinweis": "Nur für den persönlichen, nicht-kommerziellen Gebrauch."},
    {"id": "GerNeUe", "art": "bibel", "titel": "Neue evangelistische Übersetzung (NeÜ)",
     "lizenz": "Copyrighted; Permission to distribute granted to CrossWire",
     "hinweis": "Karl-Heinz Vanheiden. Nur CrossWire darf sie verteilen – deshalb lädst du sie selbst dort."},
    {"id": "GerLeoNA28", "art": "bibel", "titel": "Leonberger Bibel (NT nach NA28)",
     "lizenz": "Creative Commons: BY-NC-ND 4.0",
     "hinweis": "Nicht kommerziell, nicht verändern."},
]
_KAT = {m["id"]: m for m in KATALOG}
_SPERRE = threading.Lock()


def _ordner():
    return orte.nutzer("module")


def _info(mod_id):
    try:
        return json.loads((_ordner() / mod_id / "info.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def installiert(art=None):
    """Liste der installierten Module (info.json je Ordner), optional nur einer Art."""
    o = _ordner()
    if not o.is_dir():
        return []
    out = [i for i in (_info(p.name) for p in sorted(o.iterdir()) if p.is_dir() and p.name in _KAT) if i]
    return [i for i in out if art is None or i["art"] == art]


def liste():
    da = {i["id"] for i in installiert()}
    return [{**m, "installiert": m["id"] in da} for m in KATALOG]


def _herunterladen(mod_id):
    return urllib.request.urlopen(URL.format(mod_id), timeout=180).read()


# ---------- Umwandeln ----------
def _kommentar(tmp, conf, ziel):
    from pysword.bible import SwordBible
    daten = Path(tmp) / conf["DataPath"].lstrip("./").rstrip("/")
    enc = "utf-8" if conf.get("Encoding", "").upper() == "UTF-8" else "cp1252"
    # zCom hat dasselbe Dateiformat wie zText (pysword kennt nur den Namen ztext)
    b = SwordBible(str(daten), module_type="ztext", versification=(conf.get("Versification") or "KJV").lower(), encoding=enc)
    kapitel = {}
    for teil in b.get_structure().get_books().values():
        for buch in teil:
            code = sword.OSIS.get(buch.osis_name)
            if not code:
                continue
            for k in range(1, buch.num_chapters + 1):
                for v in range(1, buch.chapter_lengths[k - 1] + 1):
                    try:
                        t = sword._sauber(b.get(books=[buch.osis_name], chapters=[k], verses=[v], clean=True))
                    except Exception:            # noqa: BLE001 – kaputter Eintrag: auslassen
                        continue
                    liste = kapitel.setdefault(f"{code} {k}", [])
                    if t and (not liste or liste[-1][1] != t):     # Abschnitt über mehrere Verse nur einmal speichern
                        liste.append([v, t])
    kapitel = {k: v for k, v in kapitel.items() if v}
    if not kapitel:
        raise ValueError("Das Modul enthält keinen lesbaren Kommentar.")
    (ziel / "kommentar.json.gz").write_bytes(gzip.compress(json.dumps({"kapitel": kapitel}, ensure_ascii=False).encode("utf-8")))


def _bibel(tmp, conf, ziel):
    from zaehlung import zuordnung
    zeilen = list(sword.bibel_zeilen(tmp, conf))
    if len(zeilen) < 100:
        raise ValueError("Das Modul enthält keine lesbare Bibel.")
    (ziel / "bibel.txt.gz").write_bytes(gzip.compress(("\n".join(zeilen) + "\n").encode("utf-8")))
    eigene = []
    for z in zeilen:
        m = re.match(r"(\S+) (\d+):(\d+) (.*)", z)
        eigene.append((m.group(1), int(m.group(2)), int(m.group(3)), m.group(4)))
    zu = zuordnung(eigene)
    if zu:
        (ziel / "zuordnung.txt.gz").write_bytes(gzip.compress(("\n".join(zu) + "\n").encode("utf-8")))


def _lexikon(tmp, conf, ziel):
    daten = Path(tmp) / conf["DataPath"].lstrip("./")
    eintr = zld.eintraege(daten.parent, daten.name)
    if not eintr:
        raise ValueError("Das Modul enthält kein lesbares Lexikon.")
    (ziel / "lexikon.json.gz").write_bytes(gzip.compress(json.dumps(eintr, ensure_ascii=False).encode("utf-8")))


# ---------- Laden / Entfernen ----------
def holen(mod_id, bestaetigt):
    """Modul bei CrossWire laden, umwandeln und erst dann (in einem Schritt) in den Nutzer-Ordner legen."""
    m = _KAT.get(mod_id)
    if not m:
        return {"error": "Dieses Modul kenne ich nicht."}
    if bestaetigt is not True:
        return {"error": "Bitte Lizenz bestätigen: nur für den persönlichen Gebrauch."}
    try:
        daten = _herunterladen(mod_id)
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return {"error": "Dieses Modul gibt es bei CrossWire nicht mehr (umbenannt oder entfernt)."}
        return {"error": f"CrossWire antwortet gerade nicht richtig (Fehler {e.code}) – später noch einmal versuchen."}
    except http.client.HTTPException:
        return {"error": "Der Download wurde abgebrochen – bitte noch einmal versuchen."}
    except (urllib.error.URLError, OSError, TimeoutError):
        return {"error": "Keine Verbindung zu CrossWire – später noch einmal versuchen."}
    basis = _ordner()
    basis.mkdir(parents=True, exist_ok=True)
    arbeit = Path(tempfile.mkdtemp(prefix=f".{mod_id}-", dir=basis))
    try:
        tmp, ziel = arbeit / "modul", arbeit / "fertig"
        ziel.mkdir()
        try:
            zipfile.ZipFile(io.BytesIO(daten)).extractall(tmp)
            conf = sword.conf_lesen(next((tmp / "mods.d").glob("*.conf")))
        except (zipfile.BadZipFile, StopIteration, OSError, zlib.error, EOFError):
            return {"error": "Der Download war unvollständig – bitte noch einmal versuchen."}
        if conf.get("DistributionLicense", "").strip() != m["lizenz"]:
            return {"error": f"Die Lizenz bei CrossWire hat sich geändert („{conf.get('DistributionLicense')}“) – nicht geladen."}
        {"kommentar": _kommentar, "bibel": _bibel, "lexikon": _lexikon}[m["art"]](tmp, conf, ziel)
        info = {"id": mod_id, "art": m["art"], "titel": m["titel"], "lizenz": m["lizenz"],
                "version": conf.get("Version", ""), "about": conf.get("About", "")[:4000]}
        (ziel / "info.json").write_text(json.dumps(info, ensure_ascii=False, indent=1), encoding="utf-8")
        with _SPERRE:
            fertig = basis / mod_id
            if fertig.exists():
                shutil.rmtree(fertig)
            ziel.replace(fertig)
        anmelden()
        return {"ok": True}
    except ValueError as e:
        return {"error": str(e)}
    finally:
        shutil.rmtree(arbeit, ignore_errors=True)


def entfernen(mod_id):
    if mod_id not in _KAT:
        return {"error": "Dieses Modul kenne ich nicht."}
    with _SPERRE:
        shutil.rmtree(_ordner() / mod_id, ignore_errors=True)
    anmelden()
    return {"ok": True}


def anmelden():
    """Installierte Module in Bibel, Bibliothek und Lexikon eintragen (und entfernte austragen)."""
    for k in [k for k, v in bibel.FASSUNGEN.items() if v.get("gruppe") == "selbst geladen"]:
        p = bibel.FASSUNGEN.pop(k)
        bibel.TITEL.pop(k, None)
        bibel.DATEI.pop(k, None)
        bibel._CACHE.pop(Path(p["datei"]), None)
        bibel._ZUORDNUNG.pop(k, None)
    for i in installiert("bibel"):
        o = _ordner() / i["id"]
        bibel.FASSUNGEN[i["id"]] = {"titel": i["titel"] + " (selbst geladen)", "datei": str(o / "bibel.txt.gz"),
                                    "gruppe": "selbst geladen", "zuordnung": str(o / "zuordnung.txt.gz")}
        bibel.TITEL[i["id"]] = bibel.FASSUNGEN[i["id"]]["titel"]
        bibel.DATEI[i["id"]] = bibel.FASSUNGEN[i["id"]]["datei"]
    bibliothek.ZUSATZ_KOMMENTARE.clear()
    for i in installiert("kommentar"):
        bibliothek.ZUSATZ_KOMMENTARE[i["id"]] = {"id": i["id"], "name": i["titel"], "sprache": "de", "lizenz": PERSOENLICH,
                                                  "selbst_geladen": True, "pfad": str(_ordner() / i["id"] / "kommentar.json.gz")}
    for k in [k for k in bibliothek._C if isinstance(k, str) and k.startswith("zusatz:")]:
        bibliothek._C.pop(k)
    bibel.ZUSATZ_LEXIKA.clear()
    for i in installiert("lexikon"):
        bibel.ZUSATZ_LEXIKA["kautz"] = _ordner() / i["id"] / "lexikon.json.gz"
    bibel._C_ZUSATZ.clear()


anmelden()
