"""Lizenz-Prüfung: jede mitgelieferte Datei muss eine bekannte, freie Quelle haben."""
import shutil
import subprocess
import sys
from pathlib import Path

WURZEL = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(WURZEL / "tools"))
import pruefen  # noqa: E402


def test_echtes_projekt_sauber():
    assert pruefen.unbekannte_dateien(WURZEL) == []


def test_fremde_datei_wird_gemeldet(tmp_path):
    shutil.copy(WURZEL / "erlaubt.json", tmp_path / "erlaubt.json")
    (tmp_path / "app" / "daten" / "bibel").mkdir(parents=True)
    (tmp_path / "app" / "daten" / "bibel" / "luther1912.txt.gz").write_bytes(b"x")
    (tmp_path / "app" / "daten" / "bibel" / "kingcomments.json.gz").write_bytes(b"x")
    assert pruefen.unbekannte_dateien(tmp_path) == ["app/daten/bibel/kingcomments.json.gz"]


def test_unfreie_lizenz_in_liste_wird_gemeldet(tmp_path):
    (tmp_path / "erlaubt.json").write_text('{"app/daten/x.gz": {"quelle": "KingComments", "lizenz": "nur nicht-kommerziell"}}',
                                           encoding="utf-8")
    (tmp_path / "app" / "daten").mkdir(parents=True)
    (tmp_path / "app" / "daten" / "x.gz").write_bytes(b"x")
    assert pruefen.unbekannte_dateien(tmp_path) == ["app/daten/x.gz (Lizenz nicht frei: nur nicht-kommerziell)"]


def test_skript_exitcode():
    r = subprocess.run([sys.executable, str(WURZEL / "tools" / "pruefen.py")], capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr


def test_ueber_seite_nennt_alle_lizenzen():
    t = (WURZEL / "app" / "ueber.html").read_text(encoding="utf-8")
    for wort in ("STEPBible", "OpenBible", "Theographic", "Tyndale", "CC BY-SA 4.0", "GNU General Public License", "KingComments"):
        assert wort in t, wort
