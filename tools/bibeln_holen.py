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

MODULE = {"elb1871": "GerElb1871", "elb1905": "GerElb1905", "textbibel": "GerTextbibel", "tafel": "GerTafel",
          "zuercher": "GerZurcher", "albrecht": "GerAlbrecht", "luther1545": "GerBoLut", "reinhardt": "GerReinhardt",
          "allioli": "GerAllioli1839", "gruenewald": "GerGruenewald", "offenebibel": "GerOffBiSt"}
ERLAUBT = ("Public Domain", "Creative Commons: BY-SA 4.0")
URL = "https://www.crosswire.org/ftpmirror/pub/sword/packages/rawzip/{}.zip"


def _woerter(t):
    return {w[:5] for w in re.findall(r"[a-zäöüß]{3,}", t.lower())}


def _ausrichten(a, b, band=150):
    """a, b: Listen von Wortmengen. -> Paare (i, j) der 1:1-Zuordnung (Needleman-Wunsch im Band)."""
    n, m = len(a), len(b)
    band = max(band, abs(n - m) + 20)
    LUECKE = -0.15
    best = {(0, 0): (0.0, None)}

    def sim(i, j):
        x, y = a[i], b[j]
        return len(x & y) / len(x | y) if x and y else 0.0
    for i in range(n + 1):
        lo, hi = max(0, i - band), min(m, i + band)
        for j in range(lo, hi + 1):
            if i == 0 and j == 0:
                continue
            kand = []
            if i > 0 and j > 0 and (i - 1, j - 1) in best:
                kand.append((best[(i - 1, j - 1)][0] + sim(i - 1, j - 1), (i - 1, j - 1)))
            if i > 0 and (i - 1, j) in best:
                kand.append((best[(i - 1, j)][0] + LUECKE, (i - 1, j)))
            if j > 0 and (i, j - 1) in best:
                kand.append((best[(i, j - 1)][0] + LUECKE, (i, j - 1)))
            if kand:
                best[(i, j)] = max(kand, key=lambda k: k[0])
    paare, p = [], (n, m)
    while p and p != (0, 0):
        _, q = best[p]
        if q and q[0] == p[0] - 1 and q[1] == p[1] - 1:
            paare.append(q)
        p = q
    return paare[::-1]


def zuordnung(eigene):
    """eigene: Liste von (code, kap, vers, text) -> Zeilen "CODE k:v<TAB>CODE k:v" (nur Abweichungen von Luther)."""
    luther = bibel.laden(uebersetzung="luther")
    zeilen = []
    for code, _ in bibel.BUECHER:
        lv = [v for v in luther if v["buch"] == code]
        ev = [v for v in eigene if v[0] == code]
        if not ev or not lv:
            continue
        paare = _ausrichten([_woerter(v[3]) for v in ev], [_woerter(v["text"]) for v in lv])
        zu = dict(paare)
        naechster = None
        for i in range(len(ev) - 1, -1, -1):      # Verse ohne Partner (z. B. Psalm-Überschrift) an den nächsten hängen
            if i in zu:
                naechster = zu[i]
            else:
                zu[i] = naechster if naechster is not None else len(lv) - 1
        for i, v in enumerate(ev):
            z = lv[zu[i]]
            if (v[1], v[2]) != (z["kapitel"], z["vers"]):
                zeilen.append(f"{code} {v[1]}:{v[2]}\t{code} {z['kapitel']}:{z['vers']}")
    return zeilen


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
