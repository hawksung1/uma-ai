"""Screen classifier: BGR frame -> uma_ai.screens.Screen.

Strategy: one full-frame OCR pass (vision.read_boxes), then weighted keyword
scoring per screen on the normalised text, plus a cheap darkness check for
LOADING. ``classify_texts`` is pure (no OCR) so keyword logic is unit-testable.

Keywords for screens with no screenshot yet (MISSION, GIFT, DAILY_RACE_LIST,
RACE_RESULT, EVENT_CHOICE, DIALOG, TRAINING) come from game knowledge of the
Korean client and are UNVERIFIED against real captures.
"""
from __future__ import annotations

import re

import numpy as np

from . import vision as V
from .screens import Screen

# screen -> {keyword: weight}. A screen needs >= MIN_SCORE to win.
KEYWORDS: dict[Screen, dict[str, int]] = {
    Screen.LOADING: {"다운로드": 3, "로딩": 3, "NOWLOADING": 3, "데이터": 1, "네트워크": 3, "경우가": 1},
    Screen.RACE_ENTRY: {"레이스로": 3, "결과를본다": 3, "작전변경": 2, "출전우마무스메": 2,
                        "돌아간다": 1, "작전": 1, "기초능력": 1, "컨디션": 1, "해설": 1},
    Screen.HOME: {"TEAM-RANK": 3, "TEAMRANK": 3, "강화편성": 2, "스토리": 1, "뽑기": 1,
                  "육성": 1, "레이스": 1, "TP": 1, "RP": 1, "서클": 1, "라이브": 1},
    Screen.MISSION: {"미션": 3, "일괄수령": 2, "일괄받기": 2, "모두받기": 2, "데일리미션": 3,
                     "이벤트미션": 2, "달성": 1},
    Screen.GIFT: {"선물함": 3, "선물": 1, "일괄수령": 2, "모두받기": 2, "일괄받기": 2,
                  "수령기한": 2, "기한": 1},
    Screen.DAILY_RACE_LIST: {"데일리레이스": 3, "머니레이스": 3, "레전드레이스": 3,
                             "일일레이스": 3, "남은횟수": 1, "도전": 1, "코스": 1},
    Screen.RACE_RESULT: {"착": 2, "순위": 2, "레이스결과": 3, "결과발표": 3, "획득": 1,
                         "다음": 1, "WIN": 1, "승리": 1},
    Screen.TRAINING: {"스피드": 1, "스태미나": 1, "파워": 1, "근성": 1, "지능": 1,
                      "휴식": 2, "외출": 2, "진찰": 2, "트레이닝": 3, "훈련": 2,
                      "서포트카드": 1, "스킬포인트": 1, "체력": 1, "의욕": 1},
    Screen.EVENT_CHOICE: {"이벤트": 2, "선택지": 3, "선택해": 2, "선택": 1},
    Screen.DIALOG: {"확인": 1, "취소": 1, "닫기": 1, "알림": 2, "안내": 1, "예": 0,
                    "아니오": 1, "다음": 1, "확인하시겠": 1, "하시겠습니까": 2},
}
MIN_SCORE = 3
# Higher = wins ties (specific screens before generic ones).
PRIORITY = [Screen.LOADING, Screen.RACE_ENTRY, Screen.RACE_RESULT, Screen.EVENT_CHOICE,
            Screen.MISSION, Screen.GIFT, Screen.DAILY_RACE_LIST, Screen.TRAINING,
            Screen.HOME, Screen.DIALOG]
# A training screen shows all 5 stat names; require 4+ of them to win over HOME.
STAT_WORDS = ("스피드", "스태미나", "파워", "근성", "지능")


def _norm(s: str) -> str:
    return re.sub(r"[\s\.\,\:·!?]", "", s).upper()


def score_screens(texts: list[str]) -> dict[Screen, int]:
    joined = _norm(" ".join(texts))
    scores = {}
    for scr, kws in KEYWORDS.items():
        scores[scr] = sum(w for k, w in kws.items() if w and _norm(k) in joined)
    return scores


def classify_texts(texts: list[str]) -> Screen:
    scores = score_screens(texts)
    joined = _norm(" ".join(texts))
    # Status/preview panels list stat names too; a real training screen also
    # has the rest/outing buttons.
    if sum(_norm(s) in joined for s in STAT_WORDS) < 4 or "휴식" not in joined:
        scores[Screen.TRAINING] = min(scores[Screen.TRAINING], MIN_SCORE - 1)
    best, best_s = Screen.UNKNOWN, MIN_SCORE - 1
    for scr in PRIORITY:
        if scores[scr] > best_s:
            best, best_s = scr, scores[scr]
    return best


def is_dark(frame: np.ndarray, thresh: float = 12.0) -> bool:
    return float(frame.mean()) < thresh


def classify_screen(frame: np.ndarray) -> Screen:
    frame = V.client_crop(frame)
    if is_dark(frame):
        return Screen.LOADING
    boxes = V.read_boxes(frame, None, min_conf=0.5)
    return classify_texts([b.text for b in boxes])
