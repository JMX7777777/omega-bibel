"""Einmalige Übernahme der Bibel-Daten aus Walter."""
import json

import uebernahme


def _walter(tmp_path):
    w = tmp_path / "Watson"
    (w / "bibelschule" / "lek1").mkdir(parents=True)
    (w / "bibel_markierungen.json").write_text('{"JOH 3:16": "gelb"}', encoding="utf-8")
    (w / "bibel_notizen.json").write_text("{kaputt", encoding="utf-8")
    (w / "bibliothek_de.json").write_text('{"k:x": "Grüße – äöü"}', encoding="utf-8")
    (w / "bibelschule" / "lek1" / "lektion.json").write_text('{"titel": "Johannes 3"}', encoding="utf-8")
    return w


def test_uebernimmt_einmal(tmp_path):
    w, ziel = _walter(tmp_path), tmp_path / "Omega"
    r = uebernahme.einmal(w, ziel)
    assert set(r["uebernommen"]) == {"bibel_markierungen.json", "bibliothek_de.json", "bibelschule"}
    assert r["fehler"] == ["bibel_notizen.json"]
    assert json.loads((ziel / "bibliothek_de.json").read_text(encoding="utf-8"))["k:x"] == "Grüße – äöü"
    assert (ziel / "bibelschule" / "lek1" / "lektion.json").exists()
    assert (ziel / "uebernommen.json").exists()
    (w / "bibel_leseplaene.json").write_text("{}", encoding="utf-8")
    assert uebernahme.einmal(w, ziel) == {"uebernommen": [], "fehler": [], "schon_frueher": True}
    assert not (ziel / "bibel_leseplaene.json").exists()


def test_ueberschreibt_nichts(tmp_path):
    w, ziel = _walter(tmp_path), tmp_path / "Omega"
    ziel.mkdir()
    (ziel / "bibel_markierungen.json").write_text('{"eigene": 1}', encoding="utf-8")
    r = uebernahme.einmal(w, ziel)
    assert "bibel_markierungen.json" not in r["uebernommen"]
    assert json.loads((ziel / "bibel_markierungen.json").read_text(encoding="utf-8")) == {"eigene": 1}


def test_ohne_walter(tmp_path):
    r = uebernahme.einmal(tmp_path / "gibtsnicht", tmp_path / "Omega")
    assert r["uebernommen"] == [] and r["fehler"] == []
    assert (tmp_path / "Omega" / "uebernommen.json").exists()
