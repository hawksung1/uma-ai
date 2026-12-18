"""Window capture. Uses mss on the window rect (Windows). No game-memory access."""
from __future__ import annotations
import numpy as np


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


def grab(hwnd) -> tuple[np.ndarray, tuple[int, int]]:
    """Returns BGR image of the client area and its screen origin."""
    import mss
    x, y, w, h = client_rect(hwnd)
    with mss.mss() as sct:
        shot = sct.grab({"left": x, "top": y, "width": w, "height": h})
    return np.array(shot)[:, :, :3], (x, y)
