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
    tid, st = next((x["id"], s) for x in alle for s in x["stellen"] if s[3] != s[1])
    v = next(v for v in bibel.thema(tid, "luther")["verse"] if v["code"] == st[0] and v["kap"] == st[1] and v["vers"] == st[2] and v["stimmen"] == st[5])
    assert v["stelle"].endswith(f"{st[1]},{st[2]}-{st[3]},{st[4]}")


def test_server_aktionen():
    assert server.AKTIONEN["bibel_themen"]({"text": "Liebe"})["themen"]
    assert server.AKTIONEN["bibel_thema"]({"id": "love", "uebersetzung": "menge"})["verse"]


def test_seite_hat_thema_knopf():
    html = (Path(__file__).resolve().parent.parent / "app" / "omega.html").read_text(encoding="utf-8")
    assert 'id="bbThema"' in html and '"bibel_themen"' in html and '"bibel_thema"' in html
    ueber = (Path(__file__).resolve().parent.parent / "app" / "ueber.html").read_text(encoding="utf-8")
    assert "Topical Bible" in ueber


def test_englischer_name_nur_am_wortanfang():
    # „Angs“ fand „gangs“ (Nutzertest 25.12.2026)
    assert "gangs" not in [t["id"] for t in bibel.themen_suche("Angs")]
