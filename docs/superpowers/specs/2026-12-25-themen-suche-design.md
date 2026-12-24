# Thema-Suche in der Omega-Bibel – kurzes Design (von Jim am 25.12.2026 mit „Ja“ freigegeben)

## Wozu
Jim will zu einem Lebensthema (Liebe, Angst, Müdigkeit, Depression …) schnell passende Verse finden – auch wenn
das Wort nicht im Vers steht (für Seelsorge und Unterricht; „Ich denke“-Lesart, von Jim nicht widersprochen).
Heute gibt es nur Stelle und Wortsuche; die 13 eingebauten Themen (bibel.THEMEN) sind im Suchfeld nicht sichtbar.

## Ansätze
1. **OpenBible.info Topical Bible (gewählt)** – 6.751 Themen, nach Stimmen sortierte Stellen, CC BY 4.0 (steht in der
   Datei). Nur Thema→Stelle wird übernommen, nie der ESV-Text. Englische Namen werden ins Deutsche übertragen.
2. Nave's/Torrey's (gemeinfrei) – alt, ohne moderne Themen wie Depression → verworfen.
3. Eigene Liste von Hand – wenig Themen, eigene Auswahl statt Erfahrung vieler → verworfen.

## Wie es sich anfühlt
- Im Suchfeld ein Knopf **„Thema“** neben 🔎. Beim Tippen Themen-Vorschläge (deutsch; englischer Name als Ausweich).
- Thema antippen → beste Verse zuerst (Stimmen), Text in der eingestellten Bibel; Vers antippen → springt hin.
- Darunter **Verwandte Themen** (Themen mit den meisten gemeinsamen Stellen).
- Offline. Quelle unter „Über“ und in QUELLE.txt/erlaubt.json. Dasselbe in Walters Bibel (Laptop und Handy).

## Rahmen
- Nur die ~2.500 Themen mit den meisten Stimmen (filtert Unsinn wie „the year 2012“, „woodpeckers“).
- Deutsche Namen: ~150 Alltags-/Seelsorge-Themen von Hand; der Rest von der lokalen KI (Ollama, kein Kontingent).
  Die Übersetzungen sind eigene Arbeit (CC BY-SA wie die übrigen Übersetzungen).
- Zählung wie bei den Querverweisen (OSIS → Luther-Zählung, Anzeige über von_luther).
- Nicht-Ziele: keine KI zur Laufzeit, kein Online-Abruf, keine Liedtexte/fremde Bibeltexte.

## Dem Bauenden überlassen
Dateiformat, Treffer-Logik der Vorschläge (Anfang/enthält, Umlaute), Anzahl Verse je Thema (bis 20), Aussehen im Stil
der Wortsuche.
