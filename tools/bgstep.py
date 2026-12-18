"""Background input test (no focus, no real cursor): posts mouse messages straight to the game window.
Run through the elevated bridge:  bridge.py runs this when a cmd line starts with 'bg'.
  python tools/bgstep.py "click 204 611" "wait 1"
Coordinates are client pixels. Saves shots/cur.png via Windows Graphics Capture (works while occluded)."""
import sys, time, ctypes
import win32api, win32con, win32gui
import cv2, numpy as np
from windows_capture import WindowsCapture

hwnd = win32gui.FindWindow(None, "umamusume")
if not hwnd:
    raise SystemExit("game window not found")


def children(h):
    out = []
    win32gui.EnumChildWindows(h, lambda c, _: out.append(c), None)
    return out


targets = [hwnd] + children(hwnd)
print("targets", [(hex(t), win32gui.GetClassName(t)) for t in targets])


def post(msg, wp, x, y):
    lp = (int(y) << 16) | (int(x) & 0xFFFF)
    for t in targets:
        win32gui.SendMessage(t, msg, wp, lp)


def click(x, y):
    for t in targets:
        win32gui.SendMessage(t, win32con.WM_ACTIVATE, 1, 0); win32gui.SendMessage(t, win32con.WM_SETFOCUS, 0, 0)
    post(win32con.WM_SETCURSOR, hwnd, 1 | (win32con.WM_LBUTTONDOWN << 16), 0)
    post(win32con.WM_MOUSEMOVE, 0, x, y); time.sleep(0.05)
    post(win32con.WM_LBUTTONDOWN, win32con.MK_LBUTTON, x, y); time.sleep(0.06)
    post(win32con.WM_LBUTTONUP, 0, x, y); time.sleep(0.5)


def snap(path="shots/cur.png"):
    cap = WindowsCapture(cursor_capture=False, draw_border=False, window_name="umamusume")
    ok = {"v": False}

    @cap.event
    def on_frame_arrived(frame, ctl):
        cv2.imwrite(path, np.ascontiguousarray(frame.convert_to_bgr().frame_buffer))
        ok["v"] = True
        ctl.stop()

    @cap.event
    def on_closed():
        pass

    c = cap.start_free_threaded()
    t0 = time.time()
    while not ok["v"] and time.time() - t0 < 8:
        time.sleep(0.05)
    c.stop()


for act in sys.argv[1:]:
    p = act.split()
    if p[0] == "click":
        click(float(p[1]), float(p[2]))
    elif p[0] == "wait":
        time.sleep(float(p[1]))
snap()
print("saved")

