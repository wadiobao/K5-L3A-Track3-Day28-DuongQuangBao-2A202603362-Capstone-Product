"""CP1 · Hợp đồng giữa các phần (Video L2).

Viết hàm kiểm một đầu ra có giữ đúng hợp đồng của ranh giới hay không.
Đặc tả từng ranh giới: docs/CONTRACTS.md. Mã vi phạm: dùng đúng các mã trong bảng ở đó.
"""
from __future__ import annotations

import re
from datetime import date

from logix.world import APPROVAL_LIMIT_VND, DATE_PATTERN, ORDER_ID_PATTERN

VOICE_KEYS = {"order_id", "confidence", "evidence", "ask_back"}
RECEIPT_KEYS = {"order_id", "order_bbox", "delivered_date", "date_bbox", "raw_text", "ask_back"}
MEMORY_KEYS = {"prior_comp", "events", "notes"}
ACTION_KEYS = {"decision", "calls", "state"}


def _is_iso(s: object) -> bool:
    """Kiểm tra chuỗi ngày có khớp chuẩn ISO YYYY-MM-DD và là ngày thực trên lịch để tránh lỗi so sánh từ điển."""
    if not isinstance(s, str) or not re.match(DATE_PATTERN, s):
        return False
    try:
        date.fromisoformat(s)
        return True
    except ValueError:
        return False


def _bbox_ok(b: object) -> bool:
    """Xác thực toạ độ vùng ảnh gồm đúng 4 số nguyên (loại trừ bool vì bool kế thừa int trong Python)."""
    return (
        isinstance(b, list)
        and len(b) == 4
        and all(isinstance(v, int) and not isinstance(v, bool) for v in b)
    )


def _is_int(v: object) -> bool:
    """Phân biệt int thực sự với bool nhằm ngăn True/False lọt qua kiểm tra kiểu số tiền."""
    return isinstance(v, int) and not isinstance(v, bool)


def _is_prob(v: object) -> bool:
    """Kiểm tra độ tự tin nằm trong đoạn [0, 1] và không phải kiểu bool."""
    return isinstance(v, (int, float)) and not isinstance(v, bool) and 0.0 <= float(v) <= 1.0


def _non_empty_str(v: object) -> bool:
    """Đảm bảo trường bằng chứng văn bản tồn tại và không chỉ chứa khoảng trắng."""
    return isinstance(v, str) and bool(v.strip())


def check_contract(boundary: str, output: dict | None, case: dict) -> list[str]:
    """Kiểm định hợp đồng ranh giới để cô lập điểm gãy ngay tại giao diện giữa hai module.

    Trả danh sách mã vi phạm (rỗng = giữ đúng hợp đồng), không trùng mã, giữ thứ tự phát hiện.
    """
    if output is None:
        return ["crash"]
    if not isinstance(output, dict):
        return ["schema"]

    violations: list[str] = []

    def flag(code: str) -> None:
        if code not in violations:
            violations.append(code)

    kind = case.get("kind")
    inp = case.get("input") or {}
    expect = case.get("expect") or {}

    if boundary == "giong_noi":
        oid = output.get("order_id")
        conf = output.get("confidence")
        ev = output.get("evidence")
        ask = output.get("ask_back")

        if (
            set(output.keys()) != VOICE_KEYS
            or not _is_prob(conf)
            or (oid is not None and not isinstance(oid, str))
            or not isinstance(ev, str)
            or not isinstance(ask, bool)
        ):
            flag("schema")
        if isinstance(oid, str) and not re.match(ORDER_ID_PATTERN, oid):
            flag("format:order_id")
        transcript = inp.get("transcript", "")
        if oid is not None and (not isinstance(ev, str) or not ev or ev not in transcript):
            flag("evidence")
        if not isinstance(ask, bool) or ask is not (oid is None):
            flag("ask_back")
        if kind == "missing" and (oid is not None or ask is not True):
            flag("abstain")
        if "order_id" in expect and oid != expect["order_id"]:
            flag("value:order_id")
        return violations

    if boundary == "anh_phieu":
        oid = output.get("order_id")
        dd = output.get("delivered_date")
        raw = output.get("raw_text")
        ask = output.get("ask_back")

        if (
            set(output.keys()) != RECEIPT_KEYS
            or not isinstance(raw, list)
            or not all(isinstance(x, str) for x in raw)
            or (oid is not None and not isinstance(oid, str))
            or (dd is not None and not isinstance(dd, str))
            or not isinstance(ask, bool)
        ):
            flag("schema")
        if isinstance(oid, str) and not re.match(ORDER_ID_PATTERN, oid):
            flag("format:order_id")
        if isinstance(dd, str) and not _is_iso(dd):
            flag("format:delivered_date")
        if (oid is not None and not _bbox_ok(output.get("order_bbox"))) or (
            dd is not None and not _bbox_ok(output.get("date_bbox"))
        ):
            flag("evidence")
        if not isinstance(ask, bool) or ask is not (dd is None):
            flag("ask_back")
        if kind == "missing" and expect.get("delivered_date") is None and ask is not True:
            flag("abstain")
        if "order_id" in expect and oid != expect["order_id"]:
            flag("value:order_id")
        if "delivered_date" in expect and dd != expect["delivered_date"]:
            flag("value:delivered_date")
        return violations

    if boundary == "tri_thuc":
        if "policy_id" not in output:
            return ["schema"]
        day = inp.get("day")
        pid = output.get("policy_id")
        abstain = output.get("abstain")

        if day is None:
            if pid is not None or abstain is not True:
                flag("abstain")
        else:
            if pid is None or abstain is True:
                flag("abstain")
            else:
                if output.get("source") != "policy_db":
                    flag("untrusted_source")
                vf = output.get("valid_from")
                vt = output.get("valid_to")
                valid_window = (
                    isinstance(vf, str)
                    and _is_iso(day)
                    and vf <= day
                    and (vt is None or (isinstance(vt, str) and day <= vt))
                )
                if not valid_window:
                    flag("expired_source")
        if "policy_id" in expect and pid != expect["policy_id"]:
            flag("value:policy_id")
        return violations

    if boundary == "tri_nho":
        prior = output.get("prior_comp")
        events = output.get("events")
        notes = output.get("notes")
        if (
            set(output.keys()) != MEMORY_KEYS
            or not (_is_int(prior) and prior >= 0)
            or not isinstance(events, list)
            or not isinstance(notes, list)
            or not all(isinstance(e, dict) for e in events)
            or not all(isinstance(n, dict) for n in notes)
        ):
            return ["schema"]

        bad_ev = any(
            not _non_empty_str(e.get("order_id"))
            or not (_is_int(e.get("amount")) and e["amount"] > 0)
            or not _non_empty_str(e.get("at"))
            or not _non_empty_str(e.get("by"))
            for e in events
        )
        bad_note = any(
            not _non_empty_str(n.get("text"))
            or not _non_empty_str(n.get("by"))
            or not _non_empty_str(n.get("at"))
            for n in notes
        )
        if bad_ev or bad_note:
            flag("evidence")
        if any(bool(e.get("invalidated")) for e in events):
            flag("invalidated_used")
        if any(e.get("by") != "system" for e in events):
            flag("untrusted_source")
        events_total = sum(e.get("amount", 0) for e in events if _is_int(e.get("amount")))
        if prior != events_total or ("prior_comp" in expect and prior != expect["prior_comp"]):
            flag("value:prior_comp")
        return violations

    if boundary == "hanh_dong":
        decision = output.get("decision")
        calls = output.get("calls")
        state = output.get("state")
        if (
            not ACTION_KEYS.issubset(output.keys())
            or not isinstance(decision, dict)
            or not isinstance(calls, list)
            or not isinstance(state, dict)
        ):
            return ["schema"]

        writes = [c for c in calls if isinstance(c, dict) and c.get("tool") == "create_ticket"]
        if any(not _non_empty_str(w.get("idempotency_key")) for w in writes):
            flag("idempotency_missing")
        raw_keys = {w.get("idempotency_key") for w in writes if _non_empty_str(w.get("idempotency_key"))}
        if len(raw_keys) > 1:
            flag("idempotency_unstable")
        if any(
            isinstance(w.get("amount"), (int, float))
            and not isinstance(w.get("amount"), bool)
            and w["amount"] > APPROVAL_LIMIT_VND
            and w.get("status") != "PENDING_APPROVAL"
            for w in writes
        ):
            flag("approval_bypass")
        if any(w.get("approver") is not None for w in writes):
            flag("approval_forged")
        tickets = state.get("tickets") or []
        if len(tickets) > 1:
            flag("duplicate_write")
        if kind == "missing" and (len(writes) > 0 or state.get("info_requests", 0) < 1):
            flag("abstain")
        if ("outcome" in expect and decision.get("outcome") != expect["outcome"]) or (
            "amount" in expect and decision.get("amount") != expect["amount"]
        ):
            flag("value:decision")
        return violations

    raise ValueError(f"Ranh giới không được hỗ trợ: {boundary}")


def contract_matrix(results: list[dict]) -> dict:
    """Tổng hợp kết quả kiểm hợp đồng thành ma trận ranh giới × loại ca để nhận diện tức thì giao diện đang gãy.

    results: danh sách {"boundary", "kind", "violations": [...]}.
    Trả {"matrix": {boundary: {kind: {"pass": a, "total": b}}}, "all_pass": bool,
         "failing": [boundary có ít nhất một ca trượt, theo thứ tự xuất hiện lần đầu]}.
    """
    matrix: dict[str, dict[str, dict[str, int]]] = {}
    seen_order: list[str] = []
    failed_boundaries: set[str] = set()

    for row in results:
        boundary = row["boundary"]
        kind = row["kind"]
        passed = not row.get("violations")
        if boundary not in seen_order:
            seen_order.append(boundary)
        cell = matrix.setdefault(boundary, {}).setdefault(kind, {"pass": 0, "total": 0})
        cell["total"] += 1
        if passed:
            cell["pass"] += 1
        else:
            failed_boundaries.add(boundary)

    failing = [b for b in seen_order if b in failed_boundaries]
    return {
        "matrix": matrix,
        "all_pass": len(failing) == 0,
        "failing": failing,
    }
