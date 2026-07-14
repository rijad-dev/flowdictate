"""Status-Pill unten mittig: zeigt Aufnahme- und Busy-Zustand.

tkinter ist nicht thread-sicher und läuft deshalb komplett in einem eigenen
Daemon-Thread; set_state()/stop() legen nur Kommandos in eine Queue und kehren
sofort zurück (der Hotkey-Hook-Thread darf nie blockieren).
"""

import ctypes
import gc
import logging
import math
import queue
import threading
import tkinter as tk

try:
    ctypes.windll.shcore.SetProcessDpiAwareness(1)
except Exception:
    pass

log = logging.getLogger(__name__)

# Win32 Extended-Window-Styles: nie Fokus nehmen (sonst ginge der Paste ins
# falsche Fenster), klick-durchlässig, kein Alt-Tab-Eintrag.
GWL_EXSTYLE = -20
WS_EX_NOACTIVATE = 0x08000000
WS_EX_TRANSPARENT = 0x00000020
WS_EX_TOOLWINDOW = 0x00000080

WIDTH, HEIGHT = 232, 44
MARGIN_BOTTOM = 120  # Abstand über der Taskleiste
FRAME_MS = 80

TRANSPARENT_COLOR = "#010203"  # wird per -transparentcolor ausgestanzt
PILL_COLOR = "#202020"
TEXT_COLOR = "#f0f0f0"
RECORD_COLOR = "#dc3232"
BUSY_COLOR = "#f0b428"
BUSY_DIM_COLOR = "#7a5c14"

STATE_TEXTS = {"recording": "Aufnahme läuft", "busy": "Transkribiere …"}


class Overlay:
    """API spiegelt tray.Tray: set_state("idle"|"recording"|"busy"), stop()."""

    def __init__(self, enabled: bool = True):
        self.enabled = enabled
        self._commands = queue.Queue()
        self._thread = None
        if enabled:
            self._thread = threading.Thread(
                target=self._run, name="overlay", daemon=True
            )
            self._thread.start()

    # -- Thread-sichere Schnittstelle (nur Queue, nie Tk) --------------------

    def set_state(self, state: str) -> None:
        if self.enabled:
            self._commands.put(state)

    def stop(self) -> None:
        if self.enabled:
            self._commands.put(None)
            if self._thread is not None:
                self._thread.join(timeout=1.0)

    # -- Ab hier: alles läuft ausschließlich im Overlay-Thread ---------------

    def _run(self) -> None:
        try:
            self._build_window()
            self._state = "idle"
            self._frame = 0
            self._anim_running = False
            self._root.after(50, self._poll)
            self._root.mainloop()
        except Exception:
            log.exception("Overlay-Thread abgestürzt — Anzeige deaktiviert")
            self.enabled = False
        finally:
            # Tcl-Interpreter muss im selben Thread freigegeben werden, sonst
            # "Tcl_AsyncDelete: async handler deleted by the wrong thread" beim Exit.
            self._canvas = None
            self._root = None
            gc.collect()

    def _build_window(self) -> None:
        self._root = tk.Tk()
        self._root.overrideredirect(True)
        self._root.attributes("-topmost", True)
        self._root.attributes("-transparentcolor", TRANSPARENT_COLOR)
        self._root.attributes("-alpha", 0.0)  # unsichtbar, bis Styles gesetzt sind
        
        try:
            import ctypes
            user32 = ctypes.windll.user32
            class POINT(ctypes.Structure):
                _fields_ = [("x", ctypes.c_long), ("y", ctypes.c_long)]
            pt = POINT()
            user32.GetCursorPos(ctypes.byref(pt))
            hMonitor = user32.MonitorFromPoint(pt, 2)
            
            class RECT(ctypes.Structure):
                _fields_ = [("left", ctypes.c_long), ("top", ctypes.c_long), 
                            ("right", ctypes.c_long), ("bottom", ctypes.c_long)]
            class MONITORINFO(ctypes.Structure):
                _fields_ = [("cbSize", ctypes.c_uint), ("rcMonitor", RECT), 
                            ("rcWork", RECT), ("dwFlags", ctypes.c_uint)]
            mi = MONITORINFO()
            mi.cbSize = ctypes.sizeof(MONITORINFO)
            user32.GetMonitorInfoW(hMonitor, ctypes.byref(mi))
            
            mon_left = mi.rcMonitor.left
            mon_bottom = mi.rcMonitor.bottom
            mon_width = mi.rcMonitor.right - mi.rcMonitor.left
            x = mon_left + (mon_width - WIDTH) // 2
            y = mon_bottom - HEIGHT - MARGIN_BOTTOM
        except Exception as e:
            log.warning(f"Monitor konnte nicht bestimmt werden: {e}")
            x = (self._root.winfo_screenwidth() - WIDTH) // 2
            y = self._root.winfo_screenheight() - HEIGHT - MARGIN_BOTTOM

        self._root.geometry(f"{WIDTH}x{HEIGHT}+{x}+{y}")

        self._canvas = tk.Canvas(
            self._root,
            width=WIDTH,
            height=HEIGHT,
            bg=TRANSPARENT_COLOR,
            highlightthickness=0,
        )
        self._canvas.pack()
        r = HEIGHT // 2
        self._canvas.create_oval(0, 0, 2 * r, HEIGHT, fill=PILL_COLOR, outline="")
        self._canvas.create_oval(
            WIDTH - 2 * r, 0, WIDTH, HEIGHT, fill=PILL_COLOR, outline=""
        )
        self._canvas.create_rectangle(
            r, 0, WIDTH - r, HEIGHT, fill=PILL_COLOR, outline=""
        )
        self._indicator = [
            self._canvas.create_oval(0, 0, 0, 0, fill="", outline="")
            for _ in range(3)
        ]
        self._text = self._canvas.create_text(
            75,
            HEIGHT // 2,
            text="",
            fill=TEXT_COLOR,
            font=("Segoe UI", 11),
            anchor="w",
        )

        # Fenster muss einmal gemappt sein, damit das HWND existiert; dank
        # alpha=0 bleibt dieser Moment unsichtbar.
        self._root.update_idletasks()
        self._root.update()
        self._apply_window_styles()
        self._root.withdraw()
        self._root.attributes("-alpha", 0.95)

    def _apply_window_styles(self) -> None:
        user32 = ctypes.windll.user32
        hwnd = user32.GetParent(self._root.winfo_id()) or self._root.winfo_id()
        style = user32.GetWindowLongPtrW(hwnd, GWL_EXSTYLE)
        user32.SetWindowLongPtrW(
            hwnd,
            GWL_EXSTYLE,
            style | WS_EX_NOACTIVATE | WS_EX_TRANSPARENT | WS_EX_TOOLWINDOW,
        )

    def _poll(self) -> None:
        try:
            while True:
                command = self._commands.get_nowait()
                if command is None:
                    self._root.destroy()
                    return
                self._apply_state(command)
        except queue.Empty:
            pass
        self._root.after(50, self._poll)

    def _apply_state(self, state: str) -> None:
        if state == self._state:
            return
        self._state = state
        if state == "idle":
            self._root.withdraw()
            return
        self._canvas.itemconfigure(self._text, text=STATE_TEXTS.get(state, ""))
        self._frame = 0
        self._draw_indicator()
        self._root.deiconify()
        self._root.attributes("-topmost", True)
        if not self._anim_running:
            self._anim_running = True
            self._root.after(FRAME_MS, self._animate)

    def _animate(self) -> None:
        if self._state == "idle":
            self._anim_running = False
            return
        self._frame += 1
        self._draw_indicator()
        self._root.after(FRAME_MS, self._animate)

    def _draw_indicator(self) -> None:
        cy = HEIGHT // 2
        if self._state == "recording":
            # Ein roter Punkt, Radius pulsiert.
            radius = 6 + 2 * math.sin(self._frame * 0.5)
            self._canvas.coords(
                self._indicator[0], 45 - radius, cy - radius, 45 + radius, cy + radius
            )
            self._canvas.itemconfigure(
                self._indicator[0], fill=RECORD_COLOR, outline=""
            )
            for dot in self._indicator[1:]:
                self._canvas.coords(dot, 0, 0, 0, 0)
        else:
            # Drei gelbe Punkte, die nacheinander aufleuchten und hüpfen.
            for i, dot in enumerate(self._indicator):
                phase = math.sin(self._frame * 0.55 - i * 0.9)
                lift = 3 * max(0.0, phase)
                bright = phase > 0.3
                x = 25 + i * 14
                self._canvas.coords(dot, x - 4, cy - 4 - lift, x + 4, cy + 4 - lift)
                self._canvas.itemconfigure(
                    dot, fill=BUSY_COLOR if bright else BUSY_DIM_COLOR, outline=""
                )


if __name__ == "__main__":
    import time

    logging.basicConfig(level=logging.INFO)
    overlay = Overlay()
    print("3 s Aufnahme-Anzeige …")
    overlay.set_state("recording")
    time.sleep(3)
    print("3 s Busy-Anzeige …")
    overlay.set_state("busy")
    time.sleep(3)
    print("verstecken, dann beenden")
    overlay.set_state("idle")
    time.sleep(1)
    overlay.stop()
