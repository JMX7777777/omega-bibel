"""Kleiner Server der Omega-Bibel – hört nur auf 127.0.0.1 (diesen Computer), zufälliger Port.

Das Fenster meldet sich mit einem Einmal-Schlüssel an (gilt einmal, 60 Sekunden) und bekommt dafür ein
Sitzungs-Cookie. Ohne Cookie antwortet der Server nur mit 401 – andere Programme auf dem Laptop kommen nicht an
Notizen oder Lektionen.
"""
import hashlib
import json
import secrets
import socket
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import bibel
import bibliothek
import module
import schule

HIER = Path(__file__).resolve().parent
WUNSCH_PORT = 47616                  # fester Port: localStorage (Einstellungen) gilt je Port – so bleibt es beim nächsten Start
MAX_ANFRAGE = 20 * 1024 * 1024      # eingefügte Übersetzungen und Lektionen sind groß, aber nie 20 MB
_SPERRE = threading.Lock()


def _h(t):
    return hashlib.sha256(t.encode()).hexdigest()


def _s(d, k, standard=""):
    return str(d.get(k) or standard)


def _i(d, k, standard=1):
    return int(d.get(k) or standard)


def _ue(d):
    """Gewählte Fassung, sonst Omega (oder Menge, falls Omega fehlt)."""
    hat_omega = bibel.OMEGA_ORDNER.is_dir() and any(bibel.OMEGA_ORDNER.glob("*.txt"))
    ue = d.get("uebersetzung")
    if ue in bibel.TITEL and (ue != "walter" or hat_omega):
        return ue
    return "walter" if hat_omega else bibel.STANDARD


def _markieren(d):
    w = d.get("w")
    return {"markierungen": bibel.markieren(_s(d, "code"), d.get("kapitel") or 1, d.get("vers") or 1,
                                            d.get("farbe") or None, w=w if isinstance(w, list) and len(w) == 2 else None,
                                            ue=_ue(d))}


def _kapitel(d):
    code, kap, ue = _s(d, "code"), _i(d, "kapitel"), _ue(d)
    if code not in bibel.BUCHNAME:
        return {"error": "Unbekanntes Buch."}
    return {"code": code, "name": bibel.BUCHNAME[code], "kapitel": kap, "verse": bibel.kapitel(code, kap, ue),
            "uebersetzung": ue, "markierungen": bibel.markierungen(code, kap, ue=ue),
            "notizen": bibel.notizen(code, kap, ue=ue), "jesus": bibel.jesusworte(code, kap, ue)}


def _fassungen():
    hat_omega = bibel.OMEGA_ORDNER.is_dir() and any(bibel.OMEGA_ORDNER.glob("*.txt"))
    return [[k, v["titel"], v["gruppe"]] for k, v in bibel.FASSUNGEN.items() if k != "walter" or hat_omega]


def _parallel_fassungen(ue):
    """Omega, Menge, Luther (vollständig) und – falls anders – die gerade gewählte Bibel."""
    da = {f[0] for f in _fassungen()}
    return [u for u in dict.fromkeys(("walter", "menge", "luther", ue)) if u in da]


AKTIONEN = {
    "bibel_inhalt": lambda d: {"buecher": bibel.inhalt(_ue(d)), "uebersetzung": _ue(d), "fassungen": _fassungen()},
    "bibel_kapitel": _kapitel,
    "bibel_springen": lambda d: bibel.springen(_s(d, "text")) or {"error": "Diese Stelle kenne ich nicht."},
    "bibel_querverweise": lambda d: {"verweise": bibel.querverweise(_s(d, "code"), _i(d, "kapitel"), _i(d, "vers"), _ue(d))},
    "bibel_parallel": lambda d: bibel.parallel(_s(d, "code"), _i(d, "kapitel"), _ue(d), _parallel_fassungen(_ue(d))),
    "bibel_grundtext": lambda d: bibel.grundtext(_s(d, "code"), _i(d, "kapitel"), _i(d, "vers"), _ue(d)),
    "bibel_lexikon": lambda d: bibel.lexikon(_s(d, "strong"), _ue(d), _i(d, "anzahl", 60)),
    "bibel_lexsuche": lambda d: {"treffer": bibliothek.suche(_s(d, "text"))},
    "bibel_kommentare": lambda d: {"kommentare": bibliothek.kommentare(_s(d, "code"), _i(d, "kapitel"), _i(d, "vers"), _ue(d)),
                                   "im_vers": bibliothek.im_vers(_s(d, "code"), _i(d, "kapitel"), _i(d, "vers"), _ue(d))},
    "bibel_eintrag": lambda d: bibliothek.eintrag(_s(d, "art"), _s(d, "id"), _ue(d)),
    "bibel_kopiervorlage": lambda d: bibliothek.kopiervorlage(_s(d, "schluessel")),
    "bibel_eigene_uebersetzung": lambda d: bibliothek.eigene_uebersetzung(_s(d, "schluessel"), _s(d, "text")),
    "bibel_zeitleiste": lambda d: {"ereignisse": bibliothek.zeitleiste(_ue(d))},
    "bibel_karte": lambda d: bibliothek.karte(),
    "bibel_notiz": lambda d: {"notizen": bibel.notiz_setzen(_s(d, "code"), _i(d, "kapitel"), _i(d, "vers"),
                                                            _s(d, "text"), ue=_ue(d))},
    "bibel_register": lambda d: {"markierungen": bibel.register(_ue(d))},
    "bibel_markieren": _markieren,
    "bibel_volltext": lambda d: bibel.volltext(_s(d, "text"), _ue(d), _s(d, "bereich")),
    "bibel_themen": lambda d: {"themen": bibel.themen_suche(_s(d, "text"))},
    "bibel_thema": lambda d: bibel.thema(_s(d, "id"), _ue(d)),
    "schule_lektionen": lambda d: schule.lektionen(),
    "schule_laden": lambda d: schule.lektion_laden(_s(d, "id")),
    "schule_speichern": lambda d: schule.lektion_speichern(_s(d, "id"), d.get("lektion")),
    "schule_loeschen": lambda d: schule.lektion_loeschen(_s(d, "id")),
    "schule_datei": lambda d: schule.datei(_s(d, "id"), _s(d, "art")),
    "schule_plaene": lambda d: {"plaene": schule.plaene()},
    "schule_plan_start": lambda d: schule.plan_starten(_s(d, "plan")),
    "schule_plan_ende": lambda d: schule.plan_beenden(_s(d, "plan")),
    "schule_plan_haken": lambda d: schule.plan_haken(_s(d, "plan"), _i(d, "tag", 0), bool(d.get("fertig"))),
    "schule_plan_druck": lambda d: schule.plan_html(_s(d, "plan")),
    "schule_vorlage": lambda d: schule.lektion_vorlage(_s(d, "eingabe"), _s(d, "zielgruppe", "Erwachsene in der Bibelschule"),
                                                       _i(d, "dauer", 60)),
    "schule_einfuegen": lambda d: schule.lektion_einfuegen(_s(d, "text"), _s(d, "eingabe"), _s(d, "zielgruppe"),
                                                           _i(d, "dauer", 60)),
    "schule_aendern_vorlage": lambda d: schule.aendern_vorlage(_s(d, "id"), _s(d, "wunsch")),
    "schule_aendern_einfuegen": lambda d: schule.aenderung_einfuegen(_s(d, "id"), _s(d, "text")),
    "module_liste": lambda d: {"module": module.liste()},
    "module_holen": lambda d: module.holen(_s(d, "id"), d.get("bestaetigt") is True),
    "module_entfernen": lambda d: module.entfernen(_s(d, "id")),
}

DATEIEN = {"/": ("omega.html", "text/html; charset=utf-8"), "/ueber": ("ueber.html", "text/html; charset=utf-8")}


def _handler(eintritte, sitzungen):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *a):        # keine Konsolen-Ausgabe
            pass

        def _antwort(self, code, daten, art="application/json; charset=utf-8", kopf=None):
            body = daten if isinstance(daten, bytes) else json.dumps(daten, ensure_ascii=False).encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", art)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("X-Frame-Options", "DENY")
            for k, v in (kopf or {}).items():
                self.send_header(k, v)
            self.end_headers()
            try:
                self.wfile.write(body)
            except (ConnectionAbortedError, ConnectionResetError, BrokenPipeError):
                pass

        def _cookie_name(self):
            # Cookies gelten für alle Ports von 127.0.0.1 -> Name je Port, sonst überschreibt ein zweites Fenster das erste
            return f"omega_sitzung_{self.server.server_address[1]}"

        def _angemeldet(self):
            for teil in (self.headers.get("Cookie") or "").split(";"):
                k, _, v = teil.strip().partition("=")
                if k == self._cookie_name() and v and sitzungen.get(_h(v), 0) > time.time():
                    return True
            return False

        def do_GET(self):
            pfad = urlparse(self.path).path
            if pfad == "/start":
                t = (parse_qs(urlparse(self.path).query).get("t") or [""])[0]
                with _SPERRE:
                    ablauf = eintritte.pop(_h(t), 0) if t else 0
                if ablauf < time.time():
                    return self._antwort(403, {"error": "Dieser Link gilt nur einmal."})
                token = secrets.token_urlsafe(32)
                sitzungen[_h(token)] = time.time() + 12 * 3600
                return self._antwort(302, b"", "text/plain", {"Location": "/", "Set-Cookie":
                                     f"{self._cookie_name()}={token}; Path=/; Max-Age={12 * 3600}; HttpOnly; SameSite=Strict"})
            if not self._angemeldet():
                return self._antwort(401, {"error": "Bitte die Omega-Bibel über das Startmenü öffnen."})
            if pfad in DATEIEN:
                name, art = DATEIEN[pfad]
                p = HIER / name
                if p.exists():
                    return self._antwort(200, p.read_bytes(), art)
            return self._antwort(404, {"error": "Nicht gefunden"})

        def do_POST(self):
            # Anfrage immer erst ganz lesen: antwortet der Server vorher, bricht Windows die Verbindung sonst ab (WinError 10053)
            try:
                laenge = int(self.headers.get("Content-Length") or 0)
            except ValueError:
                laenge = 0
            if laenge > MAX_ANFRAGE:
                self.close_connection = True
                return self._antwort(413, {"error": "Anfrage zu groß."})
            roh = self.rfile.read(laenge) if laenge > 0 else b""
            if not self._angemeldet():
                return self._antwort(401, {"error": "Bitte die Omega-Bibel über das Startmenü öffnen."})
            pfad = urlparse(self.path).path
            aktion = pfad[5:] if pfad.startswith("/api/") else ""
            if aktion not in AKTIONEN:
                return self._antwort(404, {"error": "Unbekannte Aktion."})
            try:
                d = json.loads(roh or b"{}")
                if not isinstance(d, dict):
                    d = {}
                return self._antwort(200, AKTIONEN[aktion](d))
            except (ValueError, TypeError) as e:
                return self._antwort(200, {"error": str(e)})
            except Exception as e:                    # noqa: BLE001 – Fehler im Fenster zeigen statt abstürzen
                return self._antwort(500, {"error": f"Fehler: {e}"})
    return Handler


class _Server(ThreadingHTTPServer):
    allow_reuse_address = False                   # unter Windows hieße True: zwei Server auf demselben Port
    daemon_threads = True

    def server_bind(self):
        if hasattr(socket, "SO_EXCLUSIVEADDRUSE"):
            self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        super().server_bind()


def starten():
    """Server auf 127.0.0.1 mit freiem Port starten -> (server, Einmal-Adresse fürs Fenster)."""
    eintritte, sitzungen = {}, {}
    try:
        srv = _Server(("127.0.0.1", WUNSCH_PORT), _handler(eintritte, sitzungen))
    except OSError:                               # schon belegt (zweites Fenster) -> irgendein freier Port
        srv = _Server(("127.0.0.1", 0), _handler(eintritte, sitzungen))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    t = secrets.token_urlsafe(32)
    eintritte[_h(t)] = time.time() + 60
    return srv, f"http://127.0.0.1:{srv.server_address[1]}/start?t={t}"
