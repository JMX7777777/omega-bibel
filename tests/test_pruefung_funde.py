"""Funde aus der Abschluss-Prüfung (23.12.2026) – jeder Test war vor der Korrektur rot."""
import http.client
import json
import socket
import sys
from pathlib import Path

import pytest

import bibel
import bibliothek
import schule
import server

WURZEL = Path(__file__).resolve().parent.parent


def _anmelden(srv, url):
    port = srv.server_address[1]
    c = http.client.HTTPConnection("127.0.0.1", port, timeout=30)
    c.request("GET", url.split(str(port), 1)[1])
    r = c.getresponse(); r.read()
    return r.getheader("Set-Cookie").split(";")[0]


def _post(port, aktion, daten, cookie):
    c = http.client.HTTPConnection("127.0.0.1", port, timeout=60)
    c.request("POST", "/api/" + aktion, json.dumps(daten), {"Content-Type": "application/json", "Cookie": cookie})
    r = c.getresponse()
    return r.status, json.loads(r.read())


# 1: Nebeneinander über den Server
def test_parallel_ueber_server():
    srv, url = server.starten()
    try:
        ck = _anmelden(srv, url)
        st, d = _post(srv.server_address[1], "bibel_parallel", {"code": "JOH", "kapitel": 3}, ck)
        assert st == 200 and "error" not in d, d
        assert "Welt" in json.dumps(d, ensure_ascii=False)
    finally:
        srv.shutdown(); srv.server_close()


# 2: zweites Fenster darf das Cookie des ersten nicht überschreiben (Cookies gelten für alle Ports)
def test_cookie_name_je_port():
    a, ua = server.starten()
    b, ub = server.starten()
    try:
        ca, cb = _anmelden(a, ua), _anmelden(b, ub)
        assert ca.split("=")[0] != cb.split("=")[0]
        beide = ca + "; " + cb                      # so schickt der gemeinsame Browser-Speicher beide
        assert _post(a.server_address[1], "bibel_inhalt", {}, beide)[0] == 200
        assert _post(b.server_address[1], "bibel_inhalt", {}, beide)[0] == 200
    finally:
        for s in (a, b):
            s.shutdown(); s.server_close()


# 3: fester Wunsch-Port, damit Einstellungen (localStorage je Port) beim nächsten Start bleiben
def test_wunsch_port_und_kein_doppelter_port():
    a, _ = server.starten()
    b, _ = server.starten()
    try:
        assert a.server_address[1] == server.WUNSCH_PORT
        assert b.server_address[1] != a.server_address[1]
    finally:
        for s in (a, b):
            s.shutdown(); s.server_close()


# 4: Lizenz-Prüfung muss NC/ND erkennen, auch mit Bindestrich
@pytest.mark.parametrize("lizenz", ["CC BY-NC 4.0", "CC BY-NC-SA 4.0", "cc by-nc-nd 4.0", "CC BY-ND 4.0",
                                    "CC BY 4.0 (nicht kommerziell)", "Copyrighted; Free non-commercial distribution"])
def test_pruefen_erkennt_unfreie(lizenz):
    sys.path.insert(0, str(WURZEL / "tools"))
    import pruefen
    assert not pruefen._frei(lizenz)


@pytest.mark.parametrize("lizenz", ["Gemeinfrei", "CC0 1.0", "CC BY 4.0", "CC BY-SA 4.0", "Eigene Arbeit",
                                    "Gemeinfrei (laut CrossWire)"])
def test_pruefen_laesst_freie_durch(lizenz):
    sys.path.insert(0, str(WURZEL / "tools"))
    import pruefen
    assert pruefen._frei(lizenz)


# 5: Teil-Bibel ohne das gerade gelesene Buch -> erstes vorhandenes Buch statt alter Text
def test_teilbibel_fallback_in_seite():
    t = (WURZEL / "app" / "omega.html").read_text(encoding="utf-8")
    assert "// Buch fehlt in dieser Bibel" in t


# 6: Lektionen aus fremden KIs: zu lang / falsche Form -> Meldung bzw. aufgeräumt, nie 500
def test_lektion_zu_lang():
    r = schule.lektion_einfuegen('{"titel": "a"} ' + "x" * (schule.MAX_EINFUEGEN + 10))
    assert "zu lang" in r["error"]


def test_lektion_falsche_form_wird_aufgeraeumt():
    roh = json.dumps({"titel": ["Johannes", 3], "abschnitte": ["a", None, {"ueberschrift": 5}],
                      "anwendung": "nur ein Satz", "zeitplan": [{"minuten": "10", "teil": None}],
                      "grundtext": [{"wort": "x", "strong": 5}], "arbeitsblatt": "kaputt", "folien": ["Folie 1"]})
    r = schule.lektion_einfuegen(roh)
    assert "id" in r, r
    lek = schule.lektion_laden(r["id"])["lektion"]
    assert isinstance(lek["titel"], str) and lek["anwendung"] == ["nur ein Satz"]
    assert all(isinstance(a, dict) for a in lek["abschnitte"]) and lek["zeitplan"][0]["minuten"] == 10
    assert isinstance(lek["arbeitsblatt"], dict) and lek["folien"][0]["titel"] == "Folie 1"
    for art in ("lektion", "arbeitsblatt", "folien"):
        assert "html" in schule.datei(r["id"], art)


# 7: abgebrochener Download -> verständliche Meldung
def test_abgebrochener_download(monkeypatch):
    import module
    def bricht_ab(mod_id):
        raise http.client.IncompleteRead(b"x", 100)
    monkeypatch.setattr(module, "_herunterladen", bricht_ab)
    assert module.holen("GerKingComments", True)["error"].startswith("Der Download wurde abgebrochen")


def test_modul_bei_crosswire_weg(monkeypatch):
    import module
    import urllib.error
    def weg(mod_id):
        raise urllib.error.HTTPError("u", 404, "Not Found", {}, None)
    monkeypatch.setattr(module, "_herunterladen", weg)
    assert "nicht mehr" in module.holen("GerKingComments", True)["error"]


# Datenverlust: gesperrte Datei darf beim nächsten Speichern nicht leer überschrieben werden
def test_gesperrte_datei_wird_nicht_ueberschrieben(monkeypatch):
    bibel.notiz_setzen("JOH", 3, 16, "erste Notiz", ue="luther")
    echt = Path.read_text
    def gesperrt(self, *a, **k):
        if self.name == bibel.NOTIZ_DATEI.name:
            raise PermissionError("vom anderen Fenster gesperrt")
        return echt(self, *a, **k)
    monkeypatch.setattr(__import__("time"), "sleep", lambda s: None)
    monkeypatch.setattr(Path, "read_text", gesperrt)
    with pytest.raises(OSError):
        bibel.notiz_setzen("JOH", 3, 17, "zweite", ue="luther")
    monkeypatch.setattr(Path, "read_text", echt)
    assert any("erste Notiz" in json.dumps(n, ensure_ascii=False) for n in bibel.notizen("JOH", 3, ue="luther"))


def test_versfeld_scrollbar_und_einfuegefeld_sichtbar():
    # Nutzertest 23.12.2026: in einem niedrigen Fenster lag „Speichern“ unerreichbar unter dem Fensterrand,
    # und das Einfüge-Feld öffnete sich außerhalb des Sichtbaren
    s = (Path(__file__).resolve().parents[1] / "app" / "omega.html").read_text(encoding="utf-8")
    regel = s.split("#bbMark.offen{", 1)[1].split("}", 1)[0]
    assert "overflow-y:auto" in regel and "max-height" in regel
    ein = s.split("function kiEinfuegen", 1)[1].split("\n}", 1)[0]
    assert "scrollIntoView" in ein
