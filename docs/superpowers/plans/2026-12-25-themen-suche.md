# Thema-Suche Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** In der Omega-Bibel (und Walters Bibel) nach Lebensthemen suchen: deutsche Themen-Vorschläge, beste Verse zuerst, verwandte Themen.
**Architecture:** Ein Werkzeug baut einmalig `app/daten/bibel/themen.json.gz` aus OpenBible-Stimmen + deutschen Namen; `bibel.py` liest es offline; Server-Aktionen + Knopf „Thema“ im Suchfeld.
**Tech Stack:** Python 3.12 stdlib, pytest, Vanilla-JS in omega.html / handy.html, Ollama (qwen3.5:4b) nur beim Bauen.
**Spec:** docs/superpowers/specs/2026-12-25-themen-suche-design.md

## Global Constraints
- Nur Thema→Stelle von OpenBible (CC BY 4.0) übernehmen, nie ESV-Text. Quelle in QUELLE.txt, erlaubt.json, ueber.html.
- Nur die 2.500 Themen mit den meisten Stimmen; je Thema höchstens 20 Stellen, Stellen mit Stimmen ≤ 0 weg.
- Zur Laufzeit keine KI, kein Netz. `tools/pruefen.py` muss „Alles frei.“ melden.
- Zählung: OpenBible-Verse wie bei Querverweisen als Luther-Zählung behandeln; Anzeige über `von_luther(ue, ...)`, Text aus `_versmap(ue)`.

## Review Focus
- Umlaute/ß und Groß-/Kleinschreibung: „müdigkeit“, „Mudigkeit“, „MÜDIGKEIT“ finden dasselbe Thema.
- Teil-Bibel (z. B. Offene Bibel ohne AT): Verse ohne Text werden weggelassen, kein leerer Eintrag, kein Absturz.
- Unbekannte Themen-ID oder leere Eingabe → leere Liste bzw. `{"error": ...}`, kein Absturz.
- Stellenbereich über Kapitelgrenze (z. B. 1. Kor 12,31–13,13) → Anzeige „…12,31-13,13“, Text der ersten Verse.
- Englische Eingabe („depression“) findet das Thema auch.

### Task 1: Themendaten bauen
**Files:** Create `tools/themen_holen.py`, `tools/themen_de_hand.tsv`, `tools/themen_de_ki.tsv`, `app/daten/bibel/themen.json.gz`; Modify `erlaubt.json`, `app/daten/bibel/QUELLE.txt`; Test `tests/test_themen.py`
**Produces:** `themen.json.gz` = Liste `[{"id": str(en), "de": [Name, Synonym…], "stimmen": int, "stellen": [[code,k1,v1,k2,v2,stimmen], …]}]`, nach Stimmen absteigend.
- [ ] Test `test_themen_datei`: Datei lädt, 2000 ≤ len ≤ 2500, Eintrag "depression" hat de[0]=="Depression" und erste Stelle ["PSA",34,17,34,18,…]; jedes "de" nicht leer; ≤ 20 Stellen.
- [ ] RED laufen lassen. 
- [ ] `themen_holen.py bauen <topic-votes.txt>`: Stimmen je Thema summieren, Top 2500, Verse-ID bbcccvvv → Buchcode über `bibel.BUECHER`-Reihenfolge; Namen: Hand-Liste vor KI-Liste, sonst englischer Name. `themen_holen.py uebersetzen <topic-votes.txt>`: fehlende Namen in Blöcken à 40 an Ollama (`http://localhost:11434/api/generate`, qwen3.5:4b, think=false), Ergebnis an `themen_de_ki.tsv` anhängen (wiederaufnehmbar).
- [ ] Hand-Liste ~150 Seelsorge-/Alltagsthemen (en\tDeutsch|Synonym|…), Übersetzung laufen lassen, bauen, GREEN, pruefen.py „Alles frei.“, Commit.

### Task 2: Suche und Thema in bibel.py + Server
**Files:** Modify `app/bibel.py`, `app/server.py`; Test `tests/test_themen.py`
**Produces:** `themen_suche(text: str, anzahl: int = 12) -> list[{"id","name","en","n"}]`; `thema(id: str, ue: str|None = None) -> {"id","name","en","verse":[{"stelle","code","kap","vers","text","stimmen"}],"verwandt":[{"id","name"}]}` oder `{"error"}`; Aktionen `bibel_themen` {text} → {"themen"}, `bibel_thema` {id, uebersetzung}.
- [ ] Tests: `themen_suche("müdigkeit")` und `("MUDIGKEIT")` enthalten id "weariness" oder "tired"; `("depression")[0]["id"]=="depression"`; `("")==[]`; `thema("depression","luther")["verse"][0]["stelle"]=="Psalm 34,17-18"`; `thema("xyz")` hat "error"; `thema("depression","offenebibel")` enthält keinen Vers mit leerem Text; `verwandt` nicht leer, ohne sich selbst; Server-Aktion antwortet.
- [ ] RED → Umsetzung (Vergleich über Normalform: klein, ä→ae, ö→oe, ü→ue, ß→ss; Anfangs-Treffer vor enthält, dann Stimmen; verwandt = meiste gemeinsame Startverse, Top 8) → GREEN, ganze Suite, Commit.

### Task 3: Knopf „Thema“ in omega.html + Über-Seite
**Files:** Modify `app/omega.html`, `app/ueber.html`; Test `tests/test_themen.py` (HTML enthält `bbThema`, ruft `bibel_themen`/`bibel_thema`)
- [ ] Test RED → Knopf neben 🔎; Ansicht im Stil der Wortsuche (#bbGitter): Vorschläge beim Tippen (300 ms), Thema → Verse (Klick springt wie Wortsuche) + Chips „Verwandte Themen“; Quelle in ueber.html → GREEN.
- [ ] Echter Nutzertest im Browser (Liebe, Angst, Müdigkeit, Depression, Teil-Bibel), Foto, Installierte App aktualisieren, Commit + Push.

### Task 4: Dasselbe in Walters Bibel
**Files:** Modify Walter `studio/bibel.py`, `studio/handy.py`, `studio/handy.html`, `studio/bibel/` (themen.json.gz kopieren); Test `studio/tests/test_themen.py`
- [ ] Gleiche Tests wie Task 2/3 gegen Walter → RED → übernehmen → GREEN, ganze Walter-Suite, Selbst-Patches prüfen, einspielen (Sicherung), Commit + Push auf `selbstverbesserung`.

### Abschluss
Frischer Prüfer über beide Änderungen; wichtige Funde mit Test beheben.
