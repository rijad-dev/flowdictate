"""System-Tray: Status-Icon (grau/rot/gelb), Menü, Benachrichtigungen."""

import logging

import pystray
from PIL import Image, ImageDraw

log = logging.getLogger(__name__)

STATE_COLORS = {
    "idle": (128, 128, 128, 255),
    "recording": (220, 50, 50, 255),
    "busy": (240, 180, 40, 255),
}
STATE_TITLES = {
    "idle": "FlowDictate — bereit",
    "recording": "FlowDictate — Aufnahme läuft",
    "busy": "FlowDictate — transkribiert …",
}


def _circle_icon(color) -> Image.Image:
    image = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    draw.ellipse((8, 8, 56, 56), fill=color)
    return image


class Tray:
    def __init__(self, is_cleanup_enabled, on_toggle_cleanup, on_open_config, on_quit):
        self._icons = {state: _circle_icon(color) for state, color in STATE_COLORS.items()}
        menu = pystray.Menu(
            pystray.MenuItem(
                "KI-Cleanup",
                lambda icon, item: on_toggle_cleanup(),
                checked=lambda item: is_cleanup_enabled(),
            ),
            pystray.MenuItem("Config öffnen", lambda icon, item: on_open_config()),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem("Beenden", lambda icon, item: on_quit()),
        )
        self._icon = pystray.Icon(
            "flowdictate",
            icon=self._icons["idle"],
            title=STATE_TITLES["idle"],
            menu=menu,
        )

    def run(self) -> None:
        """Blockiert bis stop() — muss im Main-Thread laufen."""
        self._icon.run()

    def stop(self) -> None:
        self._icon.stop()

    def set_state(self, state: str) -> None:
        self._icon.icon = self._icons[state]
        self._icon.title = STATE_TITLES[state]

    def refresh_menu(self) -> None:
        self._icon.update_menu()

    def notify(self, message: str, title: str = "FlowDictate") -> None:
        try:
            self._icon.notify(message, title)
        except Exception:
            log.exception("Tray-Benachrichtigung fehlgeschlagen: %s", message)
