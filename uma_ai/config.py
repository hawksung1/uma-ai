"""Screen layout config. All regions are normalized (0-1) rects: [x, y, w, h]
relative to the game window's client area, so they survive resizing as long as
the aspect ratio is the same. Values in configs/*.json are placeholders until
calibrated against real screenshots (see tools/grab.py)."""
from __future__ import annotations
import json
from dataclasses import dataclass
from pathlib import Path


@dataclass
class Layout:
    regions: dict[str, list[float]]   # name -> [x, y, w, h]
    buttons: dict[str, list[float]]   # name -> [x, y] click point
    calibrated: bool = False

    @classmethod
    def load(cls, path: str | Path) -> "Layout":
        d = json.loads(Path(path).read_text(encoding="utf-8"))
        return cls(d.get("regions", {}), d.get("buttons", {}), d.get("calibrated", False))
