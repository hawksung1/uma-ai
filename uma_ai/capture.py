"""Window capture without game-memory access.
Primary: PrintWindow (captures the window itself even if other windows cover it).
Fallback: mss screen grab of the client rect (needs the window to be on top)."""
from __future__ import annotations
import ctypes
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


def grab(hwnd, method: str = "printwindow") -> tuple[np.ndarray, tuple[int, int]]:
    """Returns BGR image of the client area and its screen origin."""
    img = grab_printwindow(hwnd) if method == "printwindow" else grab_screen(hwnd)
    x, y, _, _ = client_rect(hwnd)
    return img, (x, y)
