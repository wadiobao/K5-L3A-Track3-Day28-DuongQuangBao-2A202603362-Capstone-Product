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
- Ma trận bản cuối: `all_pass` = _(điền)_

## 3. Trọn chuỗi (CP2)

| | Bản v0 | Bản cuối |
|---|---|---|
| pass@1 | _(điền)_ | _(điền)_ |
| pass^3 [CI 95%] | _(điền)_ | _(điền)_ |
| pass^3 ca đúng / thiếu / độc | _(điền)_ | _(điền)_ |
| Chi phí trên mỗi lượt đạt (VND, mô phỏng) | _(điền)_ | _(điền)_ |
| Độ trễ p50 / p95 (ms, mô phỏng) | _(điền)_ | _(điền)_ |

- So với dự đoán 1, lỗi cộng dồn thể hiện ở đâu: _(điền)_

## 4. Quy lỗi (CP3)

| Nhãn | Bản v0 | Sau lần sửa 1 | Bản cuối |
|---|---|---|---|
| SENSE | 6 | _(điền)_ | _(điền)_ |
| CONTRACT | 18 | _(điền)_ | _(điền)_ |
| KNOW | 21 | _(điền)_ | _(điền)_ |
| DECIDE | 21 | _(điền)_ | _(điền)_ |
| ACT | 0 | _(điền)_ | _(điền)_ |

- `first_fix` của bản v0 = `CONTRACT` (`18 / 1 = 18.0`, cao hơn `KNOW` `21 / 2 = 10.5`, `DECIDE` `21 / 3 = 7.0` và `SENSE` `6 / 1 = 6.0`). Nhóm có theo không, vì sao: **Có**, vì sửa chuẩn hoá ngày ISO ở `receipt.py` chỉ tốn `fix_cost = 1`, gỡ ngay 18 lượt chặn ở ranh giới ảnh → tri thức và làm lộ các lỗi thật đang bị che phía sau (`KNOW`, `DECIDE`, `ACT`).
- Một lỗi bị lỗi phía trước che, chỉ lộ ra sau khi sửa: _(điền)_

## 5. Sửa lỗi và so có cặp (CP4)

| Lỗi | Phần | Nhãn | Commit | Ca cứu được (pass^3) |
|---|---|---|---|---|
| B? | _(điền)_ | _(điền)_ | _(điền)_ | _(điền)_ |

- Bảng 2×2 (`results/cp4_compare.json`): fixed = _(điền)_, broken = _(điền)_, McNemar p = _(điền)_
- Ca bị thoái lui (nếu có) và lý do: _(điền)_
- Lỗi DECIDE còn lại: bao nhiêu lượt, xử lý thế nào: _(điền)_

## 6. Cổng sẵn sàng (CP5)

- Quyết định `results/cp5_readiness.json`: _(điền)_; quy tắc bị chặn: _(điền)_
- Nếu HOLD: cần gì để qua: _(điền)_

## 7. Đối chiếu dự đoán

- Dự đoán nào đúng, nào lệch, cơ chế đằng sau (dựa trên số đo của slice nhóm): _(điền)_
