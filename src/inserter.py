"""Text in das fokussierte Fenster einfügen: Clipboard sichern → pasten → wiederherstellen."""

import logging
import time

import keyboard
import pyperclip

log = logging.getLogger(__name__)

CLIPBOARD_RETRIES = 3
CLIPBOARD_RETRY_DELAY = 0.1
MODIFIER_KEYS = ("ctrl", "alt", "shift", "windows")
MODIFIER_WAIT_TIMEOUT = 1.0


class InsertError(Exception):
    """Einfügen fehlgeschlagen; Text liegt ggf. noch im Clipboard."""


class Inserter:
    def __init__(self, restore_delay_ms: int):
        self._restore_delay = restore_delay_ms / 1000.0

    def insert(self, text: str) -> None:
        previous = self._read_clipboard()
        self._write_clipboard(text)
        self._wait_for_modifier_release()
        try:
            keyboard.send("ctrl+v")
        except Exception as exc:
            raise InsertError(
                "Einfügen fehlgeschlagen — Text liegt im Clipboard (Strg+V)."
            ) from exc
        time.sleep(self._restore_delay)
        # Nicht-Text-Inhalte (Bilder etc.) lassen sich nicht sichern; in dem Fall
        # bleibt das Transkript im Clipboard, statt es durch Leere zu ersetzen.
        if previous:
            self._write_clipboard(previous, best_effort=True)

    def _read_clipboard(self) -> str:
        for _ in range(CLIPBOARD_RETRIES):
            try:
                return pyperclip.paste()
            except pyperclip.PyperclipException:
                time.sleep(CLIPBOARD_RETRY_DELAY)
        log.warning("Clipboard nicht lesbar — vorheriger Inhalt wird nicht wiederhergestellt")
        return ""

    def _write_clipboard(self, text: str, best_effort: bool = False) -> None:
        for _ in range(CLIPBOARD_RETRIES):
            try:
                pyperclip.copy(text)
                return
            except pyperclip.PyperclipException:
                time.sleep(CLIPBOARD_RETRY_DELAY)
        if best_effort:
            log.warning("Clipboard konnte nicht wiederhergestellt werden")
            return
        raise InsertError("Clipboard ist blockiert — Einfügen fehlgeschlagen.")

    @staticmethod
    def _wait_for_modifier_release() -> None:
        # Der Hotkey enthält Strg/Alt: solange die noch gedrückt sind, käme statt
        # Strg+V z. B. Strg+Alt+V an. Kurz warten, bis alle Modifier los sind.
        deadline = time.monotonic() + MODIFIER_WAIT_TIMEOUT
        while time.monotonic() < deadline:
            if not Inserter._modifier_down():
                return
            time.sleep(0.02)

    @staticmethod
    def _modifier_down() -> bool:
        for key in MODIFIER_KEYS:
            try:
                if keyboard.is_pressed(key):
                    return True
            except ValueError:
                continue
        return False


if __name__ == "__main__":
    import sys

    logging.basicConfig(level=logging.INFO)
    inserter = Inserter(restore_delay_ms=300)
    if "--paste" in sys.argv:
        print("3 Sekunden Zeit, ein Textfeld (z. B. Notepad) zu fokussieren …")
        time.sleep(3)
        inserter.insert("FlowDictate-Test: äöü ß — Grüße aus Musterstadt!")
        print("Eingefügt. Vorheriges Clipboard sollte wiederhergestellt sein.")
    else:
        before = pyperclip.paste()
        pyperclip.copy("clipboard-test-inhalt")
        restored = pyperclip.paste()
        pyperclip.copy(before)
        print("Clipboard-Roundtrip OK:", restored == "clipboard-test-inhalt")
        print("Voller Paste-Test: python src\\inserter.py --paste")
