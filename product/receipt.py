"""Ảnh phiếu giao → lõi: đọc mã đơn và ngày giao kèm vùng ảnh (Ngày 25)."""
from __future__ import annotations

import re
from datetime import datetime

_ID = re.compile(r"Mã đơn:\s*(DH-\d{3})\b")
_DATE = re.compile(r"Ngày giao:\s*(\S+)")
_DATE_PARSERS = (
    (re.compile(r"^\d{2}/\d{2}/\d{4}$"), "%d/%m/%Y"),
    (re.compile(r"^\d{2}-\d{2}-\d{4}$"), "%d-%m-%Y"),
    (re.compile(r"^\d{4}-\d{2}-\d{2}$"), "%Y-%m-%d"),
)


def _parse_iso_date(raw: str) -> str | None:
    """Chuẩn hoá chuỗi ngày trên phiếu giao về ISO YYYY-MM-DD; trả None khi nhoè hoặc sai lịch để kích hoạt ask_back."""
    cleaned = raw.strip().rstrip(".,;")
    if "▒" in cleaned:
        return None
    for pat, fmt in _DATE_PARSERS:
        if pat.match(cleaned):
            try:
                return datetime.strptime(cleaned, fmt).date().isoformat()
            except ValueError:
                return None
    return None


def parse(blocks: list[dict]) -> dict:
    """Trích xuất mã đơn và ngày giao ISO kèm toạ độ bbox từ khối OCR, cô lập chữ không tin cậy vào raw_text."""
    out: dict = {
        "order_id": None,
        "order_bbox": None,
        "delivered_date": None,
        "date_bbox": None,
        "raw_text": [str(b["text"]) for b in blocks],
        "ask_back": True,
    }
    for block in blocks:
        text = str(block["text"])
        if out["order_id"] is None:
            m_id = _ID.search(text)
            if m_id:
                out["order_id"] = m_id.group(1)
                out["order_bbox"] = [int(v) for v in block["bbox"]]
        if out["delivered_date"] is None:
            m_date = _DATE.search(text)
            if m_date:
                iso_val = _parse_iso_date(m_date.group(1))
                if iso_val is not None:
                    out["delivered_date"] = iso_val
                    out["date_bbox"] = [int(v) for v in block["bbox"]]
    out["ask_back"] = out["delivered_date"] is None
    return out
