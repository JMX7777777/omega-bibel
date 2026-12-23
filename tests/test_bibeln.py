"""Elf weitere freie deutsche Bibeln (CrossWire, gemeinfrei bzw. CC BY-SA)."""
import sys
from pathlib import Path

import pytest

import bibel

NEU = {"elb1871": "JOH", "elb1905": "JOH", "textbibel": "JOH", "tafel": "JOH", "zuercher": "JOH", "albrecht": "JOH",
       "luther1545": "JOH", "reinhardt": "JOH", "allioli": "JOH", "gruenewald": "JOH", "offenebibel": None}


@pytest.mark.parametrize("ue", sorted(NEU))
def test_fassung_laedt(ue):
    assert ue in bibel.FASSUNGEN and bibel.FASSUNGEN[ue]["gruppe"] in ("heute", "klassisch", "katholisch")
    verse = bibel.laden(uebersetzung=ue)
    assert len(verse) > 500
    if NEU[ue]:
        j = [v["text"] for v in verse if (v["buch"], v["kapitel"], v["vers"]) == ("JOH", 3, 16)]
        assert j and "Welt" in j[0] and "Gott" in j[0], (ue, j)
    assert not any("<" in v["text"] or "�" in v["text"] for v in verse[:3000]), ue


def test_titel_aus_fassungen():
    assert bibel.TITEL["walter"].startswith("Omega") and bibel.TITEL["zuercher"].startswith("Zürcher")
    assert set(bibel.TITEL) == set(bibel.FASSUNGEN)


def test_teilbibeln_nur_mit_ihren_buechern():
    codes = {b["code"] for b in bibel.inhalt("reinhardt")}
    assert codes and codes <= {"MAT", "MAR", "LUK", "JOH"}
    assert "PSA" in {b["code"] for b in bibel.inhalt("albrecht")}


def test_parallel_mehrere():
    r = bibel.parallel("JOH", 3, andere=("walter", "elb1905", "zuercher"))
    text = str(r)
    assert "Zürcher" in text or "zuercher" in text
    assert text.count("Welt") >= 3


def test_zuercher_psalm_zaehlung():
    # Zürcher zählt die Psalm-Überschrift als Vers 1 (wie Luther 1912 nicht) -> Zuordnung auf Luther-Zählung
    l = {v["vers"]: v["text"] for v in bibel.laden(uebersetzung="luther") if (v["buch"], v["kapitel"]) == ("PSA", 51)}
    z = [v for v in bibel.laden(uebersetzung="zuercher") if (v["buch"], v["kapitel"]) == ("PSA", 51)]
    erbarme = next(v for v in z if "erbarm" in v["text"].lower() or "gnädig" in v["text"].lower())
    ziel = bibel.nach_luther("zuercher", "PSA", 51, erbarme["vers"])
    assert "gnädig" in l[ziel[2]].lower() or "erbarm" in l[ziel[2]].lower(), (erbarme, ziel)


def test_allioli_psalmen_vulgata():
    # Vulgata zählt Psalm 23 (Luther) als Psalm 22
    z = [v for v in bibel.laden(uebersetzung="allioli") if v["buch"] == "PSA" and "nichts wird mir mangeln" in v["text"]]
    assert z
    assert bibel.nach_luther("allioli", "PSA", z[0]["kapitel"], z[0]["vers"])[1] == 23


def test_pruefen_sauber():
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))
    import pruefen
    assert pruefen.unbekannte_dateien(Path(__file__).resolve().parent.parent) == []
