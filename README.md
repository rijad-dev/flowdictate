# FlowDictate

Systemweites Diktieren für Windows 11: Hotkey drücken → sprechen → Hotkey drücken → der Text erscheint bereinigt im gerade fokussierten Textfeld (Word, Browser, VS Code, WhatsApp Web …). Inspiriert von kommerziellen Diktier-Tools wie Wispr Flow, aber selbst gebaut, vollständig lokal konfigurierbar und mit ~0,3 Cent pro Diktat-Minute um ein Vielfaches günstiger.

## Warum dieses Projekt

Sprechen ist im Schnitt etwa 4× schneller als Tippen. Ich wollte E-Mails, Chat-Nachrichten und Notizen einfach ins Mikrofon sprechen können — überall im System, nicht nur in einer bestimmten App. Kommerzielle Tools kosten dafür 12–15 $ im Monat; FlowDictate erledigt dasselbe Kernproblem mit dem eigenen OpenAI-Key für ein paar Cent.

> **Einordnung:** FlowDictate ist ein persönliches Produktivitäts-Tool für den lokalen Eigengebrauch — es läuft mit deinem eigenen API-Key auf deinem eigenen Rechner. Es erhebt bewusst nicht den Anspruch einer öffentlich betriebenen Software (kein Installer, kein Auto-Update, keine gehärtete Distribution).

## Beispiel

| Gesprochen (Roh-Transkript) | Eingefügter Text (nach Cleanup) |
|---|---|
| „ähm ja also hallo herr müller ähm ich wollte fragen ob wir das das meeting am donnerstag auf 15 uhr verschieben können" | „Hallo Herr Müller, ich wollte fragen, ob wir das Meeting am Donnerstag auf 15 Uhr verschieben können." |

## Schnellstart

Voraussetzungen: Windows 11, Python 3.10+, ein Mikrofon, ein [OpenAI-API-Key](https://platform.openai.com/api-keys).

1. Abhängigkeiten installieren:
   ```
   pip install -r requirements.txt
   ```
2. `.env.example` nach `.env` kopieren und den eigenen OpenAI-Key eintragen:
   ```
   OPENAI_API_KEY=sk-DEIN-KEY-HIER
   ```
3. Starten per Doppelklick auf `run.bat` — ein graues Icon erscheint im System-Tray. Fertig.

## Benutzung

| Aktion | Bedeutung |
|---|---|
| **Strg+Alt+U** | Aufnahme starten (hoher Beep, Icon rot, Status-Pill „Aufnahme läuft" unten mittig) |
| **Strg+Alt+U** erneut | Aufnahme stoppen (tiefer Beep, Icon gelb, Pill zeigt „Transkribiere …") → nach ~2–5 s steht der Text am Cursor |
| Tray-Icon → Rechtsklick | KI-Cleanup an/aus, Config öffnen, Beenden |

Kosten: ~0,3 Cent pro Diktat-Minute (OpenAI `gpt-4o-mini-transcribe` + Cleanup mit `gpt-4o-mini`).

## Konfiguration (`config.json`)

Wird beim ersten Start automatisch erzeugt. Wichtige Schlüssel:

| Schlüssel | Default | Bedeutung |
|---|---|---|
| `hotkey` | `ctrl+alt+u` | Start/Stopp-Taste. Alternativ z. B. `f8` (dann entfällt das Warten auf losgelassene Modifier-Tasten) |
| `language` | `auto` | `auto`, `de` oder `en` — `de` verbessert kurze deutsche Diktate |
| `cleanup_enabled` | `true` | Füllwörter („ähm") entfernen, Zeichensetzung glätten |
| `cleanup_max_tokens` | `4000` | Kosten-Cap für die Cleanup-Antwort; bei Abschneiden wird der Rohtext eingefügt |
| `max_recording_seconds` | `300` | Sicherheits-Cap: Aufnahme stoppt automatisch |
| `overlay_enabled` | `true` | Status-Pill unten mittig (Aufnahme-/Transkriptions-Anzeige) an/aus |
| `vocabulary_hint` | `""` | Eigennamen für bessere Erkennung, z. B. `"Acme GmbH, Musterstadt, n8n"` |

Nach Änderungen an `config.json`: App über das Tray-Menü beenden und neu starten.

## App-Kontext-Erkennung

FlowDictate erkennt automatisch das fokussierte Fenster (App-Name und Fenstertitel) und übergibt diese Information an die KI. 
Der Schreibstil passt sich automatisch an (z. B. formeller in E-Mails, lockerer in Messengern).
**Programmcode** wird von der KI **nur dann** ausgegeben, wenn du dich in einer bekannten IDE oder einem Code-Editor (wie VS Code, PyCharm, IntelliJ) befindest **oder** wenn du dein Diktat explizit mit "Schreibe Code: ..." beginnst. In alltäglichen Anwendungen (wie Chrome, Outlook oder Word) wird zwingend normaler Fließtext geschrieben, selbst wenn das Diktat nach Code klingt.

## Autostart (optional)

`Win+R` → `shell:startup` → Enter → Verknüpfung zu `run.bat` in den Ordner legen.

## Fehlerbehebung

- **„Kein Mikrofon verfügbar"**: Windows-Einstellungen → Datenschutz und Sicherheit → Mikrofon → „Desktop-Apps den Zugriff erlauben" aktivieren.
- **„OPENAI_API_KEY fehlt"**: Platzhalter in `.env` durch den echten Key ersetzen.
- **API-Fehler / offline**: Die Aufnahme geht nicht verloren — sie liegt als `last_recording.wav` im Projektordner und kann mit `python src\transcriber.py` nachträglich transkribiert werden.
- **Virenscanner-Warnung**: Die `keyboard`-Bibliothek nutzt einen globalen Tastatur-Hook (für den Hotkey) — manche Scanner stufen das als verdächtig ein. Das ist ein False Positive.
- Details zu jedem Fehler stehen in `flowdictate.log`.

## Bekannte Grenzen

- Kein Live-Streaming: Text erscheint erst nach dem Stoppen (~2–5 s Latenz).
- Kein selbstlernendes Wörterbuch (nur `vocabulary_hint`).
- Die Fn-Taste kann kein Hotkey sein (wird von der Laptop-Firmware abgefangen, nicht von Windows).
- Kein Einfügen in als Administrator laufende Fenster (Windows-Sicherheitsgrenze UIPI); der Text liegt dann im Clipboard.
- Nicht-Text-Clipboard-Inhalte (Bilder) gehen beim Wiederherstellen verloren; Transkripte tauchen in der Windows-Clipboard-Historie (Win+V) auf.
- Nur online nutzbar; keine Stille-Erkennung (nur der Zeit-Cap).
- `run.bat` nicht doppelt starten — zwei Instanzen würden den Hotkey doppelt auslösen (Beenden über das Tray-Menü).

## Lizenz

MIT — siehe [LICENSE](LICENSE).
