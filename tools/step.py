"""Run a few input actions against the game window, then save the resulting screen.
Coordinates are client-area pixels (window is ~408x725).
  python tools/step.py "click 200 300" "wait 1.5" "drag 200 600 200 300" "key esc"
Always ends with a screenshot at shots/cur.png."""
import sys, time, ctypes, random, runpy
if len(sys.argv) > 1 and sys.argv[1] == 'bg':
    sys.argv = ['bgstep.py'] + sys.argv[2:]
    runpy.run_path('tools/bgstep.py', run_name='__main__')
    raise SystemExit(0)
import cv2
from uma_ai.capture import find_window, grab, client_rect, focus

U = ctypes.windll.user32
hwnd = find_window("umamusume")
if not hwnd:
    raise SystemExit("game window not found")
focus(hwnd)
ox, oy, w, h = client_rect(hwnd)

def mv(x, y): U.SetCursorPos(int(ox + x), int(oy + y))
def down(): U.mouse_event(0x0002, 0, 0, 0, 0)
def up(): U.mouse_event(0x0004, 0, 0, 0, 0)

for act in sys.argv[1:]:
    p = act.split()
    if p[0] == "click":
        mv(float(p[1]) + random.uniform(-2, 2), float(p[2]) + random.uniform(-2, 2)); time.sleep(0.08); down(); time.sleep(0.06); up(); time.sleep(0.5)
    elif p[0] == "drag":
        x1, y1, x2, y2 = map(float, p[1:5]); mv(x1, y1); time.sleep(0.1); down()
        for i in range(1, 21):
            mv(x1 + (x2 - x1) * i / 20, y1 + (y2 - y1) * i / 20); time.sleep(0.02)
        up(); time.sleep(0.6)
    elif p[0] == "wait":
        time.sleep(float(p[1]))
    elif p[0] == "key" and p[1] == "esc":
        U.keybd_event(0x1B, 0, 0, 0); U.keybd_event(0x1B, 0, 2, 0); time.sleep(0.6)
img, _ = grab(hwnd)
cv2.imwrite("shots/cur.png", img)
print("saved", img.shape)

