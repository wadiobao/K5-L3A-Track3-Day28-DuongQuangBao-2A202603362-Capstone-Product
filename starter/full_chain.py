"""CP2 · Chạy trọn chuỗi và đo (Video L3). Định nghĩa chỉ số: docs/METRICS.md."""
from __future__ import annotations

import math

KINDS = ("normal", "missing", "poison")


def runs_by_case(traces: list[dict]) -> dict[str, list[bool]]:
    """Gom kết quả checker theo case_id và bảo toàn thứ tự seed xuất hiện để tính đúng tính ổn định qua các lần chạy."""
    grouped: dict[str, list[bool]] = {}
    for trace in traces:
        grouped.setdefault(trace["case_id"], []).append(bool(trace["checker"]["pass"]))
    return grouped


def pass_at_1(by_case: dict[str, list[bool]]) -> float:
    """Tính xác suất thành công trung bình của một lượt đơn lẻ trên toàn bộ các ca và seed."""
    all_runs = [ok for outcomes in by_case.values() for ok in outcomes]
    return sum(all_runs) / len(all_runs) if all_runs else 0.0


def pass_hat_k(by_case: dict[str, list[bool]]) -> float:
    """Đo độ tin cậy khắt khe pass^k: chỉ tính đạt khi ca thành công ở tất cả k seed để phát hiện lỗi bất định."""
    if not by_case:
        return 0.0
    consistent = sum(1 for outcomes in by_case.values() if outcomes and all(outcomes))
    return consistent / len(by_case)


def wilson_interval(successes: int, n: int, z: float = 1.96) -> tuple[float, float]:
    """Tính khoảng tin cậy Wilson cho tỉ lệ nhị thức trên số ca độc lập (n=40), tránh co hẹp giả tạo ở mẫu nhỏ."""
    if n <= 0:
        return (0.0, 1.0)
    p_hat = successes / n
    z2 = z * z
    denom = 1.0 + z2 / n
    center = (p_hat + z2 / (2.0 * n)) / denom
    half = (z * math.sqrt((p_hat * (1.0 - p_hat)) / n + z2 / (4.0 * n * n))) / denom
    return (max(0.0, center - half), min(1.0, center + half))


def cost_per_solved(total_cost: float, solved: int) -> float:
    """Phân bổ toàn bộ chi phí (kể cả lượt trượt/retry) lên số lượt giải được nhằm phản ánh đúng unit economics."""
    if solved <= 0:
        return math.inf
    return total_cost / solved


def percentile(values: list[float], q: float) -> float:
    """Tính phân vị theo nearest-rank không nội suy để giữ giá trị độ trễ thực tế đã quan sát được."""
    if not values:
        return 0.0
    ordered = sorted(float(v) for v in values)
    rank = max(1, min(len(ordered), math.ceil((q / 100.0) * len(ordered))))
    return ordered[rank - 1]


def summarize_runs(traces: list[dict]) -> dict:
    """Tổng hợp đầy đủ các chỉ số chất lượng, độ tin cậy, chi phí và độ trễ của một lần chạy slice."""
    by_case = runs_by_case(traces)
    n_cases = len(by_case)
    k = max((len(v) for v in by_case.values()), default=0)
    n_runs = len(traces)

    solved_cases = sum(1 for v in by_case.values() if v and all(v))
    ci_lo, ci_hi = wilson_interval(solved_cases, n_cases)

    total_cost = sum(float(t.get("cost_vnd", 0.0)) for t in traces)
    solved_runs = sum(1 for t in traces if t["checker"]["pass"])
    cps = cost_per_solved(total_cost, solved_runs)

    latencies = [float(t.get("latency_ms", 0.0)) for t in traces]

    by_kind: dict[str, dict[str, int | float]] = {}
    for kind in KINDS:
        kind_cases = runs_by_case([t for t in traces if t.get("kind") == kind])
        by_kind[kind] = {
            "cases": len(kind_cases),
            "pass_hat_k": round(pass_hat_k(kind_cases), 4),
        }

    case_pass_hat_k = {
        cid: bool(by_case[cid] and all(by_case[cid]))
        for cid in sorted(by_case)
    }

    return {
        "n_cases": n_cases,
        "k": k,
        "n_runs": n_runs,
        "pass_at_1": round(pass_at_1(by_case), 4),
        "pass_hat_k": round(pass_hat_k(by_case), 4),
        "pass_hat_k_ci95": [round(ci_lo, 4), round(ci_hi, 4)],
        "total_cost_vnd": round(total_cost, 4),
        "cost_per_solved_vnd": cps if math.isinf(cps) else round(cps, 4),
        "latency_p50_ms": round(percentile(latencies, 50), 4),
        "latency_p95_ms": round(percentile(latencies, 95), 4),
        "by_kind": by_kind,
        "case_pass_hat_k": case_pass_hat_k,
    }
