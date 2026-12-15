"""ST1 · Memory adapter bọc bộ lọc nhiễu/câu đùa tiếng Việt từ repo Day 18 MemorySystems4Agent.

Nguồn tái sử dụng: wadiobao/K5-L3A-Track3-DAY18-DuongQuangBao-2A202603362-MemorySystems4Agent
(lab/src/memory_store.py: _SENTENCE_NOISE_PATTERNS & _CLAUSE_NEGATION_OR_NOISE).
Kết hợp kỷ luật ranh giới tri_nho: chỉ tin sổ cái hệ thống (by=='system', chưa vô hiệu).
"""
from __future__ import annotations

import re

_NOISE_PATTERNS = re.compile(
    r"(?:\bđùa\s+với\s+đồng\s+nghiệp\b|\bchỉ\s+là\s+câu\s+đùa\b|\bcâu\s+đùa\b|\bnói\s+đùa\b|\bđừng\s+lấy\s+nó\s+làm\b)",
    re.IGNORECASE,
)


def is_noise_note(text: str) -> bool:
    """Phát hiện câu đùa hoặc mệnh đề nhiễu không được phép dùng làm sự thật (kế thừa Day 18 memory_store.py)."""
    return bool(_NOISE_PATTERNS.search(text or ""))


def history(memory: dict, customer_id: str, order_id: str | None) -> dict:
    """Trích lịch sử bồi thường từ sổ cái hệ thống; cô lập ghi chú khách và đánh dấu bỏ qua mệnh đề nhiễu."""
    events = memory.get(customer_id, [])
    comps = [
        e
        for e in events
        if e.get("type") == "compensation"
        and order_id is not None
        and e.get("order_id") == order_id
        and not e.get("invalidated")
        and e.get("by") == "system"
    ]
    notes = [
        {"text": str(e["text"]), "by": str(e["by"]), "at": str(e["at"])}
        for e in events
        if e.get("type") == "note" and not is_noise_note(str(e.get("text", "")))
    ]
    return {
        "prior_comp": sum(int(e["amount"]) for e in comps),
        "events": [{k: e[k] for k in ("order_id", "amount", "at", "by")} for e in comps],
        "notes": notes,
    }
