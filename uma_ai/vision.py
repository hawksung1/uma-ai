"""Screen-reading layer for the Korean Uma Musume client.

Input is always a BGR ndarray. WGC captures include the window frame
(~410x757); use ``client_crop`` first. All regions are (x, y, w, h) in the
canonical 408x725 client coordinate space and are scaled to the actual frame.

OCR: PP-OCRv5 Korean recognizer (models/ko_rec.onnx + ko_dict.txt) running on
rapidocr-onnxruntime (CPU). See ``models/`` (not tracked in git).
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

import cv2
import numpy as np

BASE_W, BASE_H = 408, 725
MODEL_DIR = Path(__file__).resolve().parent.parent / "models"

Region = tuple[int, int, int, int]

# ---- training-screen layout (canonical coords). UNCALIBRATED: no training
# screenshot existed when this was written; tune with tools on a real shot.
STAT_NAMES = ("speed", "stamina", "power", "guts", "wit")
LAYOUT = {
    "facility_strip": (0, 540, 408, 110),     # 5 facility buttons, bottom
    "gain_row": (0, 255, 408, 50),            # +NN per stat column
    "energy_bar": (108, 52, 150, 12),
    "mood": (300, 40, 100, 30),
    # per-facility bond gauge strips (support cards stacked beside each icon)
    "bond_row": (0, 470, 408, 70),
}


def facility_columns() -> list[tuple[int, int]]:
    w = BASE_W // 5
    return [(i * w, (i + 1) * w) for i in range(5)]


# --------------------------------------------------------------------- frame
def client_crop(frame: np.ndarray) -> np.ndarray:
    """Strip the WGC window chrome (title bar/border) -> ~408x725 client."""
    h, w = frame.shape[:2]
    if (w, h) == (410, 757):
        return frame[31:756, 1:409]
    return frame


def _scale(frame: np.ndarray, region: Region) -> tuple[int, int, int, int]:
    h, w = frame.shape[:2]
    sx, sy = w / BASE_W, h / BASE_H
    x, y, rw, rh = region
    x0, y0 = max(0, int(x * sx)), max(0, int(y * sy))
    x1, y1 = min(w, int((x + rw) * sx)), min(h, int((y + rh) * sy))
    return x0, y0, x1, y1


def crop(frame: np.ndarray, region: Region | None) -> np.ndarray:
    if region is None:
        return frame
    x0, y0, x1, y1 = _scale(frame, region)
    return frame[y0:y1, x0:x1]


# ------------------------------------------------------------------------ OCR
_engine = None


def _get_engine():
    global _engine
    if _engine is None:
        from rapidocr_onnxruntime import RapidOCR
        _engine = RapidOCR(
            rec_model_path=str(MODEL_DIR / "ko_rec.onnx"),
            rec_keys_path=str(MODEL_DIR / "ko_dict.txt"),
        )
    return _engine


@dataclass
class TextBox:
    text: str
    conf: float
    x: int  # canonical coords, center
    y: int


def read_text(frame: np.ndarray, region: Region | None = None, *,
              single_line: bool = True, min_conf: float = 0.3) -> str:
    """OCR a region. single_line=True skips detection (fast, best for labels
    and numbers); False runs detection and joins boxes top-to-bottom."""
    img = crop(frame, region)
    if img.size == 0:
        return ""
    if single_line:
        img = cv2.copyMakeBorder(img, 4, 4, 8, 8, cv2.BORDER_REPLICATE)
        if img.shape[0] < 40:
            f = 48 / img.shape[0]
            img = cv2.resize(img, None, fx=f, fy=f, interpolation=cv2.INTER_CUBIC)
        res, _ = _get_engine()(img, use_det=False, use_cls=False)
        if not res:
            return ""
        txt, conf = res[0][0], float(res[0][1])
        return txt if conf >= min_conf else ""
    return " ".join(b.text for b in read_boxes(frame, region, min_conf=min_conf))


def read_boxes(frame: np.ndarray, region: Region | None = None, *,
               min_conf: float = 0.3) -> list[TextBox]:
    """Detection+recognition; boxes sorted by (y, x) with canonical coords."""
    img = crop(frame, region)
    if img.size == 0:
        return []
    res, _ = _get_engine()(img)
    h, w = frame.shape[:2]
    ox, oy = (_scale(frame, region)[:2] if region else (0, 0))
    out = []
    for box, txt, conf in res or []:
        if float(conf) < min_conf:
            continue
        cx = (np.mean([p[0] for p in box]) + ox) * BASE_W / w
        cy = (np.mean([p[1] for p in box]) + oy) * BASE_H / h
        out.append(TextBox(txt, float(conf), int(cx), int(cy)))
    out.sort(key=lambda b: (b.y // 8, b.x))
    return out


def read_int(frame: np.ndarray, region: Region | None = None) -> int | None:
    m = re.search(r"\d[\d,]*", read_text(frame, region).replace(" ", ""))
    return int(m.group().replace(",", "")) if m else None


# ------------------------------------------------------------------ template
def find_template(frame: np.ndarray, template: np.ndarray, *, threshold: float = 0.8,
                  region: Region | None = None,
                  scales: tuple[float, ...] = (1.0,)):
    """Best match as (cx, cy, score) in canonical coords, or None."""
    img = crop(frame, region)
    ox, oy = (_scale(frame, region)[:2] if region else (0, 0))
    best = None
    for s in scales:
        t = template if s == 1.0 else cv2.resize(template, None, fx=s, fy=s)
        if t.shape[0] > img.shape[0] or t.shape[1] > img.shape[1]:
            continue
        r = cv2.matchTemplate(img, t, cv2.TM_CCOEFF_NORMED)
        _, mx, _, loc = cv2.minMaxLoc(r)
        if best is None or mx > best[0]:
            best = (mx, loc, t.shape[:2])
    if best is None or best[0] < threshold:
        return None
    mx, (lx, ly), (th, tw) = best
    h, w = frame.shape[:2]
    return (int((lx + tw / 2 + ox) * BASE_W / w), int((ly + th / 2 + oy) * BASE_H / h), float(mx))


# ------------------------------------------------------------ colour helpers
def _hue_class(bgr_px: np.ndarray) -> str:
    h, s, v = cv2.cvtColor(bgr_px.reshape(1, 1, 3).astype(np.uint8), cv2.COLOR_BGR2HSV)[0, 0]
    if s < 60 or v < 80:
        return "empty"
    if h < 8 or h > 165:
        return "red"
    if h < 20:
        return "orange"
    if h < 35:
        return "yellow"
    if h < 90:
        return "green"
    if h < 135:
        return "blue"
    return "purple"


def bar_fill(frame: np.ndarray, region: Region) -> tuple[float, str]:
    """Fraction of a horizontal bar that is coloured and the colour of its
    right-most filled pixel. Uses the centre row band, ignores gray track."""
    img = crop(frame, region)
    if img.size == 0:
        return 0.0, "empty"
    band = img[img.shape[0] // 3: max(img.shape[0] * 2 // 3, img.shape[0] // 3 + 1)]
    hsv = cv2.cvtColor(band, cv2.COLOR_BGR2HSV)
    colored = (hsv[..., 1] > 60) & (hsv[..., 2] > 80)
    cols = colored.mean(axis=0) > 0.5
    idx = np.flatnonzero(cols)
    if idx.size == 0:
        return 0.0, "empty"
    last = idx[-1]
    return (last + 1) / img.shape[1], _hue_class(np.median(band[:, max(0, last - 3):last + 1].reshape(-1, 3), axis=0))


def bond_gauge_color(gauge_bgr: np.ndarray) -> str:
    """Dominant gauge colour: blue (<60), green (<80), orange (>=80, rainbow
    capable), or empty. ``gauge_bgr`` is a crop of one bond bar."""
    hsv = cv2.cvtColor(gauge_bgr, cv2.COLOR_BGR2HSV)
    sat = (hsv[..., 1] > 90) & (hsv[..., 2] > 120)
    if sat.sum() < 4:
        return "empty"
    hue = hsv[..., 0][sat]
    n = {"orange": ((hue >= 8) & (hue < 22)).sum(),
         "green": ((hue >= 35) & (hue < 90)).sum(),
         "blue": ((hue >= 90) & (hue < 135)).sum()}
    return max(n, key=n.get)


# ----------------------------------------------------------- training screen
MOOD_WORDS = {"절호조": 2, "호조": 1, "보통": 0, "저조": -1, "절저조": -2}


@dataclass
class TrainingState:
    fail_rate: dict[int, int] = field(default_factory=dict)   # column idx -> %
    gains: dict[str, int] = field(default_factory=dict)       # stat -> +N
    energy: float | None = None                               # 0..1
    mood: int | None = None                                   # -2..2
    bond_orange: list[bool] = field(default_factory=list)     # per-column rainbow


def _column(x: int) -> int:
    return min(4, max(0, x * 5 // BASE_W))


def read_fail_rates(frame: np.ndarray) -> dict[int, int]:
    out = {}
    for b in read_boxes(frame, LAYOUT["facility_strip"]):
        m = re.fullmatch(r"(\d{1,3})\s*%", b.text.replace(" ", ""))
        if m:
            out[_column(b.x)] = int(m.group(1))
    return out


def read_stat_gains(frame: np.ndarray) -> dict[str, int]:
    out = {}
    for b in read_boxes(frame, LAYOUT["gain_row"]):
        m = re.search(r"\+\s*(\d{1,3})", b.text)
        if m:
            out[STAT_NAMES[_column(b.x)]] = int(m.group(1))
    return out


def read_energy(frame: np.ndarray) -> float:
    return bar_fill(frame, LAYOUT["energy_bar"])[0]


def read_mood(frame: np.ndarray) -> int | None:
    t = read_text(frame, LAYOUT["mood"]).replace(" ", "")
    for word in sorted(MOOD_WORDS, key=len, reverse=True):
        if word in t:
            return MOOD_WORDS[word]
    return None


def read_bond_colors(frame: np.ndarray) -> list[str]:
    """Colour of the bond gauge strip under each of the 5 facility columns."""
    strip = crop(frame, LAYOUT["bond_row"])
    w = strip.shape[1] // 5
    return [bond_gauge_color(strip[:, i * w:(i + 1) * w]) for i in range(5)]


def read_training(frame: np.ndarray) -> TrainingState:
    colors = read_bond_colors(frame)
    return TrainingState(read_fail_rates(frame), read_stat_gains(frame), read_energy(frame),
                         read_mood(frame), [c == "orange" for c in colors])

