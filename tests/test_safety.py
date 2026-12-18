from uma_ai.safety import Guard, is_paid_button
from uma_ai.screens import Click, Stop, Wait


def g(tmp_path, **kw):
    return Guard(kill_file=tmp_path / "stop.txt", **kw)


def test_paid_buttons_blocked(tmp_path):
    for name in ("buy_rainbow_carrot", "cash_shop_buy", "gacha_pull_10", "쥬얼_구매", "purchase_ok"):
        assert is_paid_button(name)
        assert isinstance(g(tmp_path).check(Click(name)), Stop)
    assert not is_paid_button("train_speed")


def test_safe_click_passes_and_counts(tmp_path):
    guard = g(tmp_path)
    assert guard.check(Click("rest")) == Click("rest")
    assert guard.clicks == 1


def test_budget(tmp_path):
    guard = g(tmp_path, max_clicks=2)
    guard.check(Click("a")); guard.check(Click("b"))
    assert isinstance(guard.check(Click("c")), Stop)


def test_wait_not_counted(tmp_path):
    guard = g(tmp_path, max_clicks=1)
    guard.check(Wait()); guard.check(Wait())
    assert guard.clicks == 0


def test_stuck_detector(tmp_path):
    guard = g(tmp_path, stuck_limit=3)
    assert isinstance(guard.check(Click("a"), "h"), Click)
    assert isinstance(guard.check(Click("a"), "h"), Click)
    assert isinstance(guard.check(Click("a"), "h"), Stop)


def test_changing_frames_not_stuck(tmp_path):
    guard = g(tmp_path, stuck_limit=2)
    for h in "abcd":
        assert isinstance(guard.check(Click("a"), h), Click)


def test_kill_file_and_latch(tmp_path):
    guard = g(tmp_path)
    (tmp_path / "stop.txt").write_text("x")
    assert isinstance(guard.check(Click("a")), Stop)
    (tmp_path / "stop.txt").unlink()
    assert isinstance(guard.check(Click("a")), Stop)   # stays stopped
