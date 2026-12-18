"""Main loop skeleton. Perception (vision.py) is added after layout calibration."""
from __future__ import annotations
import argparse
from .config import Layout
from .policy import decide
from .state import GameState


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--layout", default="configs/layout_portrait.json")
    ap.add_argument("--title", default="Umamusume")
    ap.add_argument("--live", action="store_true", help="actually click (default: dry-run)")
    a = ap.parse_args()
    layout = Layout.load(a.layout)
    if a.live and not layout.calibrated:
        raise SystemExit("layout is not calibrated; refusing to click")
    print("loaded layout; calibrated =", layout.calibrated)
    print("example decision:", decide(GameState(energy=20)))


if __name__ == "__main__":
    main()
