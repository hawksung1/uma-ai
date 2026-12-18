"""Window capture without game-memory access.
Default: mss screen grab of the client rect after bringing the window to front
(PrintWindow returns an all-black frame for this DirectX client; kept as an option)."""
from __future__ import annotations
import ctypes
from typing import Iterable, Protocol

import numpy as np

try:
    ctypes.windll.shcore.SetProcessDpiAwareness(2)
except Exception:
    pass


def find_window(title_substr: str):
    import win32gui  # Windows only
    found = []
    def cb(hwnd, _):
        if win32gui.IsWindowVisible(hwnd) and title_substr.lower() in win32gui.GetWindowText(hwnd).lower():
            found.append(hwnd)
    win32gui.EnumWindows(cb, None)
    return found[0] if found else None


def client_rect(hwnd) -> tuple[int, int, int, int]:
    import win32gui
    l, t, r, b = win32gui.GetClientRect(hwnd)
    x, y = win32gui.ClientToScreen(hwnd, (0, 0))
    return x, y, r - l, b - t


def grab_printwindow(hwnd) -> np.ndarray:
    """BGR image of the client area via PrintWindow(PW_CLIENTONLY|PW_RENDERFULLCONTENT)."""
    import win32gui, win32ui
    _, _, w, h = client_rect(hwnd)
    hdc = win32gui.GetWindowDC(hwnd)
    src = win32ui.CreateDCFromHandle(hdc)
    mem = src.CreateCompatibleDC()
    bmp = win32ui.CreateBitmap()
    bmp.CreateCompatibleBitmap(src, w, h)
    mem.SelectObject(bmp)
    ctypes.windll.user32.PrintWindow(hwnd, mem.GetSafeHdc(), 1 | 2)
    raw = bmp.GetBitmapBits(True)
    img = np.frombuffer(raw, dtype=np.uint8).reshape(h, w, 4)[:, :, :3].copy()
    win32gui.DeleteObject(bmp.GetHandle()); mem.DeleteDC(); src.DeleteDC(); win32gui.ReleaseDC(hwnd, hdc)
    return img


def grab_screen(hwnd) -> np.ndarray:
    import mss
    x, y, w, h = client_rect(hwnd)
    with mss.mss() as sct:
        return np.array(sct.grab({"left": x, "top": y, "width": w, "height": h}))[:, :, :3]


def focus(hwnd, wait: float = 0.6):
    import time, win32con, win32gui
    win32gui.ShowWindow(hwnd, win32con.SW_SHOWNORMAL)
    try:
        win32gui.SetForegroundWindow(hwnd)
    except Exception:
        pass
    time.sleep(wait)


def grab(hwnd, method: str = "screen") -> tuple[np.ndarray, tuple[int, int]]:
    """Returns BGR image of the client area and its screen origin."""
    if method == "printwindow":
        img = grab_printwindow(hwnd)
    else:
        focus(hwnd)
        img = grab_screen(hwnd)
    x, y, _, _ = client_rect(hwnd)
    return img, (x, y)


# ---------------------------------------------------------------- interface
class Capture(Protocol):
    """Source of BGR frames of the game window (raw, incl. WGC title bar)."""
    def frame(self) -> np.ndarray | None: ...
    def close(self) -> None: ...


class FakeCapture:
    """Replays a fixed list of frames (last one repeats). For tests."""
    def __init__(self, frames: Iterable[np.ndarray]):
        self._frames = list(frames)
        self._i = 0

    def frame(self):
        if not self._frames:
            return None
        f = self._frames[min(self._i, len(self._frames) - 1)]
        self._i += 1
        return f

    def close(self):
        pass


class WgcCapture:
    """Windows Graphics Capture (same logic as tools/wgc_grab.py): background-safe,
    no focus needed. Keeps the latest frame from a free-threaded capture."""
    def __init__(self, window_name: str = "umamusume"):
        from windows_capture import WindowsCapture  # Windows only
        self._latest = None
        cap = WindowsCapture(cursor_capture=False, draw_border=False, window_name=window_name)

        @cap.event
        def on_frame_arrived(frame, ctl):
            self._latest = np.ascontiguousarray(frame.convert_to_bgr().frame_buffer)

        @cap.event
        def on_closed():
            pass

        self._ctl = cap.start_free_threaded()

    def frame(self):
        return self._latest

    def close(self):
        self._ctl.stop()
