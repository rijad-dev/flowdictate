"""FlowDictate — systemweites Diktieren per Hotkey.

Threading: pystray besetzt den Main-Thread; der Hotkey läuft im Hook-Thread der
keyboard-Bibliothek; die Pipeline läuft in Daemon-Worker-Threads (controller.py).
"""

import logging
import logging.handlers
import os
import threading
import time

import keyboard

import config
from cleaner import Cleaner
from controller import Controller
from inserter import Inserter
from overlay import Overlay
from recorder import Recorder
from sounds import Sounds
from transcriber import Transcriber
from tray import Tray

log = logging.getLogger(__name__)


def _setup_logging() -> None:
    handler = logging.handlers.RotatingFileHandler(
        config.LOG_PATH, maxBytes=1_000_000, backupCount=1, encoding="utf-8"
    )
    logging.basicConfig(
        level=logging.INFO,
        handlers=[handler],
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )


def main() -> None:
    _setup_logging()
    cfg = config.load_config()

    hotkey = cfg["hotkey"]
    hotkey_warning = None
    if not config.validate_hotkey(hotkey):
        hotkey = config.DEFAULTS["hotkey"]
        hotkey_warning = f"Ungültiger Hotkey in config.json — nutze {hotkey}."
        log.warning(hotkey_warning)

    sounds = Sounds(cfg["sounds_enabled"])
    recorder = Recorder(cfg["sample_rate"], cfg["max_recording_seconds"])
    transcriber = Transcriber(cfg)
    cleaner = Cleaner(cfg)
    inserter = Inserter(cfg["paste_restore_delay_ms"])
    overlay = Overlay(cfg["overlay_enabled"], level_provider=recorder.get_level)

    def toggle_cleanup():
        cfg["cleanup_enabled"] = not cfg["cleanup_enabled"]
        config.save_config(cfg)
        tray.refresh_menu()

    def open_config():
        os.startfile(config.CONFIG_PATH)

    def quit_app():
        keyboard.unhook_all()
        controller.shutdown()
        overlay.stop()
        tray.stop()

    tray = Tray(
        is_cleanup_enabled=lambda: cfg["cleanup_enabled"],
        on_toggle_cleanup=toggle_cleanup,
        on_open_config=open_config,
        on_quit=quit_app,
    )
    controller = Controller(
        cfg, recorder, transcriber, cleaner, inserter, sounds, tray, overlay
    )
    keyboard.add_hotkey(hotkey, controller.toggle, suppress=False)
    log.info("FlowDictate gestartet — Hotkey: %s", hotkey)

    def startup_notices():
        # Balloons funktionieren erst, wenn das Tray-Icon steht — kurz warten.
        time.sleep(2.0)
        if hotkey_warning:
            tray.notify(hotkey_warning)
        if config.load_api_key() is None:
            tray.notify(config.API_KEY_MISSING_MSG)

    threading.Thread(target=startup_notices, daemon=True).start()

    tray.run()  # blockiert bis „Beenden"


if __name__ == "__main__":
    main()
