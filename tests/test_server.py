"""Lokaler Server: nur mit Einmal-Schlüssel, nur 127.0.0.1, zwei Fenster gleichzeitig möglich."""
import http.client
import json

import pytest

import server


def _req(port, methode, pfad, body=None, cookie=None):
    c = http.client.HTTPConnection("127.0.0.1", port, timeout=30)
    kopf = {"Content-Type": "application/json"} if body is not None else {}
    if cookie:
        kopf["Cookie"] = cookie
    c.request(methode, pfad, json.dumps(body) if body is not None else None, kopf)
    r = c.getresponse()
    return r.status, dict(r.getheaders()), r.read()


@pytest.fixture
def laufend():
    srv, url = server.starten()
    port = srv.server_address[1]
    yield port, url[url.index(str(port)) + len(str(port)):]
    srv.shutdown(); srv.server_close()


def _anmelden(port, pfad):
    st, kopf, _ = _req(port, "GET", pfad)
    assert st == 302 and kopf["Location"] == "/"
    return kopf["Set-Cookie"].split(";")[0]


def test_ohne_schluessel_401(laufend):
    port, _ = laufend
    assert _req(port, "POST", "/api/bibel_inhalt", {})[0] == 401
    assert _req(port, "GET", "/")[0] == 401


def test_schluessel_einmalig(laufend):
    port, pfad = laufend
    _anmelden(port, pfad)
    assert _req(port, "GET", pfad)[0] == 403
    assert _req(port, "GET", "/start?t=falsch")[0] == 403


def test_aktion_mit_cookie(laufend):
    port, pfad = laufend
    ck = _anmelden(port, pfad)
    st, _, b = _req(port, "POST", "/api/bibel_inhalt", {}, ck)
    d = json.loads(b)
    assert st == 200 and len(d["buecher"]) == 66 and d["uebersetzung"] == "walter"
    st, _, b = _req(port, "POST", "/api/bibel_kapitel", {"code": "JOH", "kapitel": 3}, ck)
    assert "Gott" in json.loads(b)["verse"][15]["text"]


def test_zwei_server_gleichzeitig():
    a, ua = server.starten()
    b, ub = server.starten()
    try:
        assert a.server_address[1] != b.server_address[1]
        for srv, url in ((a, ua), (b, ub)):
            port = srv.server_address[1]
            ck = _anmelden(port, url[url.index(str(port)) + len(str(port)):])
            assert _req(port, "POST", "/api/bibel_inhalt", {}, ck)[0] == 200
    finally:
        a.shutdown(); a.server_close()
        b.shutdown(); b.server_close()


def test_unbekannte_aktion_404(laufend):
    port, pfad = laufend
    ck = _anmelden(port, pfad)
    assert _req(port, "POST", "/api/gibtsnicht", {}, ck)[0] == 404
    assert _req(port, "POST", "/api/bibel_uebersetzen", {}, ck)[0] == 404     # Walter-Funktion gibt es hier nicht


def test_fassungen_mit_gruppen(laufend):
    port, pfad = laufend
    ck = _anmelden(port, pfad)
    d = json.loads(_req(port, "POST", "/api/bibel_inhalt", {}, ck)[2])
    gruppen = {f[0]: f[2] for f in d["fassungen"]}
    assert gruppen["zuercher"] == "heute" and gruppen["elb1905"] == "klassisch" and gruppen["allioli"] == "katholisch"


def test_zu_grosse_anfrage_413(laufend):
    port, pfad = laufend
    ck = _anmelden(port, pfad)
    c = http.client.HTTPConnection("127.0.0.1", port, timeout=30)
    c.putrequest("POST", "/api/bibel_inhalt")
    c.putheader("Cookie", ck)
    c.putheader("Content-Length", str(30 * 1024 * 1024))
    c.endheaders()
    assert c.getresponse().status == 413


def test_module_aktionen(laufend):
    port, pfad = laufend
    ck = _anmelden(port, pfad)
    d = json.loads(_req(port, "POST", "/api/module_liste", {}, ck)[2])
    assert {m["id"] for m in d["module"]} >= {"GerKingComments", "GerStrongsGreek"}
    d = json.loads(_req(port, "POST", "/api/module_holen", {"id": "GerKingComments"}, ck)[2])
    assert "Lizenz" in d["error"]          # ohne Bestätigung nichts laden
