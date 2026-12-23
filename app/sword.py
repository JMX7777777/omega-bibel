"""SWORD-Module (CrossWire) lesen -> Zeilen "JOH 3:16 Text" mit den Buch-Codes der Omega-Bibel.

Wird von tools/bibeln_holen.py (mitgelieferte Bibeln) und module.py (Zusatz-Module, die der Nutzer selbst lädt) benutzt.
"""
import re
from pathlib import Path

OSIS = {"Gen": "GEN", "Exod": "EXO", "Lev": "LEV", "Num": "NUM", "Deut": "DEU", "Josh": "JOS", "Judg": "JDG", "Ruth": "RUT",
        "1Sam": "1SA", "2Sam": "2SA", "1Kgs": "1KI", "2Kgs": "2KI", "1Chr": "1CH", "2Chr": "2CH", "Ezra": "EZR", "Neh": "NEH",
        "Esth": "EST", "Job": "JOB", "Ps": "PSA", "Prov": "PRO", "Eccl": "ECC", "Song": "SOL", "Isa": "ISA", "Jer": "JER",
        "Lam": "LAM", "Ezek": "EZE", "Dan": "DAN", "Hos": "HOS", "Joel": "JOE", "Amos": "AMO", "Obad": "OBA", "Jonah": "JON",
        "Mic": "MIC", "Nah": "NAH", "Hab": "HAB", "Zeph": "ZEP", "Hag": "HAG", "Zech": "ZEC", "Mal": "MAL",
        "Matt": "MAT", "Mark": "MAR", "Luke": "LUK", "John": "JOH", "Acts": "ACT", "Rom": "ROM", "1Cor": "1CO", "2Cor": "2CO",
        "Gal": "GAL", "Eph": "EPH", "Phil": "PHI", "Col": "COL", "1Thess": "1TH", "2Thess": "2TH", "1Tim": "1TI", "2Tim": "2TI",
        "Titus": "TIT", "Phlm": "PHM", "Heb": "HEB", "Jas": "JAM", "1Pet": "1PE", "2Pet": "2PE", "1John": "1JO", "2John": "2JO",
        "3John": "3JO", "Jude": "JUD", "Rev": "REV"}


def conf_lesen(pfad):
    """mods.d/<modul>.conf -> dict (Schlüssel wie in der Datei; mehrzeilige Werte mit \\ am Zeilenende zusammengefügt)."""
    roh = Path(pfad).read_bytes()
    try:
        text = roh.decode("utf-8")
    except UnicodeDecodeError:
        text = roh.decode("latin-1")
    conf, letzter = {}, None
    for z in text.splitlines():
        if z.startswith("[") and z.rstrip().endswith("]") and not conf:
            conf["_name"] = z.strip()[1:-1]
            continue
        if letzter and conf.get(letzter, "").endswith("\\"):
            conf[letzter] = conf[letzter][:-1] + "\n" + z
            continue
        if "=" in z:
            k, v = z.split("=", 1)
            k = k.strip()
            conf[k] = v.strip() if k not in conf else conf[k]
            letzter = k
    return conf


def _sauber(t):
    t = re.sub(r"<[^>]*>", " ", t or "")
    return re.sub(r"\s+", " ", t).strip()


def bibel_zeilen(modul_ordner, conf):
    """Alle Verse eines zText-Bibelmoduls als Zeilen "JOH 3:16 Text" (nur die 66 Bücher, leere Verse weggelassen)."""
    from pysword.bible import SwordBible
    modul_ordner = Path(modul_ordner)
    daten = modul_ordner / conf["DataPath"].lstrip("./").rstrip("/")
    vs = (conf.get("Versification") or "KJV").lower()
    enc = "utf-8" if conf.get("Encoding", "").upper() == "UTF-8" else "cp1252"
    b = SwordBible(str(daten), module_type="ztext", versification=vs, encoding=enc)
    for teil in b.get_structure().get_books().values():
        for buch in teil:
            code = OSIS.get(buch.osis_name)
            if not code:
                continue
            for kap in range(1, buch.num_chapters + 1):
                for vers in range(1, buch.chapter_lengths[kap - 1] + 1):
                    try:
                        t = _sauber(b.get(books=[buch.osis_name], chapters=[kap], verses=[vers], clean=True))
                    except Exception:            # noqa: BLE001 – kaputter Eintrag im Modul: Vers auslassen
                        continue
                    if t:
                        yield f"{code} {kap}:{vers} {t}"
