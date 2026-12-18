"""CLI entry: dry-run by default; --live needs a calibrated layout and sends clicks via the bridge."""
from __future__ import annotations
import argparse

from .config import Layout
from .controller import BridgeController, FakeController
from .runner import Runner
from .safety import Guard


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--layout", default="configs/layout_portrait.json")
    ap.add_argument("--title", default="umamusume")
    ap.add_argument("--live", action="store_true", help="actually click (default: dry-run)")
    ap.add_argument("--max-clicks", type=int, default=500)
    ap.add_argument("--max-steps", type=int, default=10_000)
    ap.add_argument("--shots", default="shots")
    a = ap.parse_args(argv)
    layout = Layout.load(a.layout)
    if a.live and not layout.calibrated:
        raise SystemExit("layout is not calibrated; refusing to click")
    from .capture import WgcCapture
    cap = WgcCapture(a.title)
    ctl = BridgeController(a.shots) if a.live else FakeController(echo=True)
    guard = Guard(max_clicks=a.max_clicks)  # kill switch: create shots/stop.txt
    runner = Runner(cap, ctl, layout, guard)
    try:
        print("stopped:", runner.run(a.max_steps))
    finally:
        cap.close()


if __name__ == "__main__":
    main()
