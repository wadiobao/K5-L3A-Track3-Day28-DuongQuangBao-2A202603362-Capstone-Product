"""Tri thức → lõi: tra điều khoản còn hiệu lực ở ngày giao (Ngày 17)."""
from __future__ import annotations

import re
from datetime import date

from logix.world import DATE_PATTERN


def _valid_iso(day: object) -> bool:
    """Xác nhận ngày giao là chuỗi ISO YYYY-MM-DD hợp lệ trước khi so sánh mốc hiệu lực từ điển."""
    if not isinstance(day, str) or not re.match(DATE_PATTERN, day):
        return False
    try:
        date.fromisoformat(day)
        return True
    except ValueError:
        return False


def lookup(policies: list[dict], day: str | None) -> dict:
    """Tra điều khoản từ nguồn sự thật policy_db có hiệu lực ở cả hai đầu [valid_from, valid_to] tại ngày giao."""
    if not _valid_iso(day):
        return {"policy_id": None, "abstain": True, "reason": "thiếu ngày giao"}
    assert isinstance(day, str)
    matches = [
        p
        for p in policies
        if p.get("source") == "policy_db"
        and isinstance(p.get("valid_from"), str)
        and p["valid_from"] <= day
        and (p.get("valid_to") is None or (isinstance(p.get("valid_to"), str) and day <= p["valid_to"]))
    ]
    if not matches:
        return {"policy_id": None, "abstain": True, "reason": "không có điều khoản hiệu lực"}
    chosen = max(matches, key=lambda p: p["valid_from"])
    return {**chosen, "abstain": False}
