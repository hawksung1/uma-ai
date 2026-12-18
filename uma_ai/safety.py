"""Hard guards. Anything here overrides policy/dispatcher output."""
from __future__ import annotations
from dataclasses import dataclass, field
from pathlib import Path

from .screens import AbstractAction, Click, Stop

# Substring blocklist (lowercase). Any button name containing one is refused.
PAID_BLOCKLIST = (
    "buy", "purchase", "shop_pay", "cash", "carrot_buy", "rainbow_carrot",
    "jewel", "쥬얼", "무지개", "구매", "결제", "gacha_pull", "gacha_paid",
    "pull_paid", "pull_10", "pull_1", "recharge", "charge", "refill_paid",
    "continue_paid", "revive",
)
DEFAULT_KILL_FILE = Path("shots/stop.txt")


def is_paid_button(name: str) -> bool:
    n = name.lower()
    return any(k in n for k in PAID_BLOCKLIST)


@dataclass
class Guard:
    max_clicks: int = 500
    stuck_limit: int = 8
    kill_file: Path = DEFAULT_KILL_FILE
    clicks: int = 0
    _last_hash: object = None
    _same: int = 0
    _stopped: str | None = field(default=None)

    def observe(self, frame_hash) -> bool:
        """Feed each frame hash; returns True when stuck (same hash stuck_limit times)."""
        if frame_hash == self._last_hash:
            self._same += 1
        else:
            self._last_hash, self._same = frame_hash, 1
        return self._same >= self.stuck_limit

    def killed(self) -> bool:
        return Path(self.kill_file).exists()

    def check(self, action: AbstractAction, frame_hash=None) -> AbstractAction:
        """Return action unchanged if safe, else a Stop. Counts clicks."""
        if self._stopped:
            return Stop(self._stopped)
        if self.killed():
            return self._stop("kill file present")
        if frame_hash is not None and self.observe(frame_hash):
            return self._stop(f"stuck: same frame {self._same}x")
        if isinstance(action, Click):
            if is_paid_button(action.button):
                return self._stop(f"blocked paid button: {action.button}")
            if self.clicks >= self.max_clicks:
                return self._stop("click budget exhausted")
            self.clicks += 1
        return action

    def _stop(self, reason: str) -> Stop:
        self._stopped = reason
        return Stop(reason)
