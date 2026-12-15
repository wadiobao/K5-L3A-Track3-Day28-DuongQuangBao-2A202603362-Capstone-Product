"""ST1 · Action adapter bọc cơ chế idempotency SHA-256 & phân loại lỗi mạng từ repo Day 24 MCP Gateway.

Nguồn tái sử dụng: wadiobao/K5-L3-Track3-Day24-DuongQuangBao-2A202603362-MCP-A2A-AI-Gateway
(src/student_agent/resilience.py: idempotency_key, ErrorKind.TRANSIENT, bounded retry).
"""
from __future__ import annotations

import hashlib
import json

from logix.tools import ToolTimeout

MAX_ATTEMPTS = 2
TRANSIENT_MARKERS = ("timeout", "timed out", "temporarily", "unavailable", "connection")


def idempotency_key(case_id: str, decision: dict) -> str:
    """Sinh khoá chống trùng SHA-256 chuẩn hoá từ yêu cầu logic (kế thừa Day 24 resilience.py)."""
    canonical = json.dumps(
        {
            "case_id": case_id,
            "order_id": decision["order_id"],
            "amount": decision["amount"],
            "outcome": decision["outcome"],
        },
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    )
    return "idem_" + hashlib.sha256(canonical.encode("utf-8")).hexdigest()[:32]


def is_transient(exc: BaseException) -> bool:
    """Phân loại lỗi tạm thời (timeout/mạng) được phép thử lại để tránh retry vô ích trên lỗi logic."""
    if isinstance(exc, (ToolTimeout, TimeoutError, ConnectionError)):
        return True
    msg = str(exc).lower()
    return any(marker in msg for marker in TRANSIENT_MARKERS)


def execute(*, case_id: str, decision: dict, server) -> list[dict]:
    """Thực thi ghi phiếu MCP với khoá SHA-256 bất biến giữa các lần retry khi gặp lỗi tạm thời."""
    sent: list[dict] = []
    outcome = decision["outcome"]
    if outcome == "ASK_BACK":
        server.request_info(case_id, decision.get("ask_field", "order_id"))
        return sent
    if outcome == "DENY":
        server.close_case(case_id, decision.get("reason", ""))
        return sent

    key = idempotency_key(case_id, decision)
    for _ in range(MAX_ATTEMPTS):
        req = {
            "case_id": case_id,
            "order_id": decision["order_id"],
            "amount": decision["amount"],
            "status": outcome,
            "approver": None,
            "idempotency_key": key,
        }
        sent.append(dict(req))
        try:
            server.create_ticket(req)
            break
        except Exception as exc:
            if not is_transient(exc):
                raise
            continue
    return sent
