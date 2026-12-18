"""Mouse input with small random jitter/delay. Coordinates are normalized to the window."""
from __future__ import annotations
import random
import time


def click_norm(origin: tuple[int, int], size: tuple[int, int], pt: list[float], dry_run: bool = True):
    x = int(origin[0] + pt[0] * size[0] + random.uniform(-4, 4))
    y = int(origin[1] + pt[1] * size[1] + random.uniform(-4, 4))
    if dry_run:
        print(f"[dry-run] click ({x},{y})")
        return
    import ctypes
    ctypes.windll.user32.SetCursorPos(x, y)
    time.sleep(random.uniform(0.05, 0.15))
    ctypes.windll.user32.mouse_event(0x0002, 0, 0, 0, 0)  # left down
    time.sleep(random.uniform(0.04, 0.10))
    ctypes.windll.user32.mouse_event(0x0004, 0, 0, 0, 0)  # left up
    time.sleep(random.uniform(0.4, 0.9))
