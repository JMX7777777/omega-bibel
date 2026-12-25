"""Baut app/daten/bibel/themen.json.gz aus der OpenBible.info Topical Bible (CC BY 4.0).

Übernommen wird nur, welche Bibelstellen zu welchem Thema gehören (mit Stimmen) – nie fremder Bibeltext.
Deutsche Namen: tools/themen_de_hand.tsv (von Hand) vor tools/themen_de_or.tsv (OpenRouter-Gratismodell)
vor tools/themen_de_ki.tsv (lokale KI, Ollama).

    python tools/themen_holen.py uebersetzen <topic-votes.txt>   # fehlende Namen mit Ollama (wiederaufnehmbar)
    python tools/themen_holen.py bauen <topic-votes.txt>
Quelle: https://a.openbible.info/data/topic-votes.txt
"""
import gzip
import json
import sys
import urllib.request
from pathlib import Path

WURZEL = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(WURZEL / "app"))
import bibel  # noqa: E402

HAND = WURZEL / "tools" / "themen_de_hand.tsv"
KI = WURZEL / "tools" / "themen_de_ki.tsv"
OR = WURZEL / "tools" / "themen_de_or.tsv"        # OpenRouter-Gratismodell: übersetzt bzw. prüft die lokale KI
ZIEL = WURZEL / "app" / "daten" / "bibel" / "themen.json.gz"
ANZAHL = 2500
STELLEN = 20
CODES = [c for c, _ in bibel.BUECHER]


def _vers(vid):
    """'19034017' -> ('PSA', 34, 17)"""
    return CODES[int(vid[:2]) - 1], int(vid[2:5]), int(vid[5:])


def stimmen_lesen(quelle):
    """-> {thema: [(stimmen, start, ende), ...]} nur Einträge mit Stimmen > 0"""
    out = {}
    for z in Path(quelle).read_text(encoding="utf-8").splitlines()[1:]:
        t = z.split("\t")
        if len(t) < 4 or not t[3].lstrip("-").isdigit() or int(t[3]) <= 0:
            continue
        out.setdefault(t[0].strip(), []).append((int(t[3]), t[1], t[2] or t[1]))
    return out


def beste(alle):
    rang = sorted(alle, key=lambda k: (-sum(s for s, _, _ in alle[k]), k))
    return rang[:ANZAHL]


def namen_lesen(datei):
    out = {}
    if datei.exists():
        for z in datei.read_text(encoding="utf-8").splitlines():
            if z.startswith("#") or "\t" not in z:
                continue
            en, de = z.split("\t", 1)
            namen = [n.strip() for n in de.split("|") if n.strip()]
            if namen:
                out[en.strip()] = namen
    return out


def bauen(quelle):
    alle = stimmen_lesen(quelle)
    hand, ki, orr = namen_lesen(HAND), namen_lesen(KI), namen_lesen(OR)
    liste = []
    for k in beste(alle):
        eintraege = sorted(alle[k], key=lambda e: -e[0])[:STELLEN]
        stellen = []
        for s, a, b in eintraege:
            try:
                c1, k1, v1 = _vers(a)
                c2, k2, v2 = _vers(b)
            except (ValueError, IndexError):
                continue
            if c2 != c1:
                k2, v2 = k1, v1
            stellen.append([c1, k1, v1, k2, v2, s])
        if stellen:
            liste.append({"id": k, "de": hand.get(k) or orr.get(k) or ki.get(k) or [k], "stimmen": sum(e[0] for e in alle[k]),
                          "stellen": stellen})
    liste.sort(key=lambda x: -x["stimmen"])
    vergeben = set()
    for x in sorted(liste, key=lambda x: x["id"] not in hand):   # doppelter Name -> englisch dazu (Hand-Liste zuerst)
        if x["de"][0].lower() in vergeben:
            x["de"][0] = f"{x['de'][0]} ({x['id']})"
        vergeben.add(x["de"][0].lower())
    ZIEL.write_bytes(gzip.compress(json.dumps(liste, ensure_ascii=False, separators=(",", ":")).encode("utf-8")))
    print(len(liste), "Themen,", sum(1 for x in liste if x["id"] in hand), "von Hand,",
          sum(1 for x in liste if x["id"] not in hand and x["id"] in orr), "OpenRouter,",
          sum(1 for x in liste if x["id"] not in hand and x["id"] not in orr and x["id"] in ki), "lokale KI")


def _ollama(themen):
    frage = ("Du bist ein deutscher Theologe. Übersetze jedes englische Stichwort aus einer Themen-Bibel in ein kurzes, "
             "natürliches deutsches Stichwort, wie es in einer deutschen Bibel-Konkordanz stünde. Beispiel: "
             "\"helping others\" -> \"Anderen helfen\", \"gods love\" -> \"Gottes Liebe\".\n"
             "Gib ein JSON-Objekt zurück: Schlüssel = englisches Stichwort genau wie gegeben, Wert = Deutsch.\n\n"
             + json.dumps(themen, ensure_ascii=False))
    daten = json.dumps({"model": "qwen3.5:4b", "prompt": frage, "stream": False, "think": False, "format": "json",
                        "options": {"temperature": 0.1}}).encode("utf-8")
    anfrage = urllib.request.Request("http://localhost:11434/api/generate", daten, {"Content-Type": "application/json"})
    with urllib.request.urlopen(anfrage, timeout=900) as r:
        antwort = json.loads(r.read().decode("utf-8")).get("response", "")
    try:
        roh = json.loads(antwort)
    except ValueError:
        return {}
    if not isinstance(roh, dict):
        return {}
    return {k: str(v).strip().replace("|", "/").replace("\t", " ") for k, v in roh.items()
            if k in themen and isinstance(v, str) and v.strip()}


def uebersetzen(quelle, block=25):
    alle = stimmen_lesen(quelle)
    fertig = set(namen_lesen(HAND)) | set(namen_lesen(KI))
    offen = [k for k in beste(alle) if k not in fertig]
    print(len(offen), "offen", flush=True)
    if not KI.exists():
        KI.write_text("# Englisches Thema\tDeutsch (lokale KI qwen3.5:4b, ungeprüft; eigene Arbeit, CC BY-SA 4.0)\n",
                      encoding="utf-8")
    for i in range(0, len(offen), block):
        teil = offen[i:i + block]
        try:
            neu = _ollama(teil)
        except (OSError, ValueError) as e:
            print("Ollama-Fehler:", e, flush=True)
            continue
        with KI.open("a", encoding="utf-8") as f:
            for k in teil:
                if k in neu:
                    f.write(f"{k}\t{neu[k]}\n")
        print(f"{i + len(teil)}/{len(offen)}: {len(neu)} übersetzt", flush=True)


if __name__ == "__main__":
    {"bauen": bauen, "uebersetzen": uebersetzen}[sys.argv[1]](sys.argv[2])
