# Bảng kiểm luận văn theo hướng dẫn BM Toán

Mỗi yêu cầu của [hướng dẫn LVTN 2026-27](THESIS_GUIDE.md) một dòng: hạn, trạng thái, bằng chứng. Web `/guide` đọc bảng dưới để vẽ timeline và danh sách kiểm. Giữ đúng 5 cột; cột Hạn ghi `YYYY-MM-DD`, khoảng `YYYY-MM-DD → YYYY-MM-DD` hoặc `—`. Trạng thái: ✅ xong · 🔧 đang làm · ⏸️ chờ người dùng xác nhận · ⛔ bị chặn / rủi ro · `chưa`.

## Mốc của khoa

| Việc | Nhóm | Hạn | Trạng thái | Bằng chứng / ghi chú |
|---|---|---|---|---|
| Đủ 118 tín chỉ để làm LVTN | Điều kiện | — | ✅ | người dùng tự kiểm trên cổng đào tạo; người dùng xác nhận 2026-11-03; QĐ 1515/QĐ-ĐHQT ngày 2026-12-09 công nhận đủ điều kiện (số 6 trong danh sách) |
| Buổi hướng dẫn online (GV Nguyễn Minh Quân) | Mốc khoa | 2026-09-27 | ✅ | người dùng xác nhận 2026-11-03 |
| Tên đề tài trên Google Sheet khớp từng chữ với form đã ký | Mốc khoa | 2026-10-09 | ✅ | kiểm lại 2026-12-14 trên bản sheet sửa 20/11: tên và GVHD (Trần Vũ Khanh) vẫn khớp `Thesis.tex`; tên trong proposal: "LLM-Guided, Dimension-Constrained Monte Carlo Tree Search for Formulaic Alpha Discovery in VN30F Index Futures"; so với tab "Đăng kí đề tài HK1 26-27"; người dùng xác nhận 2026-11-03; kiểm 2026-12-22: tên và GVHD trong QĐ 1515/QĐ-ĐHQT cũng khớp `Thesis.tex` |
| Có email, SĐT trong tab "Thông tin liên hệ" của sheet đăng ký | Điều kiện | — | ⏸️ | kiểm 2026-12-14: tab có 10 SV, chưa có dòng MAMAIU22123; người dùng hỏi BM Toán có cần điền không |
| Email form xác nhận đề tài có chữ ký điện tử GVHD, cc GVHD | Mốc khoa | 2026-10-09 | ✅ | người dùng xác nhận 2026-11-03 |
| Proposal có chữ ký điện tử SV và GVHD | Mốc khoa | 2026-10-09 | ✅ | `proposal/thesis_proposal/Thesis_Proposal_NguyeenXTrungAnh_MAMAIU22123.pdf` |
| Gửi proposal qua ma@hcmiu.edu.vn, cc GVHD | Mốc khoa | 2026-10-09 | ✅ | người dùng xác nhận 2026-11-03 |
| BM duyệt proposal (không nhận góp ý sau 14/10 = được duyệt) | Mốc khoa | 2026-10-14 | ✅ | người dùng xác nhận 2026-11-03 |
| Thực hiện luận văn (14 tuần) | Mốc khoa | 2026-10-14 → 2027-01-20 | 🔧 | bản nháp đủ chương 2026-11-03 |
| Nộp file thesis có chữ ký điện tử SV và GVHD qua ma@hcmiu.edu.vn | Mốc khoa | 2027-01-20 | chưa | slide 2026 ghi "01 file"; nộp bản không DSR (`thesis/Thesis_noDSR.pdf`) |
| Nộp 03 bản giấy | Mốc khoa | 2027-02-14 | chưa | file kế hoạch sửa 2026-12-18 ghi "03 bản giấy trước 15/02/2027"; 14/02 là Chủ nhật sau Tết, nên nộp trước Tết; nơi nộp và kiểu bìa chưa rõ, hỏi BM Toán |
| Bảo vệ luận văn (thuyết trình ≤ 15 phút) | Mốc khoa | 2027-02-17 → 2027-02-23 | chưa | |
| Nộp bản cứng bìa mạ vàng và cam kết cho thư viện | Mốc khoa | 2027-03-14 | chưa | slide 2026: một bản cuối có chữ ký, bìa cứng màu xanh chữ mạ vàng, kèm một file thesis cho thư viện IU; mẫu "Format Gold version", "Thesis Submission Commitment" |

## Nghiên cứu

| Việc | Nhóm | Hạn | Trạng thái | Bằng chứng / ghi chú |
|---|---|---|---|---|
| Bài cài tín hiệu cửa sổ 1 (hệ thống sinh một lần) | Nghiên cứu | 2026-10-30 | ✅ | [RESULTS](RESULTS.md) |
| Bài cài tín hiệu RQ1 (360 ô) | Nghiên cứu | 2026-11-02 | ✅ | `results/planted_rq1/` |
| Bài cài tín hiệu RQ1: chạy bổ sung 40 seed mới (240 lượt) | Nghiên cứu | 2026-12-23 | ✅ | [RESULTS](RESULTS.md#bài-cài-tín-hiệu-rq1-chạy-bổ-sung-40-seed-mới-a1-a2) |
| Placebo walk-forward (19 bộ) | Nghiên cứu | 2026-11-02 | ✅ | `results/walkforward/llm_mcts/` |
| Đóng băng cấu hình, chạy thật một lần | Nghiên cứu | 2026-11-02 | ✅ | `results/walkforward/frozen.json`, commit `bfe7faf` |
| DSR (phụ) | Nghiên cứu | 2026-11-03 | ✅ | `results/walkforward/dsr.csv` |
| Bản nháp luận văn đủ chương | Nghiên cứu | 2026-11-03 | ✅ | `thesis/Thesis.pdf`, `thesis/Thesis_noDSR.pdf` |

## Nội dung luận văn

| Việc | Nhóm | Hạn | Trạng thái | Bằng chứng / ghi chú |
|---|---|---|---|---|
| Viết bằng LaTeX theo mẫu `Sample_Thesis_Tex_format_2026` | Nội dung | — | ✅ | `thesis/Thesis.tex` |
| Abstract một trang | Nội dung | — | ✅ | trang 3 của PDF |
| Acknowledgement một trang | Nội dung | — | ✅ | mới 2 câu; người dùng viết thêm nếu muốn |
| Introduction: bối cảnh, vấn đề, mục đích, kết quả kỳ vọng, cấu trúc luận văn | Nội dung | — | ✅ | chương 1 (6 trang), có mục Research Objectives, Expected Findings (lấy từ proposal), Thesis Structure; bản nháp Codex 2026-12-14, người dùng viết lại; [so với bài 90 điểm](log/2026-12_PEER_THESIS_COMPARISON.md) |
| Literature review là chương riêng, nêu gap dẫn tới đề tài | Nội dung | — | ✅ | chương 2, 16 trang (2026-12-14), 7 mục, có mục Limitations of Existing Studies, trích đủ 31 tài liệu; trước đó 3 trang so với 13 ở bài 90 điểm ([so với bài 90 điểm](log/2026-12_PEER_THESIS_COMPARISON.md)) |
| Nền tảng toán / background | Nội dung | — | ✅ | chương 3 Mathematical Background (2026-12-14): 31 trang, 99 phương trình đánh số (bản không DSR 94), định nghĩa → công thức → ví dụ số; công thức theo code (Claude soát backtest, khuôn, UCT, Sharpe, Fisher, Wilson, Holm, bootstrap, PSR/DSR) |
| Methodology | Nội dung | — | ✅ | chương 4 |
| Results: dữ liệu, cách vận hành model, kết quả, quan sát | Nội dung | — | ✅ | chương 4 (dữ liệu, vận hành), chương 5 (11 trang, 8 bảng, 6 hình; có lần chạy bổ sung 40 seed mới, 2026-12-23) |
| Discussion and conclusion, có hạn chế | Nội dung | — | ✅ | chương 6–7 |
| Ý nghĩa, tác động, khả năng ứng dụng (tiêu chí chấm 6, 10 điểm) | Nội dung | — | ✅ | 2026-12-14: mục 6.4 Implications (người làm thực tế, người nghiên cứu, thị trường phái sinh VN, đa dạng hoá là giả thuyết) và mục 7.3; trước đó chưa có; [so với bài 90 điểm](log/2026-12_PEER_THESIS_COMPARISON.md) |
| References chỉ gồm tài liệu có trích dẫn | Nội dung | — | ✅ | kiểm 2026-11-03: 0 mục thừa, 0 mục thiếu |
| Appendix có mã QR dẫn tới code | Nội dung | — | ✅ | phụ lục A; QR trỏ repo GitHub công khai, xem dòng "Repo công khai khớp bản nộp" |
| Ngày trên bìa đúng tháng nộp | Nội dung | 2027-01-20 | ✅ | "January 2027" (`\thesisdate`), sửa 2026-12-14 |
| Chọn một bản nộp: có hay không có DSR | Nội dung | 2027-01-20 | ✅ | người dùng chốt 2026-12-22: nộp bản không DSR, `thesis/Thesis_noDSR.pdf` (103 trang) |

## Trước khi nộp

Hạn ở mục này và mục Bảo vệ là đề xuất của Claude (2026-11-03), người dùng chưa chốt; hạn của khoa nằm ở mục đầu.

| Việc | Nhóm | Hạn | Trạng thái | Bằng chứng / ghi chú |
|---|---|---|---|---|
| Người dùng đọc lại, viết lại bằng lời của mình | Trước khi nộp | 2026-12-15 | chưa | bản nháp do Claude soạn |
| GVHD đọc và góp ý bản thảo | Trước khi nộp | 2026-12-31 | chưa | báo thầy: RQ đổi so với proposal (chương 4, mục 4.9) |
| Kiểm chính tả tiếng Anh (Grammarly) | Trước khi nộp | 2027-01-10 | chưa | |
| Turnitin: trùng lặp < 20 % (BM khuyến nghị ≤ 15 %) | Trước khi nộp | 2027-01-15 | chưa | |
| Turnitin: AI writing < 20 % (BM khuyến nghị ≤ 15 %) | Trước khi nộp | 2027-01-15 | ⛔ | rủi ro cao: văn bản hiện do AI soạn; phải tự viết lại trước khi kiểm |
| Chữ ký điện tử SV và GVHD trên bản nộp | Trước khi nộp | 2027-01-20 | chưa | |
| Repo công khai khớp bản nộp (QR phụ lục A) | Trước khi nộp | 2027-01-20 | 🔧 | 2026-12-14: đã push bằng tài khoản NguyenTrungAnh-ultra (đăng nhập mã thiết bị), `origin/main` = `06a4194`; 2026-12-22 thêm bộ blueprint đóng băng `20261031_rq1` (giữ nguyên byte, SHA-256 khớp `frozen.json`), 2026-12-23 đã push lên nhánh, PR số 4 chờ merge; push lại lần cuối trước khi nộp |
| Slide bảo vệ (mẫu slide LaTeX của khoa) | Bảo vệ | 2027-02-10 | 🔧 | bản nháp 2026-12-22: `thesis/Slides.pdf` (13 trang chính, 9 trang dự phòng), lời nói ở `Slides_notes.pdf` (≈ 13 phút 40 giây); người dùng chưa đọc, cần viết lại lời nói bằng lời của mình |
| Tập thuyết trình ≤ 15 phút và trả lời câu hỏi | Bảo vệ | 2027-02-16 | chưa | tiêu chí 7: 15 điểm |
