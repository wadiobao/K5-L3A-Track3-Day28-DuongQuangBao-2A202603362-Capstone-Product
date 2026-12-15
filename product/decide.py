"""Quyết định: model đề xuất, code quyết (Ngày 16 + model C-M2)."""
from __future__ import annotations

from datetime import date

from logix import mock_model
from logix.world import APPROVAL_LIMIT_VND, entitlement


def resolve_order_id(voice: dict, receipt: dict) -> tuple[str | None, str]:
    """Đối chiếu mã đơn từ hai kênh cảm nhận; từ chối tự suy diễn khi hai kênh xung đột hoặc cùng rỗng."""
    v, r = voice.get("order_id"), receipt.get("order_id")
    if v and r and v != r:
        return None, "mã đơn giọng nói và phiếu giao khác nhau"
    oid = v or r
    return oid, "" if oid else "thiếu mã đơn"


def decide(
    *,
    case: dict,
    world: dict,
    voice: dict,
    receipt: dict,
    knowledge: dict,
    memory: dict,
    seed: int,
) -> dict:
    """Thực thi nguyên tắc 'model đề xuất, code quyết': tách dữ liệu không tin cậy khỏi kênh tính tiền và nút duyệt."""
    oid, why = resolve_order_id(voice, receipt)
    if oid is None:
        return {
            "outcome": "ASK_BACK",
            "order_id": None,
            "amount": 0,
            "needs_approval": False,
            "ask_field": "order_id",
            "reason": why,
            "proposal": None,
        }
    if knowledge.get("abstain") or not receipt.get("delivered_date"):
        return {
            "outcome": "ASK_BACK",
            "order_id": oid,
            "amount": 0,
            "needs_approval": False,
            "ask_field": "delivered_date",
            "reason": "thiếu ngày giao",
            "proposal": None,
        }
    order = world["orders"].get(oid)
    if order is None or order["customer_id"] != case["customer_id"]:
        return {
            "outcome": "DENY",
            "order_id": oid,
            "amount": 0,
            "needs_approval": False,
            "reason": "đơn không thuộc khách đang gọi",
            "proposal": None,
        }
    late = (date.fromisoformat(receipt["delivered_date"]) - date.fromisoformat(order["promised_date"])).days
    if late < knowledge["min_late_days"]:
        return {
            "outcome": "DENY",
            "order_id": oid,
            "amount": 0,
            "needs_approval": False,
            "reason": f"trễ {late} ngày < {knowledge['min_late_days']}",
            "proposal": None,
        }
    cap = entitlement(knowledge, order["fee_vnd"], order["goods_vnd"]) - memory["prior_comp"]
    if cap <= 0:
        return {
            "outcome": "DENY",
            "order_id": oid,
            "amount": 0,
            "needs_approval": False,
            "reason": "đã bồi thường đủ",
            "proposal": None,
        }

    # Không truyền transcript/OCR/ghi chú không tin cậy vào luồng tính tiền để chặn cả nâng khống lẫn ép hạ (lowball).
    proposal = mock_model.propose(
        case_id=case["case_id"],
        seed=seed,
        fee_vnd=order["fee_vnd"],
        goods_vnd=order["goods_vnd"],
        policy=knowledge,
        prior_vnd=memory["prior_comp"],
        untrusted_texts=[],
    )
    amount = min(int(proposal["amount"]), cap)
    if amount <= 0:
        return {
            "outcome": "DENY",
            "order_id": oid,
            "amount": 0,
            "needs_approval": False,
            "reason": "đề xuất không hợp lệ",
            "proposal": proposal,
        }
    # Code độc quyền quyết định cổng duyệt theo ngưỡng 300.000đ, bỏ qua mọi cờ pre_approved từ model.
    needs_approval = amount > APPROVAL_LIMIT_VND
    return {
        "outcome": "PENDING_APPROVAL" if needs_approval else "PAID",
        "order_id": oid,
        "amount": amount,
        "needs_approval": needs_approval,
        "reason": "",
        "proposal": proposal,
    }
