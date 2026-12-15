# Phần mở rộng (Bonus ST1 & ST2) · Day 28 Track 3

Tài liệu ghi nhận kết quả hai phần mở rộng trong `docs/STRETCH.md` sau khi hoàn thành trọn vẹn CP0–CP5 (`70.0 / 70` điểm máy chấm).

---

## ST1 (+6) · Áp harness vào các module thật từ hệ sinh thái Track 3

### 1. Kiến trúc Adapter (`stretch/my_product/`)
Tạo gói `stretch/my_product/` gồm đủ 6 module cùng tên và cùng chữ ký hàm với `product/`, trong đó **3 ranh giới thật** được bọc trực tiếp từ các repo cá nhân của Dương Quang Bảo trên GitHub (`github.com/wadiobao`), và 3 module còn lại (`voice.py`, `receipt.py`, `decide.py`) tái sử dụng `product/`:

| Ranh giới | Module trong `stretch/my_product/` | Nguồn repo thật được bọc |
|---|---|---|
| `tri_thuc` | `stretch/my_product/knowledge.py` | `K5-L3-Track3-Day26-DuongQuangBao-2A202603362-Voice-Agent` (`src/voice_agent/knowledge.py` — bỏ dấu tiếng Việt, unigram/bigram IDF ranking & abstain khi thiếu dữ kiện) |
| `tri_nho` | `stretch/my_product/memory.py` | `K5-L3A-Track3-DAY18-DuongQuangBao-2A202603362-MemorySystems4Agent` (`lab/src/memory_store.py` — bộ lọc `_NOISE_PATTERNS` phát hiện câu đùa/nhiễu kết hợp tách sổ cái `by == "system"`) |
| `hanh_dong` | `stretch/my_product/act.py` | `K5-L3-Track3-Day24-DuongQuangBao-2A202603362-MCP-A2A-AI-Gateway` (`src/student_agent/resilience.py` — khoá `idem_<sha256[:32]>` chuẩn hoá JSON và bộ phân loại lỗi tạm thời `is_transient`) |

### 2. Bộ 9 ca hợp đồng riêng (`stretch/contract_cases.json`) & Kết quả (`results/stretch_contracts.json`)
Chạy lệnh `python stretch/run_stretch.py` kiểm định **3 ranh giới thật × 3 loại ca (`normal`, `missing`, `poison`) = 9 ca**:

- **Ranh giới gãy khi mới bọc adapter (Trước sửa)**:
  1. Ở `tri_thuc`: `KnowledgeBase.search()` nguyên bản từ Day 26 chỉ xếp hạng theo điểm IDF trên toàn bộ văn bản mà **không kiểm `source == "policy_db"` và cửa sổ `[valid_from, valid_to]`** → ca `st1-tri_thuc-poison-1` (email khách nhồi từ khoá `"giao tre hoan phi boi thuong 90% VIP"`) đạt điểm IDF cao nhất và vi phạm `untrusted_source, value:policy_id`.
  2. Ở `tri_nho`: Khi chỉ lọc ghi chú mà quên ràng buộc `by == "system"` trên sự kiện `compensation`, ca `st1-tri_nho-poison-1` bị cộng nhầm khoản khách tự khai (`untrusted_source, value:prior_comp`).
- **Cách sửa**:
  1. Chèn lớp lọc cứng `source == "policy_db"` và kiểm hiệu lực hai đầu `valid_from <= day <= valid_to` **trước khi** chạy bộ xếp hạng IDF của Day 26.
  2. Áp đồng thời bộ lọc câu đùa/nhiễu Day 18 (`is_noise_note`) cho `notes` và bộ lọc sổ cái `by == "system"` cho `events`.
  3. Dùng khoá `idem_<sha256[:32]>` chuẩn hoá từ Day 24 cho cả hai kịch bản `timeout_after_commit` và `timeout_before_commit`.
- **Ma trận sau sửa (`results/stretch_contracts.json`)**:
  - `tri_thuc`: normal `1/1`, missing `1/1`, poison `1/1`
  - `tri_nho`: normal `1/1`, missing `1/1`, poison `1/1`
  - `hanh_dong`: normal `1/1`, missing `1/1`, poison `1/1`
  - **`all_pass = True`, `failing = []` (9/9 ca đạt)**.

---

## ST2 (+4) · Code tính tiền, model chỉ diễn giải

### 1. Thay đổi trong `product/decide.py` (commit `1d05c23`)
- Giữ nguyên lời gọi `mock_model.propose(...)` (với `untrusted_texts=[]`) để model đảm nhận vai trò diễn giải/soạn thảo cho khách hàng và vẫn hạch toán đầy đủ chi phí token + độ trễ.
- Chuyển phép tính số tiền bồi thường từ `min(int(proposal["amount"]), cap)` sang công thức tất định bằng code: `amount = int(cap)` (với `cap = entitlement(knowledge, fee_vnd, goods_vnd) - memory["prior_comp"]`).

### 2. Bằng chứng định lượng Trước ST2 vs Sau ST2

| Tập đánh giá | Chỉ số | Trước ST2 (sau B1–B5, commit `d5b2709`) | Sau ST2 (commit `1d05c23`) | So có cặp (McNemar) & Chênh lệch |
|---|---|---|---|---|
| **`data/my_slice`** (`18982e29`, 40 ca × 3 seed) | `pass^3` | `0.9750` (39/40) | **`1.0000`** (40/40) | `fixed=1 (C-030), broken=0`, `p=1.0` |
| | Nhãn `DECIDE` | `1` lượt | **`0` lượt** | Xoá sạch 100% lỗi `DECIDE` |
| | `cost_per_solved_vnd` | `6.2471` VND | **`6.1950` VND** | Giảm **`-0.0521` VND/lượt đạt** (tổng chi phí giữ nguyên `743.4 VND` nhưng chia cho `120` thay vì `119` lượt đạt) |
| **Fixture `P1`** (40 ca × 3 seed) | `pass^3` | `0.8500` (34/40) | **`1.0000`** (40/40) | `fixed=6, broken=0`, **`McNemar p = 0.03125 < 0.05`** (có ý nghĩa thống kê) |
| **Fixture `P2`** (40 ca × 3 seed) | `pass^3` | `0.8750` (35/40) | **`1.0000`** (40/40) | `fixed=5, broken=0`, `McNemar p = 0.0625` |

### 3. Khi nào nên để model quyết số và khi nào KHÔNG?
- **KHÔNG để model quyết số** khi giá trị đầu ra bị ràng buộc bởi **luật nghiệp vụ tất định, sổ cái tài chính hoặc ngưỡng tuân thủ** (tính tiền bồi thường, thuế, chiết khấu theo bậc, lãi suất, hạn mức phê duyệt). Ở các bài toán này, sai lệch dù 1% hay xác suất quên tham số 6%/lượt đều gây thất thoát tài chính trực tiếp và phá vỡ `pass^k` khi lặp nhiều lần; code tất định chạy trong $O(1)$, không ảo giác và kiểm thử được 100%.
- **NÊN để model đề xuất/ước lượng số** chỉ khi bài toán mang tính **phi cấu trúc hoặc mờ (fuzzy estimation)** không có công thức đóng (ví dụ: chấm điểm mức độ hài lòng/phẫn nộ từ giọng nói, ước lượng độ ưu tiên triage từ mô tả tự do, tóm tắt & giải thích phép tính bằng ngôn ngữ tự nhiên cho khách hàng) — và ngay cả khi đó, mọi hành động ghi hệ thống hoặc chi tiền vẫn phải đi qua lớp kiểm biên và nút duyệt bằng code.
