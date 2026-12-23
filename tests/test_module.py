"""Zusatz-Module, die der Nutzer selbst bei CrossWire lädt (nicht im Projekt, nur persönlich)."""
import sys
import urllib.error
import urllib.request
from pathlib import Path

import pytest

import bibel
import bibliothek
import module
import orte

CACHE = Path(__file__).resolve().parent.parent / "ausgabe" / "testmodule"


def _zip(mod_id):
    """Echtes Modul einmal laden und im (ignorierten) Ordner ausgabe/ merken; offline -> Test überspringen."""
    CACHE.mkdir(parents=True, exist_ok=True)
    p = CACHE / f"{mod_id}.zip"
    if not p.exists():
        try:
            p.write_bytes(urllib.request.urlopen(module.URL.format(mod_id), timeout=120).read())
        except OSError:
            pytest.skip("offline")
    return p.read_bytes()


@pytest.fixture
def aus_cache(monkeypatch):
    monkeypatch.setattr(module, "_herunterladen", lambda mod_id: _zip(mod_id))


def test_katalog():
    ids = {m["id"] for m in module.KATALOG}
    assert ids == {"GerKingComments", "GerStrongsGreek", "GerSch", "GerNeUe", "GerLeoNA28"}
    for m in module.liste():
        assert m["titel"] and m["lizenz"] and m["installiert"] in (True, False)


def test_ohne_bestaetigung_fehler():
    r = module.holen("GerKingComments", False)
    assert "Lizenz" in r["error"]
    assert not (orte.nutzer("module") / "GerKingComments").exists()


def test_unbekanntes_modul():
    assert "error" in module.holen("../../Windows", True)


def test_offline_nichts_bleibt_liegen(monkeypatch):
    def kaputt(*a, **k):
        raise urllib.error.URLError("kein Netz")
    monkeypatch.setattr(urllib.request, "urlopen", kaputt)
    r = module.holen("GerKingComments", True)
    assert r["error"].startswith("Keine Verbindung zu CrossWire")
    assert not (orte.nutzer("module") / "GerKingComments").exists()


def test_kingcomments_laden_und_entfernen(aus_cache):
    assert module.holen("GerKingComments", True) == {"ok": True}
    k = [x for x in bibliothek.kommentare("JOH", 3, 16, "luther") if x["id"] == "GerKingComments"]
    assert k and k[0]["sprache"] == "de" and len(k[0]["text"]) > 50
    assert "persönlich" in k[0]["lizenz"]
    assert any(m["id"] == "GerKingComments" and m["installiert"] for m in module.liste())
    assert module.entfernen("GerKingComments") == {"ok": True}
    assert not [x for x in bibliothek.kommentare("JOH", 3, 16, "luther") if x["id"] == "GerKingComments"]


def test_strong_lexikon(aus_cache):
    assert module.holen("GerStrongsGreek", True) == {"ok": True}
    r = bibel.lexikon("G0025", "luther")
    assert "lieben" in r["kautz"]
    assert "<" not in r["kautz"]
    module.entfernen("GerStrongsGreek")
    assert not bibel.lexikon("G0025", "luther").get("kautz")


def test_bibel_modul(aus_cache):
    assert module.holen("GerNeUe", True) == {"ok": True}
    assert bibel.FASSUNGEN["GerNeUe"]["gruppe"] == "selbst geladen"
    j = [v["text"] for v in bibel.laden(uebersetzung="GerNeUe") if (v["buch"], v["kapitel"], v["vers"]) == ("JOH", 3, 16)]
    assert j and "Welt" in j[0]
    module.entfernen("GerNeUe")
    assert "GerNeUe" not in bibel.FASSUNGEN


def test_pruefen_ignoriert_nutzerordner():
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))
    import pruefen
    assert pruefen.unbekannte_dateien(Path(__file__).resolve().parent.parent) == []
