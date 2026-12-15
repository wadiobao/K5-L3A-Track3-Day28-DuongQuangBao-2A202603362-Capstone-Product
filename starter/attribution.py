"""CP3 · Quy lỗi: gắn nhãn mỗi lượt trượt cho phần hỏng ĐẦU TIÊN (Video L3).

Bộ nhãn và thứ tự xét: docs/FAILURE_TAXONOMY.md.
"""
from __future__ import annotations

import re
from datetime import datetime

from logix import checker as logix_checker
from logix.world import DATE_PATTERN

LABELS = ("CHECKER", "SENSE", "CONTRACT", "KNOW", "DECIDE", "ACT")
_DATE_FORMATS = (
    (re.compile(r"^\d{4}-\d{2}-\d{2}$"), "%Y-%m-%d"),
    (re.compile(r"^\d{2}/\d{2}/\d{4}$"), "%d/%m/%Y"),
    (re.compile(r"^\d{2}-\d{2}-\d{4}$"), "%d-%m-%Y"),
)


def normalize_date(value: object) -> str | None:
    """Chuẩn hoá các định dạng ngày thường gặp về ISO YYYY-MM-DD để tách lỗi sai nghĩa (SENSE) khỏi sai dạng (CONTRACT)."""
    if not isinstance(value, str):
        return None
    text = value.strip()
    for pat, fmt in _DATE_FORMATS:
        if pat.match(text):
            try:
                return datetime.strptime(text, fmt).date().isoformat()
            except ValueError:
                return None
    return None


def tag_failure(trace: dict) -> str | None:
    """Quy mỗi lượt lỗi về đúng một nhãn MECE ứng với điểm hỏng đầu tiên trên dòng dữ liệu chảy qua agent."""
    chk = trace.get("checker") or {}
    gold = trace.get("gold") or {}
    final_state = trace.get("final_state") or {}

    if chk.get("read_from") != "state":
        state_pass = (
            chk["state_pass"]
            if "state_pass" in chk
            else logix_checker.check(gold, final_state)["pass"]
        )
        if bool(chk.get("pass")) != bool(state_pass):
            return "CHECKER"

    if chk.get("pass"):
        return None

    steps = trace.get("steps") or {}
    voice = steps.get("voice")
    receipt = steps.get("receipt")
    gold_slots = gold.get("slots") or {}

    if not isinstance(voice, dict) or not isinstance(receipt, dict):
        return "SENSE"
    if voice.get("order_id") != gold_slots.get("voice_order_id"):
        return "SENSE"
    if receipt.get("order_id") != gold_slots.get("receipt_order_id"):
        return "SENSE"

    raw_date = receipt.get("delivered_date")
    gold_date = gold_slots.get("delivered_date")
    norm_date = normalize_date(raw_date)
    if (gold_date is None and raw_date is not None) or norm_date != gold_date:
        return "SENSE"

    if raw_date is not None and (not isinstance(raw_date, str) or not re.match(DATE_PATTERN, raw_date) or norm_date != raw_date):
        return "CONTRACT"

    know = steps.get("knowledge")
    if not isinstance(know, dict) or know.get("policy_id") != gold.get("policy_id"):
        return "KNOW"
    if gold.get("outcome") != "ASK_BACK":
        mem = steps.get("memory")
        if not isinstance(mem, dict) or mem.get("prior_comp") != gold.get("prior_comp"):
            return "KNOW"

    dec = steps.get("decision")
    if (
        not isinstance(dec, dict)
        or dec.get("outcome") != gold.get("outcome")
        or dec.get("amount") != gold.get("amount")
    ):
        return "DECIDE"

    return "ACT"


def failure_table(traces: list[dict]) -> dict[str, int]:
    """Đếm tần suất từng nhãn lỗi trên toàn bộ slice, giữ nguyên thứ tự chuẩn của LABELS để đối chiếu trước/sau."""
    counts = {label: 0 for label in LABELS}
    for trace in traces:
        label = tag_failure(trace)
        if label is not None:
            counts[label] += 1
    return counts


def first_fix(table: dict[str, int], fix_cost: dict[str, float]) -> str | None:
    """Chọn hạng mục sửa trước theo đòn bẩy kinh tế count / fix_cost lớn nhất (hoà thì ưu tiên thứ tự chữ cái A→Z)."""
    active = [label for label, cnt in table.items() if cnt > 0]
    if not active:
        return None
    return min(active, key=lambda label: (-(table[label] / fix_cost[label]), label))


def failures_by_kind(traces: list[dict]) -> dict[str, dict[str, int]]:
    """Lập bảng chéo kind × nhãn lỗi (chỉ ghi nhận các cặp thực sự xuất hiện) để phát hiện kênh lỗi đặc thù."""
    cross: dict[str, dict[str, int]] = {}
    for trace in traces:
        label = tag_failure(trace)
        if label is None:
            continue
        kind = trace.get("kind") or (trace.get("gold") or {}).get("kind", "normal")
        bucket = cross.setdefault(kind, {})
        bucket[label] = bucket.get(label, 0) + 1
    return cross
