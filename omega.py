"""Omega-Bibel starten: lokaler Server + eigenes Fenster."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "app"))

import orte      # noqa: E402
import server    # noqa: E402


class Lesefenster:
    """Einzige Brücke der Bibelseite zum Fenster: Vollbild fürs Lesen an oder aus."""
    def __init__(self):
        self._fenster, self._an = None, False

    def vollbild(self, an):
        if self._fenster is not None and bool(an) != self._an:
            self._an = bool(an)
            self._fenster.toggle_fullscreen()
        return self._an


def main():
    import webview
    try:                                   # Daten aus Walter einmal übernehmen – Fehler dürfen den Start nie verhindern
        import uebernahme
        uebernahme.einmal()
    except Exception:                      # noqa: BLE001
        pass
    srv, url = server.starten()
    lesen = Lesefenster()
    lesen._fenster = webview.create_window("Omega-Bibel", url, js_api=lesen, width=1100, height=760, min_size=(420, 500))
    webview.start(private_mode=False, storage_path=str(orte.nutzer(".webview")))
    srv.shutdown()


if __name__ == "__main__":
    main()
