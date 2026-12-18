"""Mouse input backends. Coordinates are client-area pixels (~408x725).

Real controller posts commands through the elevated bridge (tools/bridge.py) using the
file protocol: write shots/cmd.txt (one tools/step.py action per line), bridge runs them
and writes shots/done.txt. Direct SetCursorPos clicking (click_norm) is kept for
non-elevated games / local tests."""
from __future__ import annotations
import random
import time
from pathlib import Path
from typing import Protocol


class Controller(Protocol):
    def click(self, x: float, y: float) -> None: ...
    def wait(self, seconds: float) -> None: ...


class FakeController:
    """Records actions instead of sending input. Used for tests and dry-run."""
    def __init__(self, echo: bool = False):
        self.log: list[tuple] = []
        self.echo = echo

    def click(self, x, y):
        self.log.append(("click", round(x), round(y)))
        if self.echo:
            print(f"[dry-run] click ({round(x)},{round(y)})")

    def wait(self, seconds):
        self.log.append(("wait", seconds))


class BridgeController:
    """Posts clicks via shots/cmd.txt and waits for shots/done.txt."""
    def __init__(self, shots_dir: str | Path = "shots", timeout: float = 20.0, poll: float = 0.1,
                 sleep=time.sleep):
        self.dir = Path(shots_dir)
        self.timeout, self.poll, self._sleep = timeout, poll, sleep

    def send(self, *lines: str) -> str:
        cmd, done = self.dir / "cmd.txt", self.dir / "done.txt"
        done.unlink(missing_ok=True)
        tmp = self.dir / "cmd.tmp"
        tmp.write_text("\n".join(lines) + "\n", encoding="utf-8")
        tmp.replace(cmd)                        # atomic: bridge never sees a half-written file
        waited = 0.0
        while not done.exists():
            if waited >= self.timeout:
                raise TimeoutError("bridge did not answer (is tools/bridge.py running elevated?)")
            self._sleep(self.poll)
            waited += self.poll
        return done.read_text(encoding="utf-8")

    def click(self, x, y):
        out = self.send(f"click {x:.0f} {y:.0f}")
        if not out.startswith("rc=0"):
            raise RuntimeError(f"bridge error: {out}")

    def wait(self, seconds):
        self._sleep(seconds)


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
