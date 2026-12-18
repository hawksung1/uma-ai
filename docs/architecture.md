# Architecture
```
Capture.frame() -> classify_screen(frame)->Screen -> screens.dispatch(screen,state)->Click|Wait|Stop
   -> safety.Guard.check (paid-button block, click budget, stuck frames, shots/stop.txt kill file)
   -> layout.buttons[name] (normalized) * client size -> Controller.click(x,y)
```
- `capture.py`: `Capture` protocol; `WgcCapture` (Windows Graphics Capture, background), `FakeCapture` (tests).
- `controller.py`: `Controller` protocol; `BridgeController` (writes shots/cmd.txt, waits shots/done.txt; needs elevated tools/bridge.py), `FakeController` (records; used for dry-run).
- `runner.py`: `Runner.step()/run()`. `classify` defaults to `uma_ai.classify.classify_screen` (Vision team) or UNKNOWN if missing. `state_fn` supplies GameState (default empty; wire vision.read_training for TRAINING).
- `main.py`: dry-run by default; `--live` requires `layout.calibrated`. Kill switch: create shots/stop.txt.
- A new backend (ADB, VM) = implement `Capture` and `Controller`; nothing else changes.
