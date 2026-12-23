# Omega-Bibel

Eine freie Bibel-App für Windows, die **offline** läuft und **kein Konto** braucht.

- Omega-Bibel (Lutherbibel 1912 in heutigem Deutsch), Lutherbibel 1912, Menge 1939 und weitere freie deutsche Bibeln
- Worte Jesu rot, Markieren, Notizen, Querverweise, Bibeln nebeneinander
- Hebräischer und griechischer Grundtext mit Lexikon (deutsch)
- Kommentare, Personen und Orte, Karte, Zeitleiste
- Bibelschule: Lektionen, Arbeitsblätter, Folien, Lesepläne
- Englische Texte mit **EN | DE**-Schalter. Was noch nicht übersetzt ist, kopiert man mit einem Knopf in die eigene
  KI (ChatGPT, Gemini, Claude …) und fügt die Übersetzung wieder ein. Sie bleibt dann gespeichert.

## Installieren

1. `OmegaBibel-Setup-<Version>.zip` herunterladen und entpacken.
2. `Installieren.cmd` doppelklicken. Python und alles Nötige werden selbst geladen (einmalig, Internet nötig,
   keine Administrator-Rechte). Danach steht „Omega-Bibel“ im Startmenü.

Entfernen: Einstellungen → Apps → Omega-Bibel. Deine Notizen, Markierungen und Lektionen bleiben dabei erhalten.

Das Installationspaket baut `installer\bauen.ps1` (prüft vorher mit `tools\pruefen.py` alle Lizenzen).

Zum Ausprobieren ohne Installation: `python -m venv .venv`, `.venv\Scripts\pip install -r requirements.txt`,
`.venv\Scripts\python omega.py`.

## Lizenzen

Code: GPL v3. Omega-Bibel und eigene Übersetzungen: CC BY-SA 4.0. Alle anderen Daten: gemeinfrei oder frei
lizenziert, siehe [QUELLEN.md](QUELLEN.md).
