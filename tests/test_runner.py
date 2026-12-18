import numpy as np
from uma_ai.capture import FakeCapture
from uma_ai.config import Layout
from uma_ai.controller import FakeController, BridgeController
from uma_ai.runner import Runner
from uma_ai.safety import Guard
from uma_ai.screens import Screen

LAYOUT = Layout({}, {"mission_claim_all": [0.5, 0.8], "buy_x": [0.1, 0.1], "dialog_ok": [0.5, 0.5]}, True)


def frames(n):
    return [np.full((64, 64, 3), i, np.uint8) for i in range(n)]


def mk(screens, guard=None, layout=LAYOUT, n=20):
    it = iter(screens)
    last = screens[-1]
    return Runner(FakeCapture(frames(n)), FakeController(), layout, guard or Guard(kill_file="/nonexistent/x"),
                  classify=lambda f: next(it, last), sleep=lambda s: None)


def test_click_scaled_to_client():
    r = mk([Screen.MISSION, Screen.UNKNOWN])
    r.step()
    assert r.controller.log == [("click", 204, 580)]


def test_unknown_waits_not_clicks():
    r = mk([Screen.UNKNOWN])
    r.step()
    assert r.controller.log == [("wait", 1.0)]


def test_missing_button_stops():
    r = mk([Screen.GIFT])
    assert r.run(5).startswith("button not in layout")


def test_click_budget():
    r = mk([Screen.MISSION], Guard(max_clicks=3, kill_file="/nonexistent/x"))
    assert r.run(50) == "click budget exhausted"
    assert len(r.controller.log) == 3


def test_stuck_frames_stop():
    same = FakeCapture([np.zeros((64, 64, 3), np.uint8)])
    r = Runner(same, FakeController(), LAYOUT, Guard(stuck_limit=3, kill_file="/nonexistent/x"),
               classify=lambda f: Screen.MISSION, sleep=lambda s: None)
    assert r.run(50).startswith("stuck")


def test_kill_file(tmp_path):
    k = tmp_path / "stop.txt"; k.write_text("x")
    r = mk([Screen.MISSION], Guard(kill_file=k))
    assert r.run(5) == "kill file present"
    assert r.controller.log == []


def test_no_frame_keeps_going():
    r = Runner(FakeCapture([]), FakeController(), LAYOUT, classify=lambda f: Screen.MISSION, sleep=lambda s: None)
    assert r.step() and r.run(3) == "max steps"


def test_bridge_protocol(tmp_path):
    ctl = BridgeController(tmp_path, timeout=1, sleep=lambda s: (tmp_path / "done.txt").write_text("rc=0\n"))
    ctl.click(10.2, 20.7)
    # cmd.txt left for the bridge to consume
    assert (tmp_path / "cmd.txt").read_text().strip() == "click 10 21"
