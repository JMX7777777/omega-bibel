"""Oberfläche omega.html: ohne Walter-Reste, mit EN|DE-Schalter, gültiges JavaScript, wird ausgeliefert."""
import re
import shutil
import subprocess
from pathlib import Path

import pytest

SEITE = Path(__file__).resolve().parent.parent / "app" / "omega.html"


def _text():
    return SEITE.read_text(encoding="utf-8")


def test_seite_ohne_walter_reste():
    t = _text()
    for rest in ("bibel_uebersetzen", "obAntwort", "serviceWorker", "Walter übersetzt", "/api/handy/", "fingerBestaetigen",
                 "schule_omega", "schule_nacht", "zeigeLogin"):
        assert rest not in t, rest


def test_seite_zeigt_fakten_statt_kommentare():
    t = _text()
    assert 'data-a="hg"' in t and "bbHintergrund" in t and "Omega-Bibel" in t
    for rest in ("bbKommentar", "bibel_kommentare", "Easton", "Ussher", "kiEinfuegen", "omega_sprache", "Watson"):
        assert rest not in t, rest


def test_js_syntax():
    if not shutil.which("node"):
        pytest.skip("node fehlt")
    import tempfile
    js = Path(tempfile.mkdtemp(prefix="omega-js-")) / "seite.js"     # ohne tmp_path: der war unter Windows einmal gesperrt
    js.write_text("\n;\n".join(re.findall(r"<script>(.*?)</script>", _text(), re.S)), encoding="utf-8")
    r = subprocess.run(["node", "--check", str(js)], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr


def test_alle_aufgerufenen_aktionen_gibt_es():
    import server
    aufrufe = set(re.findall(r'hx\("([a-z_]+)"', _text()))
    assert aufrufe and aufrufe <= set(server.AKTIONEN), aufrufe - set(server.AKTIONEN)


def test_seite_wird_ausgeliefert():
    import http.client
    import server
    srv, url = server.starten()
    port = srv.server_address[1]
    try:
        c = http.client.HTTPConnection("127.0.0.1", port)
        c.request("GET", url.split(str(port))[1])
        r = c.getresponse(); r.read()
        ck = r.getheader("Set-Cookie").split(";")[0]
        c.request("GET", "/", headers={"Cookie": ck})
        r = c.getresponse()
        assert r.status == 200 and r.getheader("Content-Type").startswith("text/html") and b"Omega-Bibel" in r.read()
    finally:
        srv.shutdown(); srv.server_close()


def test_seite_hat_zusatzmodule():
    t = _text()
    assert 'data-r="module"' in t and "module_holen" in t and "bestaetigt" in t and "r.kautz" in t


def test_ueber_im_selben_fenster():
    # ein neues Fenster (target=_blank) hätte kein Sitzungs-Cookie -> 401
    # erlaubt ist es nur bei den Quellen-Links der Belege: die führen ins Internet und öffnen im normalen Browser
    zeilen = [z for z in _text().split("\n") if 'target="_blank"' in z]
    assert len(zeilen) == 1 and 'href="${l}"' in zeilen[0] and "sicherLink" in _text()
    assert 'href="/"' in (SEITE.parent / "ueber.html").read_text(encoding="utf-8")


def test_keine_popup_fenster():
    assert "window.open" not in _text()


def test_lesemodus_zeigt_nur_text_und_zwei_knoepfe():
    """26.12.2026, Wunsch Jim: Vollbild, unten nur Vorheriges und Nächstes."""
    s = (Path(__file__).resolve().parents[1] / "app" / "omega.html").read_text(encoding="utf-8")
    unten = s.split('<div id="bbUnten">')[1].split("</div>")[0]
    assert unten.count("<button") == 3 and "Vorheriges" in unten and "Nächstes" in unten and "bbLesenAus" in unten
    assert "#bibelSeite.lesen>header,#bibelSeite.lesen #bbLeiste" in s and "if (bbLiest()) return;" in s


def test_lesefenster_schaltet_nur_bei_aenderung():
    import omega as m
    rufe = []
    f = m.Lesefenster()
    assert f.vollbild(True) is False                 # noch kein Fenster
    f._fenster = type("F", (), {"toggle_fullscreen": lambda self: rufe.append(1)})()
    assert f.vollbild(True) is True and f.vollbild(True) is True and f.vollbild(False) is False
    assert len(rufe) == 2


def test_belege_ohne_wikipedia():
    """27.12.2026, Wunsch Jim: keine Wikipedia als Quelle."""
    import json
    for p in SEITE.parent.rglob("geschichte.json"):
        assert "wikipedia" not in p.read_text(encoding="utf-8").lower() and len(json.loads(p.read_text(encoding="utf-8"))["fakten"]) == 64


def test_ein_menue_fuer_alles():
    """27.12.2026, Wunsch Jim: jede Funktion steht im Menü, keine versteckten Unter-Reiter."""
    s = SEITE.read_text(encoding="utf-8")
    menue = s.split('<nav id="bbMenu">')[1].split("</nav>")[0]
    for k in ("stelle", "lesen", "fassung", "wort", "thema", "lexikon", "zeit", "karte", "markiert", "lek", "plan", "module"):
        assert f'data-r="{k}"' in menue, k
        assert k == "lesen" or f'{k}: "' in s.split("const BB_TITEL")[1].split("};")[0], k
    for k in ("bbPar", "bbRot", "bbDunkel", "bbKlein", "bbGross", "bbUeber"):
        assert f'id="{k}"' in menue and s.count(f'id="{k}"') == 1, k


def test_logo_und_nur_ein_fenster(monkeypatch):
    import omega as m
    import server
    assert (SEITE.parent / server.DATEIEN["/logo.svg"][0]).is_file()
    ico = m.LOGO.read_bytes()
    assert ico[:4] == b"\x00\x00\x01\x00" and ico[4] >= 6          # mehrere Größen
    b, h = m.fenstergroesse()
    assert 420 <= b <= 1280 and 500 <= h <= 860
    monkeypatch.setattr(m, "schon_offen", lambda: True)
    assert m.main() is None                                        # zweiter Start öffnet kein Fenster
