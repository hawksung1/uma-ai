"""Save screenshots of the game window for layout calibration.
Usage (Windows):  python tools/grab.py --title "Umamusume" --out shots --count 10 --interval 3
Press nothing; it just saves N frames. Navigate in-game between shots."""
import argparse, time
from pathlib import Path
import cv2
from uma_ai.capture import find_window, grab

ap = argparse.ArgumentParser()
ap.add_argument("--title", default="Umamusume")
ap.add_argument("--out", default="shots")
ap.add_argument("--list", action="store_true", help="print visible window titles and exit")
ap.add_argument("--method", default="printwindow", choices=["printwindow", "screen"])
ap.add_argument("--count", type=int, default=10)
ap.add_argument("--interval", type=float, default=3.0)
a = ap.parse_args()
if a.list:
    import win32gui
    win32gui.EnumWindows(lambda h, _: print(win32gui.GetWindowText(h)) if win32gui.IsWindowVisible(h) and win32gui.GetWindowText(h) else None, None)
    raise SystemExit
hwnd = find_window(a.title)
if not hwnd:
    raise SystemExit(f"window containing '{a.title}' not found")
Path(a.out).mkdir(exist_ok=True)
for i in range(a.count):
    img, _ = grab(hwnd, a.method)
    cv2.imwrite(f"{a.out}/shot_{i:02d}.png", img)
    print("saved", i, img.shape)
    time.sleep(a.interval)
