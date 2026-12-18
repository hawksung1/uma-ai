"""Background capture: Windows Graphics Capture of the game window (works while occluded,
no focus needed). Usage: python tools/wgc_test.py shots/wgc.png   (needs `pip install windows-capture`)"""
import sys, time
import cv2
import numpy as np
from windows_capture import WindowsCapture, Frame, InternalCaptureControl

out = sys.argv[1] if len(sys.argv) > 1 else "shots/wgc.png"
cap = WindowsCapture(cursor_capture=False, draw_border=False, window_name="umamusume")
done = {"ok": False}


@cap.event
def on_frame_arrived(frame: Frame, ctl: InternalCaptureControl):
    img = frame.convert_to_bgr().frame_buffer
    cv2.imwrite(out, np.ascontiguousarray(img))
    print("saved", img.shape, "mean", float(img.mean()))
    done["ok"] = True
    ctl.stop()


@cap.event
def on_closed():
    print("closed")


ctl = cap.start_free_threaded()
t = time.time()
while not done["ok"] and time.time() - t < 10:
    time.sleep(0.1)
if not done["ok"]:
    print("no frame")
    ctl.stop()
