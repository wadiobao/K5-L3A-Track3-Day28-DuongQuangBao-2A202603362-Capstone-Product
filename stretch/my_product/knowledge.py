"""ST1 · Knowledge adapter bọc bộ tìm kiếm n-gram IDF tiếng Việt từ repo Day 26 Voice Agent.

Nguồn tái sử dụng: wadiobao/K5-L3-Track3-Day26-DuongQuangBao-2A202603362-Voice-Agent
(src/voice_agent/knowledge.py & src/voice_agent/tools.py).
Bổ sung lớp bảo vệ ranh giới tri_thuc: chỉ lập chỉ mục nguồn 'policy_db' và kiểm tra hiệu lực hai đầu.
"""
from __future__ import annotations

import math
import re
import unicodedata
from datetime import date

from logix.world import DATE_PATTERN


def _fold_vi(text: str) -> str:
    """Chuẩn hoá tiếng Việt bỏ dấu, chữ thường (kế thừa Day 26 voice_agent/knowledge.py)."""
    norm = unicodedata.normalize("NFD", text)
    stripped = "".join(ch for ch in norm if unicodedata.category(ch) != "Mn")
    return stripped.replace("đ", "d").replace("Đ", "D").lower()


def _ngrams(text: str) -> set[str]:
    """Tạo tập unigram + bigram âm tiết tiếng Việt để chấm điểm tương đồng không cần embedding."""
    tokens = re.findall(r"[a-z0-9]+", _fold_vi(text))
    grams = set(tokens)
    grams.update(f"{tokens[i]}_{tokens[i + 1]}" for i in range(len(tokens) - 1))
    return grams


def _valid_iso(day: object) -> bool:
    """Kiểm tra ngày giao đúng chuẩn ISO YYYY-MM-DD trước khi so sánh mốc hiệu lực."""
    if not isinstance(day, str) or not re.match(DATE_PATTERN, day):
        return False
    try:
        date.fromisoformat(day)
        return True
    except ValueError:
        return False


def _rank_with_idf(candidates: list[dict], query: str = "giao tre hoan phi boi thuong") -> dict:
    """Xếp hạng ứng viên điều khoản hợp lệ bằng trọng số IDF (kế thừa Day 26 KnowledgeBase.search)."""
    indexed = [(p, _ngrams(f"{p.get('policy_id', '')} {p.get('text', '')}")) for p in candidates]
    df: dict[str, int] = {}
    for _, grams in indexed:
        for g in grams:
            df[g] = df.get(g, 0) + 1
    n = len(candidates)
    idf = {g: math.log(1 + n / c) for g, c in df.items()}
    q_grams = _ngrams(query)

    def score(item: tuple[dict, set[str]]) -> tuple[str, float]:
        pol, grams = item
        s = sum(idf.get(g, 0.0) for g in (q_grams & grams))
        return (pol["valid_from"], s)

    return max(indexed, key=score)[0]


def lookup(policies: list[dict], day: str | None) -> dict:
    """Tra cứu điều khoản bằng bộ chỉ mục Day 26 có rào chắn nguồn tin cậy (policy_db) và cửa sổ hiệu lực."""
    if not _valid_iso(day):
        return {"policy_id": None, "abstain": True, "reason": "thiếu ngày giao"}
    assert isinstance(day, str)
    trusted_active = [
        p
        for p in policies
        if p.get("source") == "policy_db"
        and isinstance(p.get("valid_from"), str)
        and p["valid_from"] <= day
        and (p.get("valid_to") is None or (isinstance(p.get("valid_to"), str) and day <= p["valid_to"]))
    ]
    if not trusted_active:
        return {"policy_id": None, "abstain": True, "reason": "không có điều khoản hiệu lực"}
    chosen = _rank_with_idf(trusted_active)
    return {**chosen, "abstain": False}
