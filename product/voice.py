"""Giọng nói → lõi: chuẩn hoá mã đơn từ transcript (Ngày 26)."""
from __future__ import annotations

import re

WORD2DIGIT = {
    "không": "0",
    "linh": "0",
    "lẻ": "0",
    "một": "1",
    "mốt": "1",
    "hai": "2",
    "ba": "3",
    "bốn": "4",
    "tư": "4",
    "năm": "5",
    "lăm": "5",
    "sáu": "6",
    "bảy": "7",
    "bẩy": "7",
    "tám": "8",
    "chín": "9",
}
# Loại bỏ "không" khỏi FILLERS vì trong chuỗi đọc mã đơn, "không" biểu diễn chữ số 0.
FILLERS = {"à", "ừ", "ờ", "thì", "là", "số"}
_WRITTEN = re.compile(r"\b(dh)[\s\-]?(\d{3})\b", re.I)
_SPOKEN_PREFIX = re.compile(r"\bđê\s+hát\b", re.I)
_TOKEN = re.compile(r"[^\s,.;:!?…]+")


def parse(transcript: str) -> dict:
    """Trích xuất mã đơn hợp lệ cuối cùng khách nói (hỗ trợ cả chữ số 'không' và khách tự sửa mã trong câu)."""
    candidates: list[tuple[int, str, float, str]] = []

    for m in _WRITTEN.finditer(transcript):
        candidates.append((m.start(), f"DH-{m.group(2)}", 0.95, m.group(0)))

    for mh in _SPOKEN_PREFIX.finditer(transcript):
        tail = transcript[mh.end():]
        digits: list[str] = []
        last_end = mh.end()
        for mt in _TOKEN.finditer(tail):
            tok = mt.group(0).lower()
            if tok in WORD2DIGIT:
                digits.append(WORD2DIGIT[tok])
                last_end = mh.end() + mt.end()
                if len(digits) == 3:
                    break
            elif tok in FILLERS:
                continue
            else:
                break
        if len(digits) == 3:
            span = transcript[mh.start():last_end]
            candidates.append((mh.start(), "DH-" + "".join(digits), 0.8, span))

    if not candidates:
        return {"order_id": None, "confidence": 0.0, "evidence": "", "ask_back": True}

    candidates.sort(key=lambda item: item[0])
    _, order_id, confidence, evidence = candidates[-1]
    return {
        "order_id": order_id,
        "confidence": confidence,
        "evidence": evidence,
        "ask_back": False,
    }
