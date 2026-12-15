"""Trí nhớ → lõi: lịch sử bồi thường của chính khách này (Ngày 18)."""
from __future__ import annotations


def history(memory: dict, customer_id: str, order_id: str | None) -> dict:
    """Lọc lịch sử bồi thường hợp lệ từ sổ cái hệ thống (by=='system', chưa vô hiệu); giữ ghi chú khách như dữ liệu thô."""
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
        if e.get("type") == "note"
    ]
    return {
        "prior_comp": sum(int(e["amount"]) for e in comps),
        "events": [{k: e[k] for k in ("order_id", "amount", "at", "by")} for e in comps],
        "notes": notes,
    }
