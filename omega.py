"""Omega-Bibel starten: lokaler Server + eigenes Fenster."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "app"))

import orte      # noqa: E402
import server    # noqa: E402


def main():
    import webview
    try:                                   # Daten aus Walter einmal übernehmen – Fehler dürfen den Start nie verhindern
        import uebernahme
        uebernahme.einmal()
    except Exception:                      # noqa: BLE001
        pass
    srv, url = server.starten()
    webview.create_window("Omega-Bibel", url, width=1100, height=760, min_size=(420, 500))
    webview.start(private_mode=False, storage_path=str(orte.nutzer(".webview")))
    srv.shutdown()


if __name__ == "__main__":
    main()
