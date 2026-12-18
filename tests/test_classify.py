from pathlib import Path

import cv2
import numpy as np
import pytest

from uma_ai.classify import classify_screen, classify_texts
from uma_ai.screens import Screen
from uma_ai import vision as V

SHOTS = Path(__file__).resolve().parent.parent / "shots"
needs_models = pytest.mark.skipif(not (V.MODEL_DIR / "ko_rec.onnx").exists(), reason="no ocr model")


@pytest.mark.parametrize("texts,expected", [
    (["TEAM-RANK", "52", "강화편성", "스토리", "홈", "레이스", "뽑기"], Screen.HOME),
    (["문 라이트상 VERY HARD", "작전 변경", "결과를 본다", "레이스로"], Screen.RACE_ENTRY),
    (["데이터 다운로드 중", "14.24%"], Screen.LOADING),
    (["미션", "일괄 수령"], Screen.MISSION),
    (["선물함", "모두 받기"], Screen.GIFT),
    (["스피드", "스태미나", "파워", "근성", "지능", "휴식", "외출", "진찰"], Screen.TRAINING),
    (["스피드", "스태미나", "파워", "근성", "지능", "기초 능력"], Screen.UNKNOWN),
    (["hello"], Screen.UNKNOWN),
])
def test_classify_texts(texts, expected):
    assert classify_texts(texts) == expected


def test_black_is_loading():
    assert classify_screen(np.zeros((725, 408, 3), np.uint8)) == Screen.LOADING


@needs_models
@pytest.mark.parametrize("name,expected", [
    ("shot_00.png", Screen.HOME), ("live1.png", Screen.RACE_ENTRY),
    ("shot_screen.png", Screen.LOADING), ("check.png", Screen.LOADING),
])
def test_real_shots(name, expected):
    im = cv2.imread(str(SHOTS / name))
    if im is None:
        pytest.skip(f"missing {name}")
    assert classify_screen(im) == expected
