"""Zustandsmaschine und Diktat-Pipeline: Aufnahme → Transkription → Cleanup → Einfügen."""

import logging
import threading
import time
import ctypes
from ctypes import wintypes

import config
from inserter import InsertError
from recorder import RecorderError
from transcriber import TranscriptionError

log = logging.getLogger(__name__)

# Zustandsnamen entsprechen den Tray-Icon-Zuständen.
IDLE, RECORDING, TRANSCRIBING = "idle", "recording", "busy"

DEBOUNCE_SECONDS = 0.3  # Tasten-Auto-Repeat abfangen
MIN_DURATION_SECONDS = 0.5


class Controller:
    def __init__(self, cfg, recorder, transcriber, cleaner, inserter, sounds, tray, overlay):
        self._cfg = cfg
        self._recorder = recorder
        self._transcriber = transcriber
        self._cleaner = cleaner
        self._inserter = inserter
        self._sounds = sounds
        self._tray = tray
        self._overlay = overlay
        self._state = IDLE
        self._lock = threading.Lock()
        self._last_toggle = 0.0
        self._cap_timer = None
        self._current_context = None

    def toggle(self) -> None:
        """Hotkey-Einstieg — läuft im Hook-Thread und muss sofort zurückkehren."""
        with self._lock:
            now = time.monotonic()
            if now - self._last_toggle < DEBOUNCE_SECONDS:
                return
            self._last_toggle = now
            if self._state == IDLE:
                self._state = RECORDING
                worker = self._start_recording
            elif self._state == RECORDING:
                self._state = TRANSCRIBING
                worker = self._run_pipeline
            else:
                worker = self._sounds.busy  # Transkription läuft noch: nur Blip
        threading.Thread(target=worker, daemon=True).start()

    def _start_recording(self) -> None:
        if config.load_api_key() is None:
            self._fail_to_idle(config.API_KEY_MISSING_MSG)
            return
        try:
            self._recorder.start()
            self._current_context = self._get_active_context()
        except RecorderError as exc:
            self._fail_to_idle(str(exc))
            return
        with self._lock:
            if self._state != RECORDING:
                # Nutzer hat schon wieder gestoppt, bevor der Stream offen war —
                # Stream verwerfen, sonst liefe die Aufnahme unsichtbar weiter.
                self._recorder.stop()
                return
            self._cap_timer = threading.Timer(
                self._cfg["max_recording_seconds"], self.toggle
            )
            self._cap_timer.daemon = True
            self._cap_timer.start()
        self._set_ui_state(RECORDING)
        self._sounds.start()

    def _run_pipeline(self) -> None:
        try:
            with self._lock:
                if self._cap_timer is not None:
                    self._cap_timer.cancel()
                    self._cap_timer = None
            wav_bytes, duration = self._recorder.stop()
            self._sounds.stop()
            self._set_ui_state(TRANSCRIBING)
            if duration < MIN_DURATION_SECONDS:
                self._sounds.too_short()
                self._tray.notify("Aufnahme zu kurz.")
                return
            try:
                text = self._transcriber.transcribe(wav_bytes)
            except TranscriptionError as exc:
                self._save_last_recording(wav_bytes)
                self._sounds.error()
                self._tray.notify(f"{exc} Aufnahme gesichert als last_recording.wav.")
                return
            if not text:
                self._tray.notify("Nichts erkannt.")
                return
            if self._cfg["cleanup_enabled"]:
                text = self._cleaner.clean(text, self._current_context)
            try:
                self._inserter.insert(text)
            except InsertError as exc:
                self._sounds.error()
                self._tray.notify(str(exc))
        except Exception:
            log.exception("Unerwarteter Pipeline-Fehler")
            self._sounds.error()
            self._tray.notify("Unerwarteter Fehler — Details in flowdictate.log.")
        finally:
            with self._lock:
                self._state = IDLE
            self._set_ui_state(IDLE)

    def shutdown(self) -> None:
        with self._lock:
            if self._cap_timer is not None:
                self._cap_timer.cancel()
                self._cap_timer = None
        if self._recorder.is_recording:
            try:
                self._recorder.stop()
            except Exception:
                log.exception("Recorder-Stopp beim Beenden fehlgeschlagen")

    def _fail_to_idle(self, message: str) -> None:
        log.error(message)
        self._sounds.error()
        self._tray.notify(message)
        with self._lock:
            self._state = IDLE
        self._set_ui_state(IDLE)

    def _set_ui_state(self, state: str) -> None:
        self._tray.set_state(state)
        self._overlay.set_state(state)

    def _save_last_recording(self, wav_bytes: bytes) -> None:
        try:
            config.LAST_RECORDING_PATH.write_bytes(wav_bytes)
        except OSError:
            log.exception("last_recording.wav konnte nicht gespeichert werden")

    def _get_active_context(self) -> dict | None:
        try:
            user32 = ctypes.windll.user32
            kernel32 = ctypes.windll.kernel32
            hwnd = user32.GetForegroundWindow()
            if not hwnd:
                return None
            length = user32.GetWindowTextLengthW(hwnd)
            title = ctypes.create_unicode_buffer(length + 1)
            user32.GetWindowTextW(hwnd, title, length + 1)
            
            pid = wintypes.DWORD()
            user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
            
            h_process = kernel32.OpenProcess(0x1000, False, pid)
            exe_name = "Unknown"
            if h_process:
                exe_path = ctypes.create_unicode_buffer(260)
                size = wintypes.DWORD(260)
                if kernel32.QueryFullProcessImageNameW(h_process, 0, exe_path, ctypes.byref(size)):
                    exe_name = __import__("os").path.basename(exe_path.value)
                kernel32.CloseHandle(h_process)
                
            return {"title": title.value, "app": exe_name}
        except Exception as e:
            log.warning(f"Kontext-Erkennung fehlgeschlagen: {e}")
            return None
