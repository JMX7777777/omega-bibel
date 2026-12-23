"""Verszählung einer Bibel auf die Luther-Zählung abgleichen (Ausrichtung über gemeinsame Wörter je Buch)."""
import re

import bibel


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
