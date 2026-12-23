"""Weitere freie deutsche Bibeln von CrossWire holen und umwandeln (23.12.2026).

Für jede Bibel: Modul laden, Lizenz prüfen (nur gemeinfrei oder CC BY-SA 4.0), in app/daten/bibel/<schluessel>.txt.gz
umwandeln ("JOH 3:16 Text") und – wo die Verse anders gezählt werden als bei Luther 1912 – die Zuordnung
<schluessel>_zuordnung.txt.gz berechnen ("EIGENE-Stelle<TAB>Luther-Stelle", nur wo sie abweicht).

Aufruf: python tools/bibeln_holen.py [Ordner mit schon geladenen .zip-Dateien] [schluessel ...]
"""
import gzip
import io
import re
import sys
import tempfile
import urllib.request
import zipfile
from pathlib import Path

WURZEL = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(WURZEL / "app"))
import bibel  # noqa: E402
import sword  # noqa: E402
from zaehlung import zuordnung  # noqa: E402

MODULE = {"elb1871": "GerElb1871", "elb1905": "GerElb1905", "textbibel": "GerTextbibel", "tafel": "GerTafel",
          "zuercher": "GerZurcher", "albrecht": "GerAlbrecht", "luther1545": "GerBoLut", "reinhardt": "GerReinhardt",
          "allioli": "GerAllioli1839", "gruenewald": "GerGruenewald", "offenebibel": "GerOffBiSt"}
ERLAUBT = ("Public Domain", "Creative Commons: BY-SA 4.0")
URL = "https://www.crosswire.org/ftpmirror/pub/sword/packages/rawzip/{}.zip"


def _modul(zip_bytes, ordner):
    zipfile.ZipFile(io.BytesIO(zip_bytes)).extractall(ordner)
    conf = sword.conf_lesen(next((Path(ordner) / "mods.d").glob("*.conf")))
    return conf


def holen(schluessel, zip_ordner=None):
    name = MODULE[schluessel]
    lokal = Path(zip_ordner) / f"{name}.zip" if zip_ordner else None
    daten = lokal.read_bytes() if lokal and lokal.exists() else urllib.request.urlopen(URL.format(name), timeout=120).read()
    with tempfile.TemporaryDirectory() as tmp:
        conf = _modul(daten, tmp)
        if conf.get("DistributionLicense") not in ERLAUBT:
            raise SystemExit(f"{name}: Lizenz „{conf.get('DistributionLicense')}“ ist nicht frei – abgebrochen.")
        zeilen = list(sword.bibel_zeilen(tmp, conf))
    ziel = bibel.ORDNER / f"{schluessel}.txt.gz"
    ziel.write_bytes(gzip.compress(("\n".join(zeilen) + "\n").encode("utf-8"), mtime=0))
    eigene = []
    for z in zeilen:
        m = re.match(r"(\S+) (\d+):(\d+) (.*)", z)
        eigene.append((m.group(1), int(m.group(2)), int(m.group(3)), m.group(4)))
    zu = zuordnung(eigene)
    zdatei = bibel.ORDNER / f"{schluessel}_zuordnung.txt.gz"
    if zu:
        zdatei.write_bytes(gzip.compress(("\n".join(zu) + "\n").encode("utf-8"), mtime=0))
    elif zdatei.exists():
        zdatei.unlink()
    print(f"{schluessel}: {len(zeilen)} Verse, {len(zu)} abweichend gezählt ({conf.get('DistributionLicense')})")


if __name__ == "__main__":
    args = sys.argv[1:]
    zip_ordner = args.pop(0) if args and Path(args[0]).is_dir() else None
    for s in args or MODULE:
        holen(s, zip_ordner)
