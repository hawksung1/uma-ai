from pathlib import Path

import cv2
import numpy as np
import pytest

from uma_ai import vision as V

SHOTS = Path(__file__).resolve().parent.parent / "shots"
needs_models = pytest.mark.skipif(not (V.MODEL_DIR / "ko_rec.onnx").exists(), reason="no ocr model")


def load(name):
    im = cv2.imread(str(SHOTS / name))
    if im is None:
        pytest.skip(f"missing {name}")
    return im


def test_client_crop():
    assert V.client_crop(np.zeros((757, 410, 3), np.uint8)).shape == (725, 408, 3)
    assert V.client_crop(np.zeros((725, 408, 3), np.uint8)).shape == (725, 408, 3)


def test_bond_colors_synthetic():
    def px(h):
        a = np.full((6, 30, 3), (h, 220, 230), np.uint8)
        return cv2.cvtColor(a, cv2.COLOR_HSV2BGR)
    assert V.bond_gauge_color(px(15)) == "orange"
    assert V.bond_gauge_color(px(60)) == "green"
    assert V.bond_gauge_color(px(105)) == "blue"
    assert V.bond_gauge_color(np.full((6, 30, 3), 128, np.uint8)) == "empty"


def test_bar_fill_synthetic():
    img = np.full((725, 408, 3), 128, np.uint8)
    x, y, w, h = V.LAYOUT["energy_bar"]
    fill = cv2.cvtColor(np.full((h, int(w * 0.6), 3), (60, 220, 230), np.uint8), cv2.COLOR_HSV2BGR)
    img[y:y + h, x:x + fill.shape[1]] = fill
    frac, col = V.bar_fill(img, V.LAYOUT["energy_bar"])
    assert abs(frac - 0.6) < 0.05 and col == "green"


def test_template_roundtrip():
    im = V.client_crop(load("live1.png"))
    t = im[125:155, 280:380].copy()
    hit = V.find_template(im, t)
    assert hit and hit[2] > 0.99 and abs(hit[0] - 330) < 6


@needs_models
def test_ocr_numbers_and_korean():
    im = V.client_crop(load("live1.png"))
    assert V.read_int(im, (316, 122, 68, 26)) == 1122
    boxes = " ".join(b.text for b in V.read_boxes(im))
    assert "근성" in boxes and "스킬" in boxes and "최상" in boxes
    assert "레이스로" in V.read_text(im, (211, 645, 105, 32))


@needs_models
def test_home_screen_korean():
    im = load("shot_00.png")
    txt = " ".join(b.text for b in V.read_boxes(im))
    assert "5,169,675" in txt and "강화" in txt

