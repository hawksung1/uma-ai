"""Main loop: capture -> classify -> dispatch -> Guard -> controller."""
from __future__ import annotations
import hashlib
import time
from dataclasses import dataclass, field
from typing import Callable

import numpy as np

from .capture import Capture
from .config import Layout
from .controller import Controller
from .policy import PolicyConfig
from .safety import Guard
from .screens import Click, Screen, Stop, Wait, dispatch
from .state import GameState

CLIENT_W, CLIENT_H = 408, 725


def default_classify(frame) -> Screen:
    """Use the Vision team's uma_ai.classify.classify_screen when present, else UNKNOWN."""
    try:
        from .classify import classify_screen
    except ImportError:
        return Screen.UNKNOWN
    return classify_screen(frame)


def frame_hash(frame: np.ndarray):
    small = frame[::8, ::8]
    return hashlib.md5(np.ascontiguousarray(small).tobytes()).hexdigest()


@dataclass
class Runner:
    capture: Capture
    controller: Controller
    layout: Layout
    guard: Guard = field(default_factory=Guard)
    classify: Callable = default_classify
    state_fn: Callable[[np.ndarray, Screen], GameState] = lambda f, s: GameState()
    cfg: PolicyConfig | None = None
    sleep: Callable[[float], None] = time.sleep
    client_size: tuple[int, int] = (CLIENT_W, CLIENT_H)
    stop_reason: str | None = None

    def step(self) -> bool:
        """One iteration. Returns False when the loop should end."""
        frame = self.capture.frame()
        if frame is None:
            self.sleep(0.2)
            return True
        screen = self.classify(frame)
        action = dispatch(screen, self.state_fn(frame, screen), self.cfg)
        action = self.guard.check(action, frame_hash(frame))
        if isinstance(action, Stop):
            self.stop_reason = action.reason
            return False
        if isinstance(action, Wait):
            self.controller.wait(action.seconds)
        elif isinstance(action, Click):
            pt = self.layout.buttons.get(action.button)
            if pt is None:
                self.stop_reason = f"button not in layout: {action.button}"
                return False
            self.controller.click(pt[0] * self.client_size[0], pt[1] * self.client_size[1])
        return True

    def run(self, max_steps: int = 10_000) -> str:
        for _ in range(max_steps):
            if not self.step():
                break
        else:
            self.stop_reason = "max steps"
        return self.stop_reason or ""
