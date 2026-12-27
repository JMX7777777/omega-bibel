"""Thema-Suche (25.12.2026): OpenBible Topical Bible (CC BY 4.0) mit deutschen Namen."""
import gzip
import json
from pathlib import Path

DATEI = Path(__file__).resolve().parent.parent / "app" / "daten" / "bibel" / "themen.json.gz"


def _themen():
    return json.loads(gzip.decompress(DATEI.read_bytes()).decode("utf-8"))


def test_themen_datei():
    t = _themen()
    assert 2000 <= len(t) <= 2500
    d = next(x for x in t if x["id"] == "depression")
    assert d["de"][0] == "Depression"
    assert d["stellen"][0][:5] == ["PSA", 34, 17, 34, 18]
    assert all(x["de"] and x["de"][0] for x in t)
    assert all(1 <= len(x["stellen"]) <= 20 for x in t)
    assert [x["stimmen"] for x in t] == sorted((x["stimmen"] for x in t), reverse=True)


import bibel  # noqa: E402
import server  # noqa: E402


def test_suche_umlaute_und_gross():
    for eingabe in ("müdigkeit", "MUDIGKEIT", "Muedigkeit"):
        ids = [t["id"] for t in bibel.themen_suche(eingabe)]
        assert "weariness" in ids, eingabe


def test_suche_englisch_und_deutsch():
    assert bibel.themen_suche("depression")[0]["id"] == "depression"
    assert bibel.themen_suche("Liebe")[0]["id"] == "love"
    assert bibel.themen_suche("Trauer")[0]["id"] == "grief"      # Hauptname vor Synonym
    t = bibel.themen_suche("Angst")[0]
    assert set(t) >= {"id", "name", "en", "n"} and t["n"] >= 1


def test_suche_leer():
    assert bibel.themen_suche("") == []
    assert bibel.themen_suche("   ") == []


def test_thema_verse_und_verwandt():
    t = bibel.thema("depression", "luther")
    assert t["name"] == "Depression" and t["en"] == "depression"
    assert t["verse"][0]["stelle"] == "Psalm 34,17-18"
    assert t["verse"][0]["text"]
    assert t["verwandt"] and all(v["id"] != "depression" for v in t["verwandt"])


def test_thema_unbekannt():
    assert "error" in bibel.thema("gibt es nicht")


def test_thema_teilbibel_ohne_leere_verse():
    t = bibel.thema("depression", "offenebibel")
    assert all(v["text"].strip() for v in t["verse"])


def test_thema_bereich_ueber_kapitelgrenze():
    import gzip as _g, json as _j
    alle = _j.loads(_g.decompress(DATEI.read_bytes()).decode("utf-8"))
    def erste(x, s):
        return next(t for t in x["stellen"] if t[:3] == s[:3]) is s
    tid, st = next((x["id"], s) for x in alle for s in x["stellen"] if s[3] == s[1] + 1 and erste(x, s))
    v = next(v for v in bibel.thema(tid, "luther")["verse"] if v["code"] == st[0] and v["kap"] == st[1] and v["vers"] == st[2] and v["stimmen"] == st[5])
    assert v["stelle"].endswith(f"{st[1]},{st[2]}-{st[3]},{st[4]}")


def test_server_aktionen():
    assert server.AKTIONEN["bibel_themen"]({"text": "Liebe"})["themen"]
    assert server.AKTIONEN["bibel_thema"]({"id": "love", "uebersetzung": "menge"})["verse"]


def test_seite_hat_thema_knopf():
    html = (Path(__file__).resolve().parent.parent / "app" / "omega.html").read_text(encoding="utf-8")
    assert 'data-r="thema"' in html and '"bibel_themen"' in html and '"bibel_thema"' in html
    ueber = (Path(__file__).resolve().parent.parent / "app" / "ueber.html").read_text(encoding="utf-8")
    assert "Topical Bible" in ueber


def test_englischer_name_nur_am_wortanfang():
    # „Angs“ fand „gangs“ (Nutzertest 25.12.2026)
    assert "gangs" not in [t["id"] for t in bibel.themen_suche("Angs")]


def test_keine_doppelten_startverse():
    for tid in ("fear", "babylon"):
        starts = [(v["code"], v["kap"], v["vers"]) for v in bibel.thema(tid, "luther")["verse"]]
        assert len(starts) == len(set(starts)), tid


def test_riesenbereich_wird_einzelvers():
    alle = _themen()
    tid, st = next((x["id"], s) for x in alle for s in x["stellen"] if s[3] - s[1] > 1)
    namen = [v["stelle"] for v in bibel.thema(tid, "luther")["verse"]]
    assert not any(n.endswith(f"-{st[3]},{st[4]}") for n in namen)


def test_laden_kaputte_datei_und_parallel(tmp_path, monkeypatch):
    import threading
    (tmp_path / "themen.json.gz").write_bytes(gzip.compress(b"[]")[:10])     # abgeschnitten
    monkeypatch.setattr(bibel, "ORDNER", tmp_path)
    bibel._TH.clear()
    assert bibel.themen_suche("Liebe") == []
    monkeypatch.undo()
    bibel._TH.clear()
    fehler = []
    def suche():
        try:
            bibel.themen_suche("Liebe")
        except Exception as e:      # noqa: BLE001
            fehler.append(e)
    th = [threading.Thread(target=suche) for _ in range(8)]
    [t.start() for t in th]; [t.join() for t in th]
    assert not fehler


def test_seite_thema_ohne_wettlauf_und_enter():
    # Prüfer-Funde 25.12.2026: veraltete Antworten, nachlaufender Timer, Enter machte Wortsuche
    html = (Path(__file__).resolve().parent.parent / "app" / "omega.html").read_text(encoding="utf-8")
    assert "function bbThemaAus()" in html and "clearTimeout(bbThemaWarte)" in html
    assert "nr !== BB.thNr" in html and '$("#thErg") || g' not in html
    assert 'if (e.key === "Enter") bbLos();' in html and "bbLos = () =>" in html and "BB.themaModus && !" in html
    assert "data-id=" in html


def test_kurze_eingabe_nicht_mitten_im_wort():
    assert "Buße" not in [t["name"] for t in bibel.themen_suche("ß")]      # „ss“ nur mitten im Wort


def test_namen_eindeutig():
    t = {x["id"]: x["de"][0] for x in _themen()}
    assert t["grief"] == "Trauer"            # Hand-Übersetzung gewinnt gegen KI-Namen
    namen = [x["de"][0].lower() for x in _themen()]
    assert len(namen) == len(set(namen))


def test_openrouter_namen_vor_lokaler_ki():
    tsv = Path(__file__).resolve().parent.parent / "tools" / "themen_de_or.tsv"
    zeilen = [z.split("\t") for z in tsv.read_text(encoding="utf-8").splitlines() if z and not z.startswith("#")]
    hand = {z.split("\t")[0] for z in (tsv.parent / "themen_de_hand.tsv").read_text(encoding="utf-8").splitlines()}
    t = {x["id"]: x["de"][0] for x in _themen()}
    ki = dict(z.split("\t", 1) for z in (tsv.parent / "themen_de_ki.tsv").read_text(encoding="utf-8").splitlines()
              if "\t" in z and not z.startswith("#"))
    en, de = next(z for z in zeilen if z[0] not in hand and z[0] in t and ki.get(z[0]) and ki[z[0]] != z[1])
    assert t[en].startswith(de.split("|")[0])
