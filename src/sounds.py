"""Akustisches Feedback über winsound. Beep() blockiert — nie im Hook-Thread aufrufen."""

import winsound


class Sounds:
    def __init__(self, enabled: bool = True):
        self.enabled = enabled

    def _beep(self, freq: int, ms: int) -> None:
        if not self.enabled:
            return
        try:
            winsound.Beep(freq, ms)
        except RuntimeError:
            pass

    def start(self) -> None:
        self._beep(880, 120)

    def stop(self) -> None:
        self._beep(660, 120)

    def busy(self) -> None:
        self._beep(440, 60)

    def too_short(self) -> None:
        self._beep(520, 80)
        self._beep(520, 80)

    def error(self) -> None:
        self._beep(220, 150)
        self._beep(220, 150)
