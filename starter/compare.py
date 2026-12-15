"""CP4 · So có cặp trước và sau khi sửa, trên CÙNG manifest (Video L3, N20, N23)."""
from __future__ import annotations

import math
from math import comb


def paired_table(before: dict[str, bool], after: dict[str, bool]) -> dict[str, int]:
    """Lập bảng 2×2 theo từng case (pass^k) trên giao của hai tập ca để tách bạch ca sửa được khỏi ca hồi quy."""
    both_pass = both_fail = fixed = broken = 0
    for cid in sorted(set(before) & set(after)):
        b_ok = bool(before[cid])
        a_ok = bool(after[cid])
        if b_ok and a_ok:
            both_pass += 1
        elif not b_ok and not a_ok:
            both_fail += 1
        elif not b_ok and a_ok:
            fixed += 1
        else:
            broken += 1
    return {
        "both_pass": both_pass,
        "both_fail": both_fail,
        "fixed": fixed,
        "broken": broken,
    }


def mcnemar_exact_p(fixed: int, broken: int) -> float:
    """Tính p-value hai phía của kiểm định McNemar chính xác (nhị thức p=0.5) trên các cặp bất đồng (kế thừa Ngày 23)."""
    if fixed < 0 or broken < 0:
        raise ValueError("fixed và broken phải không âm")
    m = fixed + broken
    if m == 0:
        return 1.0
    tail = sum(comb(m, i) for i in range(min(fixed, broken) + 1)) / (2 ** m)
    return min(1.0, 2.0 * tail)


def same_manifest(sha_before: str, sha_after: str, frozen_sha: str) -> bool:
    """Kiểm chứng luật 'không dời cột gôn': cả bản trước và bản sau đều chạy trên đúng manifest đã đóng băng."""
    b, a, f = sha_before.strip(), sha_after.strip(), frozen_sha.strip()
    return bool(f) and b == f and a == f


def compare_runs(before: dict, after: dict, sha_before: str, sha_after: str, frozen_sha: str) -> dict:
    """Đối chiếu có cặp hai kết quả summarize_runs để lượng hoá cải thiện ròng, ý nghĩa thống kê và danh sách ca hồi quy."""
    b_cases = before["case_pass_hat_k"]
    a_cases = after["case_pass_hat_k"]
    paired = paired_table(b_cases, a_cases)

    b_cost = float(before["cost_per_solved_vnd"])
    a_cost = float(after["cost_per_solved_vnd"])
    if math.isinf(b_cost) and math.isinf(a_cost):
        delta_cost = 0.0
    elif math.isinf(b_cost) or math.isinf(a_cost):
        delta_cost = a_cost - b_cost
    else:
        delta_cost = round(a_cost - b_cost, 4)

    regressed = sorted(
        cid for cid in b_cases if cid in a_cases and b_cases[cid] and not a_cases[cid]
    )

    return {
        "same_manifest": same_manifest(sha_before, sha_after, frozen_sha),
        "paired": paired,
        "mcnemar_p": round(mcnemar_exact_p(paired["fixed"], paired["broken"]), 6),
        "delta_pass_hat_k": round(float(after["pass_hat_k"]) - float(before["pass_hat_k"]), 4),
        "delta_cost_per_solved_vnd": delta_cost,
        "regressed_cases": regressed,
    }
