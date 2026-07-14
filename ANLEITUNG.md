# FlowDictate — Anleitung

Überall auf dem PC diktieren statt tippen: Du drückst einen Hotkey, sprichst, drückst ihn nochmal — und der Text erscheint fertig formatiert genau dort, wo dein Cursor gerade steht (Word, WhatsApp Web, VS Code, Browser, E-Mail …).

---

## 🚀 Einrichtung (einmalig)

| Schritt | Befehl / Aktion |
|---|---|
| 1. Python-Abhängigkeiten installieren | `pip install -r requirements.txt` |
| 2. OpenAI-API-Key eintragen | `.env.example` nach `.env` kopieren, Platzhalter durch echten Key ersetzen |
| 3. Starten | Doppelklick auf `run.bat` |

Danach erscheint unten rechts im System-Tray ein **grauer Punkt** — das war's, die App läuft. Kein Fenster, keine Konsole.

Optional, aber empfohlen:

1. **Autostart einrichten** (damit FlowDictate bei jedem PC-Start mitläuft):
   - `Win + R` drücken → `shell:startup` eintippen → Enter
   - Rechtsklick auf `run.bat` → „Verknüpfung erstellen" → die Verknüpfung in den geöffneten Ordner ziehen
2. **Falls Windows nach Mikrofonzugriff fragt**: erlauben. (Einstellungen → Datenschutz und Sicherheit → Mikrofon → „Desktop-Apps den Zugriff erlauben")
3. **API-Key-Hygiene**: Der Key gehört ausschließlich in die Datei `.env` (steht in `.gitignore`). Falls ein Key versehentlich irgendwo öffentlich landet: auf platform.openai.com einen neuen erzeugen und in `.env` austauschen (App danach über das Tray-Menü beenden und neu starten).

---

## 🎙️ Bedienung

| Was du drückst | Was passiert |
|---|---|
| **Strg + Alt + U** | Aufnahme startet → **hoher Beep**, Tray-Punkt wird **rot** 🔴, unten mittig erscheint eine kleine Pill „Aufnahme läuft" |
| *(sprechen …)* | Einfach normal reden, gerne mit „ähm" — wird rausgefiltert |
| **Strg + Alt + U** (nochmal) | Aufnahme stoppt → **tiefer Beep**, Punkt wird **gelb** 🟡, die Pill zeigt animiert „Transkribiere …" |
| *(2–5 Sekunden warten)* | Der fertige Text erscheint am Cursor, Pill verschwindet, Punkt wird wieder **grau** ⚪ |

**Wichtig:** Vor dem Diktieren den Cursor in das Textfeld setzen, in dem der Text landen soll.

### Tray-Menü (Rechtsklick auf den Punkt)

- **✓ KI-Cleanup** — an/aus: Füllwörter entfernen + Zeichensetzung glätten (an = empfohlen)
- **Config öffnen** — Einstellungen ändern (siehe unten)
- **Beenden** — App schließen

### Töne verstehen

- **1× hoch** = Aufnahme läuft
- **1× tief** = Aufnahme gestoppt, wird verarbeitet
- **2× kurz** = Aufnahme war zu kurz (unter 0,5 s)
- **2× tief (Fehlerton)** = etwas ging schief → Sprechblase am Tray-Icon lesen

---

## ⚙️ Einstellungen (`config.json`)

Tray-Menü → „Config öffnen". Nach Änderungen: App beenden und `run.bat` neu starten.

| Einstellung | Standard | Wann ändern? |
|---|---|---|
| `hotkey` | `ctrl+alt+u` | Andere Taste gewünscht, z. B. `"f8"` (reagiert dann sogar minimal schneller) |
| `language` | `auto` | Auf `"de"` stellen, wenn du fast nur Deutsch diktierst — verbessert kurze Diktate |
| `cleanup_enabled` | `true` | `false` = Rohtext ohne KI-Nachbearbeitung (minimal schneller/günstiger) |
| `vocabulary_hint` | `""` | Eigennamen eintragen, die oft falsch erkannt werden: `"Acme GmbH, Musterstadt, n8n"` |
| `max_recording_seconds` | `300` | Sicherheits-Stopp — nach 5 Min. endet die Aufnahme automatisch |
| `overlay_enabled` | `true` | `false` = keine Status-Pill unten mittig (nur Tray-Icon + Töne) |

---

## 💰 Kosten

Ungefähr **0,3–0,4 Cent pro Diktat-Minute** (Transkription ~0,3 ct/Min + Cleanup ~0,01 ct). Selbst bei einer Stunde Diktieren pro Tag wären das unter 8 € im Monat — kommerzielle Diktier-Tools kosten zum Vergleich ~12–15 $/Monat.

---

## 🩹 Wenn etwas nicht klappt

| Problem | Lösung |
|---|---|
| „Kein Mikrofon verfügbar" | Windows-Einstellungen → Datenschutz → Mikrofon → Desktop-Apps erlauben. Prüfen, ob das Mikrofon/Headset verbunden ist |
| „OPENAI_API_KEY fehlt" | Key in `.env` prüfen (Datei liegt im Projektordner) |
| „Keine Internetverbindung" / API-Fehler | Dein Diktat ist **nicht verloren**: Es liegt als `last_recording.wav` im Ordner und kann mit `python src\transcriber.py` nachträglich in Text umgewandelt werden |
| Text erscheint nicht, aber kein Fehler | Ist der Cursor in einem Textfeld? Läuft das Zielprogramm als Administrator? (Dann blockt Windows das Einfügen — der Text liegt trotzdem im Clipboard: einfach `Strg+V` drücken) |
| Virenscanner meldet die App | False Positive — die `keyboard`-Bibliothek nutzt einen Tastatur-Hook für den Hotkey. Ausnahme hinzufügen |
| Sonstiges | In `flowdictate.log` (Projektordner) steht zu jedem Fehler die Ursache |

---

## 🧭 Was FlowDictate kann — und was nicht

**Kann:**
- Systemweit in jede App diktieren (Toggle-Hotkey)
- Deutsch, Englisch und ~100 weitere Sprachen (automatische Erkennung)
- App-Kontext-Erkennung (passt den Schreibstil automatisch an E-Mail vs. Chat an und generiert Programmcode in IDEs)
- Automatische Zeichensetzung + KI-Cleanup („ähm" weg, „das das" weg, Groß-/Kleinschreibung korrekt)
- Eigene Begriffe über `vocabulary_hint` bevorzugen
- Läuft unsichtbar im Tray, startet auf Wunsch mit Windows

**Kann (noch) nicht:**
- Kein Live-Text während des Sprechens — der Text kommt erst nach dem Stoppen (~2–5 s)
- Kein selbstlernendes Wörterbuch (nur der manuelle `vocabulary_hint`)
- Die **Fn-Taste** kann nicht als Hotkey dienen (wird von der Laptop-Firmware abgefangen)
- Kein Einfügen in Programme, die als **Administrator** laufen (Text liegt dann im Clipboard)
- Nur mit Internet nutzbar; Bilder im Clipboard gehen beim Diktieren verloren
- `run.bat` nicht doppelt starten (sonst reagiert der Hotkey doppelt)
