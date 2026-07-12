# CLAUDE.md — FlowDictate

Systemweites Diktier-Tool für Windows 11. Python-Tray-App: Toggle-Hotkey → Mikrofon-Aufnahme → OpenAI-Transkription → KI-Cleanup → Clipboard-Paste ins fokussierte Fenster.

## Architektur

- `src/main.py` — Wiring: Config → Komponenten → Hotkey → Tray-Loop
- `src/controller.py` — Zustandsmaschine (`idle → recording → busy → idle`) + Pipeline-Worker. **Kern-Korrektheitsrisiko**: Alle Zustandswechsel laufen lock-geschützt in `toggle()`; der Hotkey-Callback (Hook-Thread der `keyboard`-Lib) darf nie blockieren.
- `src/recorder.py` — `sounddevice.RawInputStream` (int16, 16 kHz mono, kein numpy)
- `src/transcriber.py` / `src/cleaner.py` — OpenAI API (Key wird pro Request neu aus `.env` gelesen)
- `src/inserter.py` — Clipboard sichern → Strg+V → wiederherstellen; wartet erst, bis Modifier-Tasten losgelassen sind
- `src/tray.py` — pystray; blockiert den Main-Thread
- `src/overlay.py` — Status-Pill unten mittig (tkinter im eigenen Daemon-Thread; `set_state()` ist thread-sicher via Queue). **Darf nie den Fokus stehlen** (`WS_EX_NOACTIVATE`), sonst geht der Paste ins falsche Fenster.

## Regeln

- `.env` enthält den API-Key — niemals committen oder ausgeben (steht in `.gitignore`).
- Dateien unter 500 Zeilen halten; Code nur in `src/`.
- Nutzerfeedback läuft ausschließlich über Beep + Tray-Balloon + Status-Pill-Overlay + `flowdictate.log` (kein Konsolenfenster).
- Cleanup-Fehler dürfen nie Text verlieren: bei Problemen Rohtext einfügen.

## Testen

Jedes Modul hat einen `__main__`-Harness (`python src\<modul>.py`):
- `config.py` — Config validieren, Key-Status
- `recorder.py` — 3 s aufnehmen → `test.wav`
- `transcriber.py [pfad.wav]` — WAV transkribieren (braucht echten Key)
- `cleaner.py ["text"]` — Cleanup-Pass testen
- `inserter.py [--paste]` — Clipboard-Roundtrip; mit `--paste` echtes Einfügen
- `overlay.py` — Status-Pill 3 s recording, 3 s busy zeigen

Voller Durchlauf: `run.bat` starten, in Notepad diktieren (siehe README, Abschnitt Verifikation im Plan).
