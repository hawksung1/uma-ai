"""Run this ONCE from an *elevated* (administrator) PowerShell. The game client is launched
elevated by the Kakao launcher (UMMS_Launcher.exe requires admin), and Windows (UIPI) drops input
from non-elevated processes. This bridge just matches the game's privilege level.

It polls shots/cmd.txt; each line is one action for tools/step.py (click/drag/wait/key).
After running them it writes shots/cur.png (screenshot) and shots/done.txt.
Stop with Ctrl+C or by creating shots/stop.txt.
"""
import os, subprocess, sys, time
from pathlib import Path

root = Path(__file__).resolve().parent.parent
shots = root / "shots"; shots.mkdir(exist_ok=True)
cmd, done, stop = shots / "cmd.txt", shots / "done.txt", shots / "stop.txt"
env = dict(os.environ, PYTHONPATH=str(root), PYTHONIOENCODING="utf-8")
print("bridge running (admin). Ctrl+C to stop.")
while not stop.exists():
    if cmd.exists():
        lines = [l.strip() for l in cmd.read_text(encoding="utf-8").splitlines() if l.strip()]
        cmd.unlink()
        done.unlink(missing_ok=True)
        bg = lines and lines[0] == "bg"; lines = lines[1:] if bg else lines; r = subprocess.run([sys.executable, str(root / "tools" / ("bgstep.py" if bg else "step.py")), *lines],
                           cwd=root, env=env, capture_output=True, text=True)
        done.write_text(f"rc={r.returncode}\n{r.stdout}{r.stderr}", encoding="utf-8")
    time.sleep(0.2)
stop.unlink(missing_ok=True)
print("bridge stopped.")

