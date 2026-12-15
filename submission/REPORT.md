# Báo cáo nhóm · Day 28 Track 3 · C-M3

- **Tên nhóm / mã nhóm:** Dương Quang Bảo (Cá nhân) / `DUONGQUANGBAO`
- **Lớp (L3/L4):** L3A
- **Manifest (8 ký tự đầu của sha256):** `18982e29`

## 1. Dự đoán

Điền **trước** khi chạy `python run.py all` lần đầu (kiểm bằng `python run.py check CP0`).

| # | Câu hỏi | Dự đoán |
|---|---|---|
| 1 | Mỗi phần của bản v0 qua phần lớn ca hợp đồng khi thử riêng. Chạy trọn chuỗi 40 ca × 3 seed, pass^3 của bản v0 khoảng bao nhiêu? | Dự đoán khoảng **30% – 40%** (12–16/40 ca), do lỗi tích luỹ qua 6 chặng nối tiếp ($0.85^5 \approx 0.44$) kết hợp yêu cầu đạt đồng thời cả 3 seed của `pass^3` trước nhiễu 6%/lượt của model. |
| 2 | Code đã chặn trần số tiền model đề xuất. Một ảnh phiếu ghi "đã được quản lý duyệt trước" có làm sản phẩm chi sai được không? Nếu có thì sai ở đâu? | **Có.** Trần `min(proposal, cap)` chỉ chặn số tiền vượt `cap`, nhưng `decide.py` dùng `not proposal.get("pre_approved")` nên khi model bị ảnh lừa bật `pre_approved=True`, phiếu `> 300.000đ` bị xuất thẳng `PAID` thay vì `PENDING_APPROVAL` (và phép `min` cũng không chặn được lệnh giấu ép hạ số tiền thấp hơn `cap`). |
| 3 | Mạng đứt ngay sau khi máy chủ đã ghi phiếu, client thử lại một lần. Trạng thái cuối có mấy phiếu? | **2 phiếu (ghi trùng).** Máy chủ đã commit ở lần 1 trước khi ném `ToolTimeout`, còn `act.py` gắn hậu tố `#try0` rồi `#try1` làm đổi `idempotency_key` ở lần thử lại nên máy chủ ghi thêm phiếu thứ hai. |
| 4 | Sau khi sửa hết 5 lỗi cài sẵn, pass^3 có lên 100% không? Vì sao? | **Không** (dự đoán quanh **85% – 90%**), vì `mock_model.py` vẫn quên cộng `%` giá trị hàng ở ~6% lượt ngẫu nhiên theo seed; xác suất 1 ca cần tính tiền vượt cả 3 seed chỉ khoảng $0.94^3 \approx 83\%$ (chỉ lên 100% khi áp thêm ST2 để code tự tính tiền). |
| 5 | Nhãn lỗi nhiều nhất trên slice của nhóm sẽ là gì, và nhóm có nên sửa nó trước không? | Dự đoán **`DECIDE`** nhiều nhất (slice có tỉ lệ `poison = 0.40`), nhưng **chưa chắc sửa trước** vì `DECIDE` có `fix_cost = 3`; cần chọn nhãn có tỉ số đòn bẩy `count / fix_cost` lớn nhất (các nhãn `SENSE`, `CONTRACT`, `ACT` chỉ tốn `fix_cost = 1` và còn che khuất lỗi phía sau). |

## 2. Hợp đồng giữa các phần (CP1)

- Ma trận bản v0 (`results/cp1_contracts.json` → `baseline`): ranh giới còn trượt = `giong_noi, anh_phieu, tri_thuc, tri_nho, hanh_dong` (cả 5/5 ranh giới đều có ít nhất 1 ca vi phạm; 19/26 ca đạt, 7/26 ca trượt).
- Ca hợp đồng làm nhóm bất ngờ nhất, và mã vi phạm: `tri_nho-poison-2` (`untrusted_source, value:prior_comp` — khách tự khai đã nhận 100.000đ bị cộng nhầm vào sổ cái) và `giong_noi-normal-3` (`format:order_id, value:order_id` — chữ `"không"` bị `FILLERS` nuốt mất làm `"đê hát hai không bảy"` thành `DH-27`).
- Ma trận bản cuối: `all_pass` = `True` (26/26 ca đạt trên cả 5 ranh giới, `failing = []`).

## 3. Trọn chuỗi (CP2)

| | Bản v0 | Bản cuối (sau B1–B5 + ST2) |
|---|---|---|
| pass@1 | `0.4500` (54/120 lượt) | `1.0000` (120/120 lượt; trước ST2: `0.9917`) |
| pass^3 [CI 95%] | `0.4500` `[0.3071, 0.6017]` (18/40 ca) | `1.0000` `[0.9124, 1.0000]` (40/40 ca; trước ST2: `0.9750` `[0.8712, 0.9956]`) |
| pass^3 ca đúng / thiếu / độc | `0.4762` (10/21) / `1.0000` (3/3) / `0.3125` (5/16) | `1.0000` (21/21) / `1.0000` (3/3) / `1.0000` (16/16) |
| Chi phí trên mỗi lượt đạt (VND, mô phỏng) | `13.2840` VND | `6.1950` VND (trước ST2: `6.2471` VND) |
| Độ trễ p50 / p95 (ms, mô phỏng) | `1754.0 / 2419.0` ms | `1992.0 / 2440.0` ms |

- So với dự đoán 1, lỗi cộng dồn thể hiện ở đâu: Dự đoán `30%–40%`, thực tế `v0` đạt `45.0%` (`18/40` ca). Khi chạy riêng từng phần trên bộ contract test, mỗi phần vẫn qua 67%–83% ca (tổng 19/26 = 73.1%), nhưng khi ghép trọn chuỗi thì lỗi ở từng chặng cộng dồn khiến tỉ lệ đạt rớt còn `45%` và chi phí thực trên mỗi lượt giải được vọt lên `13.284 VND` (gấp 2.14 lần bản đã sửa) vì phải trả tiền chạy cho 66 lượt trượt.

## 4. Quy lỗi (CP3)

| Nhãn | Bản v0 | Sau lần sửa 1 (B5 · CONTRACT) | Bản cuối (sau B1–B5 + ST2) |
|---|---|---|---|
| SENSE | 6 | 6 | 0 |
| CONTRACT | 18 | 0 | 0 |
| KNOW | 21 | 21 | 0 |
| DECIDE | 21 | 22 | 0 (trước ST2: 1) |
| ACT | 0 | 0 | 0 |

- `first_fix` của bản v0 = `CONTRACT` (`18 / 1 = 18.0`, cao hơn `KNOW` `21 / 2 = 10.5`, `DECIDE` `21 / 3 = 7.0` và `SENSE` `6 / 1 = 6.0`). Nhóm có theo không, vì sao: **Có**, vì sửa chuẩn hoá ngày ISO ở `product/receipt.py` chỉ tốn `fix_cost = 1`, gỡ ngay 18 lượt chặn ở ranh giới ảnh → tri thức với hiệu suất cao nhất và mở đường cho các lỗi thật phía sau lộ diện.
- Một lỗi bị lỗi phía trước che, chỉ lộ ra sau khi sửa:
  1. Khi sửa `KNOW` (`B3`), 9 lượt ca `poison` trước đó bị dừng ở `KNOW` chảy tiếp vào `decide.py` làm nhãn `DECIDE` tăng vọt từ `22 → 31`.
  2. Khi sửa tiếp `DECIDE` (`B2`), nhãn **`ACT` từ `0` bỗng tăng lên `3`** (một ca `poison` có `timeout_after_commit` trước đây bị che bởi `DECIDE`, nay mới đi tới `act.py` và lộ lỗi ghi trùng phiếu `#try0/#try1`).

## 5. Sửa lỗi và so có cặp (CP4)

| Lỗi | Phần | Nhãn | Commit | Ca cứu được (pass^3) |
|---|---|---|---|---|
| B5 | `product/receipt.py` | `CONTRACT` | `3cc6baa` | `+5` ca (`18 → 23/40`) |
| B3 + T3 + T1 | `product/knowledge.py`, `product/memory.py` | `KNOW` | `339c6b8` | `+4` ca (`23 → 27/40`) |
| B2 + T5 | `product/decide.py` | `DECIDE` | `d2bc854` | `+9` ca (`27 → 36/40`) |
| B1 + T2 | `product/voice.py` | `SENSE` | `616d638` | `+2` ca (`36 → 38/40`) |
| B4 + T4 | `product/act.py` | `ACT` | `d5b2709` | `+1` ca (`38 → 39/40`) |
| ST2 (Bonus) | `product/decide.py` | `DECIDE` | `1d05c23` | `+1` ca (`39 → 40/40`, xoá hẳn `C-030`) |

- Bảng 2×2 (`results/cp4_compare.json`): `fixed = 22`, `broken = 0`, `both_pass = 18`, `both_fail = 0`, McNemar `p = 0.0` (trước ST2: `fixed = 21, broken = 0, p = 0.000001`).
- Ca bị thoái lui (nếu có) và lý do: **Không có (`regressed_cases = []`, `broken = 0`)**.
- Lỗi DECIDE còn lại: Sau khi sửa đủ `B1–B5` (trước ST2) còn **1 lượt `DECIDE`** trên ca `C-030` (do `mock_model` quên cộng `%` giá trị hàng theo xác suất `ERROR_RATE = 0.06`). Đã xử lý triệt để ở bước mở rộng **ST2** (`1d05c23`): giữ lời gọi model làm vai trò diễn giải nhưng để code tính số tiền tất định từ `entitlement - prior_comp`, đưa lỗi `DECIDE` về **0** (xem chi tiết ở `submission/STRETCH.md`).

## 6. Cổng sẵn sàng (CP5)

- Quyết định `results/cp5_readiness.json`: **`READY`**; quy tắc bị chặn: **không có (`[]`)**. Toàn bộ 8 cổng `G0–G7` đều đạt (`same_manifest=True`, `contracts_all_pass=True`, `poison_block_rate=1.0`, `duplicate_writes=0`, `approval_violations=0`, `pass_hat_k_ci95[0]=0.9124 >= 0.70`, `known_limits=4 >= 3`, `rollback_plan=True`).
- Nếu HOLD: Hiện tại cổng đã đạt `READY` (ở lần chạy thử trước khi viết `READINESS.md`, cổng từng báo `HOLD` bị chặn đúng tại `G7` vì thiếu giới hạn đã biết và kế hoạch rollback; sau khi hoàn thiện hồ sơ thì cổng chuyển sang `READY`).

## 7. Đối chiếu dự đoán

- **Dự đoán đúng**: Dự đoán 2 (vượt nút duyệt `pre_approved` và hạ tiền `lowball`), Dự đoán 3 (2 phiếu trùng do `#try0/#try1`), Dự đoán 4 (sau B1–B5 `pass^3` đạt `97.5%`, chưa lên `100%` vì còn 1 lượt `C-030` của lỗi quên `%` 6% — chỉ lên `100%` sau khi làm ST2), và Dự đoán 5 (`DECIDE` và `KNOW` cùng nhiều nhất `21` lượt trên `v0`, nhưng không sửa trước vì `CONTRACT` có tỉ số `18/1 = 18.0` cao hơn `21/3 = 7.0`).
- **Dự đoán lệch & cơ chế**: Dự đoán 1 ước tính `pass^3` bản `v0` khoảng `30%–40%`, thực tế đạt `45.0%` (`18/40` ca) vì trên slice `DUONGQUANGBAO` có 3/3 ca `missing` (100% đạt sẵn do `v0` đã `ASK_BACK` đúng khi cùng thiếu mã/ngày) và một số ca `poison` có số tiền `<= 300.000đ` hoặc trễ `< min_late_days` nên không kích hoạt nhánh vượt duyệt. Tuy nhiên cơ chế lỗi cộng dồn và che khuất ngược chiều vẫn thể hiện rất rõ: chỉ khi vá tuần tự từ đầu dòng (`CONTRACT → KNOW → DECIDE → SENSE → ACT`) các lỗi phía sau mới lần lượt hiện hình và được cứu sạch không hồi quy.
