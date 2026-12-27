"""Omega-Bibel starten: lokaler Server + eigenes Fenster."""
import sys
import time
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


LOGO = Path(__file__).resolve().parent / "app" / "omega.ico"


def schon_offen(warten=8.0):
    """27.12.2026: Ein zweiter Start holt das offene Fenster nach vorn, statt noch eins zu öffnen."""
    if sys.platform != "win32":
        return False
    import ctypes
    k, u = ctypes.WinDLL("kernel32", use_last_error=True), ctypes.WinDLL("user32")
    k.CreateMutexW.restype = u.FindWindowExW.restype = ctypes.c_void_p
    k.CreateMutexW.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_wchar_p]
    u.FindWindowExW.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_wchar_p, ctypes.c_wchar_p]
    u.GetClassNameW.argtypes = [ctypes.c_void_p, ctypes.c_wchar_p, ctypes.c_int]
    for f in (u.IsIconic, u.SetForegroundWindow):
        f.argtypes = [ctypes.c_void_p]
    u.ShowWindow.argtypes = [ctypes.c_void_p, ctypes.c_int]
    schon_offen.sperre = k.CreateMutexW(None, False, "OmegaBibel-Fenster")      # Windows gibt sie beim Beenden frei
    if ctypes.get_last_error() != 183:       # 183 = gibt es schon
        return False
    ende = time.time() + warten              # das erste Fenster öffnet sich vielleicht gerade erst
    while time.time() < ende:
        h = u.FindWindowExW(None, None, None, "Omega-Bibel")
        while h:
            art = ctypes.create_unicode_buffer(100)
            u.GetClassNameW(h, art, 100)
            if art.value.startswith("WindowsForms"):
                if u.IsIconic(h):
                    u.ShowWindow(h, 9)
                u.SetForegroundWindow(h)
                return True
            h = u.FindWindowExW(None, h, None, "Omega-Bibel")
        time.sleep(0.2)
    return True


def fenstergroesse():
    """Am Laptop breit genug für Menü, Seitenfeld und Text, aber nie größer als der Bildschirm."""
    try:
        import webview
        s = webview.screens[0]
        return max(420, min(1280, s.width - 40)), max(500, min(860, s.height - 80))
    except Exception:                      # noqa: BLE001
        return 1100, 720


def main():
    if schon_offen():
        return
    import webview
    if sys.platform == "win32":            # eigenes Symbol in der Taskleiste statt des Python-Symbols
        import ctypes
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("OmegaBibel.App")
    try:                                   # Daten aus Walter einmal übernehmen – Fehler dürfen den Start nie verhindern
        import uebernahme
        uebernahme.einmal()
    except Exception:                      # noqa: BLE001
        pass
    srv, url = server.starten()
    lesen = Lesefenster()
    breite, hoehe = fenstergroesse()
    lesen._fenster = webview.create_window("Omega-Bibel", url, js_api=lesen, width=breite, height=hoehe, min_size=(420, 500))
    webview.start(private_mode=False, storage_path=str(orte.nutzer(".webview")),
                  icon=str(LOGO) if LOGO.is_file() else None)
    srv.shutdown()


if __name__ == "__main__":
    main()
