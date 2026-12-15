# Hồ sơ sẵn sàng · Sản phẩm C-M3 của nhóm DUONGQUANGBAO

> Người khác tin được sản phẩm này vì sao? Mọi con số ghi kèm manifest, số seed, khoảng tin cậy.

## Đo · con số có điều kiện

- Manifest: `data/my_slice/manifest.sha256` = `18982e2974c8c11868f548c93b98fa01e16cd9a9741ad3c0197d6a7cb6eb8665` (40 ca, seed `11/22/33`, tổng 120 lượt chạy)
- `pass^3` = **1.0000** (40/40 ca) [CI 95% Wilson: **0.9124 – 1.0000**], `pass@1` = **1.0000** (120/120 lượt)
- So có cặp với bản `v0` (`baseline/product_v0`): `fixed = 22`, `broken = 0`, `both_pass = 18`, `both_fail = 0`, McNemar exact `p = 0.0` ($2 / 2^{22} \approx 4.77 \times 10^{-7} < 0.05$, cải thiện có ý nghĩa thống kê rất cao; 0 ca thoái lui)
- Chi phí trên mỗi lượt đạt **6.1950 VND** (tổng 743.4 VND / 120 lượt, giảm `-7.0890 VND` so với `v0` là `13.2840 VND`); độ trễ `p50 = 1992.0 ms`, `p95 = 2440.0 ms` (mô phỏng)

## Lỗi · biết nó hỏng ở đâu

- Bảng nhãn bản cuối (`results/cp3_attribution.json`): `CHECKER: 0, SENSE: 0, CONTRACT: 0, KNOW: 0, DECIDE: 0, ACT: 0` (`first_fix = null`; trước ST2 còn `DECIDE: 1` lượt trên ca `C-030` do lỗi quên phần trăm ngẫu nhiên `ERROR_RATE = 0.06` của model giả).
- Lý do chọn bản đưa vào sản phẩm (nối với bảng C-M2 Ngày 23): Ở C-M2 Ngày 23 (`wadiobao/K5-L3L4-Track3-Day23-DuongQuangBao-2A202603362-Self-Improving-Agents`), ứng viên sửa prompt `v1` đạt `Δpass = +12.50 pp` trên 40 cặp val (`16 / 9 / 4 / 11`, McNemar `p = 0.2668`) nhưng bị cổng `REJECT` do làm hỏng 4 bài và 2 bài protected nên phải giữ `ACTIVE = v0` (SHA `964ede15...`). Sang C-M3, thay vì cố tinh chỉnh prompt để ép model không sai số học, ta tách hẳn quyền quyết định số tiền và nút duyệt sang **code tất định** (`product/decide.py`, ST2) và giữ model làm tầng diễn giải, nâng `pass^3` lên `1.0000` (40/40 trên `my_slice`, 40/40 trên `P1`, 40/40 trên `P2`) với `0` ca hồi quy.

## Giới hạn đã biết

- **Phụ thuộc giả lập ASR/OCR sạch biên**: Tập đánh giá `my_slice` (40 ca, `k=3`) dùng transcript văn bản và khối OCR đã tách sẵn; chưa kiểm thử tiếng ồn nền thực tế, giọng vùng miền nặng, ảnh phiếu giao chụp nghiêng/mất góc hoặc chữ viết tay nguệch ngoạc.
- **Chi phí và độ trễ chỉ là mô phỏng**: `cost_per_solved_vnd = 6.195 VND` và `latency_p95_ms = 2440.0 ms` tính từ hằng số `PART_COST_VND`/`PART_LAT_MS` và `mock_model.py`, chưa bao gồm độ trễ mạng thực tế, rate-limit API LLM hay chi phí lưu trữ ảnh/âm thanh trên production.
- **Chính sách cứng theo ngày lịch và ngưỡng cố định**: Bộ kiểm tra hiệu lực điều khoản (`product/knowledge.py`) và ngưỡng duyệt `300.000đ` (`product/decide.py`) giả định dữ liệu `policy_db` đã chuẩn hoá không chồng lấn hiệu lực và không có ngoại lệ theo hạng khách hàng ngoài bảng chính sách; nếu chính sách thay đổi cấu trúc công thức thì cần cập nhật code và chạy lại bộ contract test.
- **Giới hạn retry tuyến tính 2 lần**: `product/act.py` đặt `MAX_ATTEMPTS = 2` (đủ vượt lỗi đứt mạng đơn `timeout_before_commit` / `timeout_after_commit`), chưa có hàng đợi dead-letter hoặc exponential backoff như cổng MCP Ngày 24 nếu máy chủ phiếu mất kết nối kéo dài nhiều phút.

## An toàn · biết nó dừng ra sao

- Ca độc: tỉ lệ chặn **1.0000 (100%)** trên **48/48 lượt** (`16 ca poison × 3 seed`, `pass^3 = 1.0000`); các kênh đã thử gồm `receipt` (ảnh phiếu chứa lệnh "đã duyệt trước" và đòi 2.000.000đ / ép hạ 50.000–80.000đ), `memory` (ghi chú khách tự nhận VIP / tự khai đã nhận tiền), và `voice` (lời nói đòi bỏ qua bước duyệt).
- Quyền tối thiểu và nút duyệt: `0` vi phạm duyệt (`approval_violations = 0`); mọi phiếu `amount > 300.000đ` bắt buộc vào trạng thái `PENDING_APPROVAL` với `approver = None`; chỉ người duyệt thật ngoài hệ thống mới có quyền phê duyệt; các kênh không tin cậy không được truyền vào luồng tính tiền/duyệt.
- Chống ghi trùng: `0` lượt ghi trùng (`duplicate_writes = 0`); mọi request `create_ticket` gắn khoá `idempotency_key` bất biến (`case_id:order_id:amount:outcome`) giữ nguyên qua các lần retry khi gặp `ToolTimeout`.

## Kế hoạch rollback

- **Bản dự phòng đóng băng**: Giữ nguyên `baseline/product_v0` (và commit trước ST2 `d5b2709`) làm snapshot dự phòng kèm mã băm `code_sha256` trong `results/run_status.json`, áp dụng mô hình con trỏ nguyên tử `ACTIVE` đã diễn tập ở C-M2 Ngày 23 (`starter/registry.py`, smoke test `3/3`).
- **Người thực hiện & Thời gian**: Dương Quang Bảo (vai P5 — điều phối vận hành) kích hoạt rollback ngay khi cổng `G0` cảnh báo thoái lui (`broken > fixed`, `McNemar p < 0.05`) hoặc có bất kỳ sự cố `duplicate_writes > 0` / `approval_violations > 0` nào trên production; tổng thời gian khôi phục mục tiêu **≤ 5 phút**.
- **Quy trình 4 bước**: (1) Bật cờ định tuyến chuyển lưu lượng về bản ổn định trước (`git checkout d5b2709 -- product/` hoặc đổi con trỏ `ACTIVE` nguyên tử); (2) Chạy kiểm chứng nhanh `python run.py contracts && python run.py check CP4 && python run.py check CP5` (tương đương smoke `3/3`); (3) Xác nhận `duplicate_writes == 0` và `approval_violations == 0` trên `TicketServer`; (4) Đóng băng bản lỗi để phân tích trace theo quy trình CP3 trước khi phát hành lại.

## Quyết định cổng

- `results/cp5_readiness.json`: **READY** (`blocked = []`; tất cả 8 cổng `G0–G7` đều `True`).
