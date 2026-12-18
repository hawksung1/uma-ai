# uma-ai

Lightweight screen-based auto trainer for Umamusume: Pretty Derby (PC).

- Reads the game only through screenshots (no memory access, no client modification).
- Rule-based policy (`uma_ai/policy.py`), CPU only, tiny dependencies.
- **Status: scaffold.** Policy is tested; screen layout is NOT calibrated yet, so `--live` refuses to click.
- Warning: automation may violate the game's terms of service and can get an account suspended. Use at your own risk.

Target client: Korean service (Kakao Games) PC client. UI text is Korean, so OCR needs a Korean-capable model.

## Quick start (Windows)
First find the window title:  `python tools/grab.py --list`
```
pip install -r requirements.txt
python tools/grab.py --title "Umamusume" --out shots --count 10 --interval 3   # save calibration screenshots
python -m pytest -q
python -m uma_ai.main            # dry-run (capture + classify + dispatch, prints clicks)
python -m uma_ai.main --live     # needs calibrated layout + elevated tools/bridge.py running
```

## Layout
- `uma_ai/policy.py` – training/rest/outing/race decision (pure, unit-tested)
- `uma_ai/state.py` – game state dataclasses
- `uma_ai/capture.py`, `controller.py` – window capture and mouse input (Windows)
- `configs/layout_portrait.json` – normalized screen regions/buttons (placeholders)
- `tools/grab.py` – screenshot saver for calibration

## Next
1. Calibrate regions from real screenshots. 2. Add `vision.py` (OCR + template matching). 3. Wire the loop with safety stops.

See docs/architecture.md (loop design) and docs/background-options.md (running without taking over your PC).
