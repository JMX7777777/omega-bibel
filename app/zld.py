"""SWORD-Wörterbuch im zLD-Format lesen (z. B. Griechisch-Strong-Lexikon von Gerhard Kautz).

Aufbau (SWORD zLD): dict.idx = je Eintrag (Offset, Länge) in dict.dat; dort steht der Schlüssel, Zeilenende, dann
(Block-Nummer, Eintrag im Block). dict.zdx = je Block (Offset, Länge) in dict.zdt; der Block ist zlib-gepackt:
Anzahl N, dann N mal (Offset, Länge) relativ zum Blockanfang, Einträge mit 0-Byte am Ende.
"""
import re
import struct
import zlib
from pathlib import Path


def _sauber(t):
    t = re.sub(r"<lb\s*/>", "\n", t)
    t = re.sub(r"<[^>]*>", "", t)
    t = re.sub(r"[ \t]+", " ", t)
    return re.sub(r"\n\s*\n+", "\n", t).strip()


def eintraege(ordner, praefix="dict"):
    """-> {Schlüssel: Text ohne Markup}, z. B. {"00025": "ἀγαπάω ag-ap-ah'-o ... I.) lieben ..."}"""
    o = Path(ordner)
    idx, dat = (o / f"{praefix}.idx").read_bytes(), (o / f"{praefix}.dat").read_bytes()
    zdx, zdt = (o / f"{praefix}.zdx").read_bytes(), (o / f"{praefix}.zdt").read_bytes()
    bloecke, out = {}, {}
    for i in range(len(idx) // 8):
        off, laenge = struct.unpack("<II", idx[i * 8:i * 8 + 8])
        roh = dat[off:off + laenge]
        schluessel, _, rest = roh.partition(b"\n")
        if len(rest) < 8:
            continue
        blk, nr = struct.unpack("<II", rest[:8])
        if blk not in bloecke:
            if blk * 8 + 8 > len(zdx):
                continue
            bo, bl = struct.unpack("<II", zdx[blk * 8:blk * 8 + 8])
            try:
                bloecke[blk] = zlib.decompress(zdt[bo:bo + bl])
            except zlib.error:
                bloecke[blk] = b""
        b = bloecke[blk]
        if len(b) < 12 + nr * 8:
            continue
        eo, el = struct.unpack("<II", b[4 + nr * 8:12 + nr * 8])
        text = b[eo:eo + el].rstrip(b"\0").decode("utf-8", "replace")
        out[schluessel.strip().decode("utf-8", "replace")] = _sauber(text)
    return out
