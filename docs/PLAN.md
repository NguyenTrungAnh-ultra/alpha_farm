# Kế hoạch

Mỗi việc một dòng: là gì · trạng thái · tới đâu · tệp chi tiết. Quyết định ở [DECISIONS](DECISIONS.md), số đo ở [RESULTS](RESULTS.md), quá trình ở [log/](log/).
Khung nghiên cứu: `proposal/thesis_proposal/Thesis_Proposal.pdf` (chương 2.3 phương pháp, chương 4.2 lịch 6 tháng). Luận văn có hai câu hỏi: RQ1 vai trò của LLM, RQ2 bằng chứng tìm thấy (placebo + bài cài tín hiệu).

## Việc

| # | Việc | Trạng thái | Tới đâu | Chi tiết |
|---|---|---|---|---|
| 1 | Proposal luận văn | ✅ | 26 trang, mẫu IU, có chữ ký | `proposal/` |
| 2 | Lõi: backtest, toán tử `ts_*`, giả lập HMM | ✅ | kiểm trên dữ liệu thật | [ARCH](design/ARCH.md) |
| 3 | Nối pipeline `ts_*`, tách dữ liệu khỏi engine, quy đổi theo năm | ✅ 2026-10-28 | `main.py mcts` thật chưa chạy (cần `--retrain-hmm` một lần) | [ARCH](design/ARCH.md) |
| 4 | Bộ 20 blueprint đóng băng | ✅ 2026-10-29 | `results/blueprint_sets/20261029_212813/` | [WALK_FORWARD](design/WALK_FORWARD.md#bộ-blueprint), [RESULTS](RESULTS.md#bộ-blueprint) |
| 5 | Bài cài tín hiệu ở cách chia cửa sổ 1 (hệ thống sinh một lần) | ✅ 2026-10-30 | 10 seed mỗi mức; ngưỡng phát hiện IC 0.1 (p = 0.005); so vị thế đủ 30 lượt | [PLANTED_SIGNAL](design/PLANTED_SIGNAL.md), [RESULTS](RESULTS.md#bài-cài-tín-hiệu-hệ-thống-sinh-một-lần-bộ-blueprint-cũ) |
| 6 | Tăng tốc lượt chấm MCTS | ✅ 2026-10-30 | hai lượt: backtest ≈ 2,2×, rồi chỉ số + IC: 17,3 → 9,8 ms; kết quả giống hệt | [RESULTS](RESULTS.md#tốc-độ) |
| 7 | Walk-forward LLM + MCTS | 🔧 | code xong (`main.py walkforward placebo\|freeze\|real\|summary`); placebo đã chạy (việc 8) | [WALK_FORWARD](design/WALK_FORWARD.md) |
| 8 | Placebo walk-forward (RQ2, hệ thống sinh một lần) | ✅ 2026-10-31 | 19 × 7 = 133 lượt, 6 giờ 10 phút; Sharpe placebo 0.11 ± 0.51, lớn nhất 1.02 ⇒ lần thật cần > 1.02 cho p = 0.05 | [WALK_FORWARD](design/WALK_FORWARD.md#placebo) |
| 9 | Vòng phản hồi LLM + cấu hình so sánh (RQ1) + sửa prompt | ✅ 2026-10-31 | phần 1 `2ed3c49`, phần 2 `dee8ed8` (LLM không tìm, mua và giữ, TSMOM, Fisher + Holm, bootstrap Sharpe, đóng băng khoá mọi đầu vào); web RQ1 `07874f2`; 570 test qua | [LLM_FEEDBACK](design/LLM_FEEDBACK.md) |
| 9a | Sinh lại bộ blueprint bằng prompt đã sửa, đóng băng | ✅ 2026-10-31 | `results/blueprint_sets/20261031_rq1/`; 4 A chốt trước (DECISIONS) | [LLM_FEEDBACK](design/LLM_FEEDBACK.md#sửa-prompt) |
| 9b | Đo một lượt có phản hồi (thời gian LLM) | ✅ 2026-10-31 | LLM ≈ 110 s mỗi yêu cầu; cả kế hoạch ≈ 12–20 giờ, dưới ngưỡng dừng 48 giờ ⇒ giữ thiết kế | [LLM_FEEDBACK](design/LLM_FEEDBACK.md#thứ-tự-và-thời-gian-máy) |
| 9c | Bài cài tín hiệu RQ1: 3 cấu hình × 4 A × 3 IC × 10 seed | ✅ | xong 2026-11-02 12:35 (360 ô, `results/planted_rq1/`); kiểm định chính không có ý nghĩa (p Holm ≥ 0.94); số ở [RESULTS](RESULTS.md#bài-cài-tín-hiệu-rq1-hệ-thống-có-phản-hồi-bộ-rq1) | [LLM_FEEDBACK](design/LLM_FEEDBACK.md#bài-cài-tín-hiệu-cho-rq1) |
| 9d | Placebo chạy lại trên hệ thống có phản hồi | ✅ | xong 2026-11-02 14:11 (133 lượt, `results/walkforward/llm_mcts/`): Sharpe trung bình −0.15, lớn nhất 1.04 ⇒ p = 0.05 cần Sharpe thật > 1.04; số ở [RESULTS](RESULTS.md#placebo-walk-forward-hệ-thống-có-phản-hồi-bộ-rq1) | [WALK_FORWARD](design/WALK_FORWARD.md#placebo) |
| 9e | Sửa vòng phản hồi LLM | ✅ | `415227e` + `6719dc9`: ngữ cảnh 32k, chờ 6 giờ, công thức phản hồi bỏ cửa sổ, ghi lý do lỗi, chặn 16.384 token + thử lại 2 lần. Chạy thử lần 2: 0/10 lượt rơi về, 4/10 cần thử lại | [log](log/2026-11_LLM_FEEDBACK.md) |
| 10 | Đóng băng (`results/walkforward/frozen.json`) | ✅ | 2026-11-02, code ở `9d58d63`, commit `bfe7faf`: bộ blueprint `20261031_rq1` (sha `31e8c4c1…`), bộ 100 công thức LLM không tìm `results/formula_sets/20261102_llm_only/` (sinh 17:25 → 18:25), p placebo trên seed 1 | [WALK_FORWARD](design/WALK_FORWARD.md#đóng-băng) |
| 11 | Chạy thật một lần, chuỗi lợi suất ngoài mẫu 2022-07 → 2025-12 | ✅ 2026-11-02 | 6 cấu hình xong 22:12; LLM + MCTS Sharpe seed 1 = 0.68, p placebo = 0.15; mọi CI chênh với cấu hình khác chứa 0; LLM không tìm 1.10 ([RESULTS](RESULTS.md#walk-forward-thật-đóng-băng-bfe7faf)) | [WALK_FORWARD](design/WALK_FORWARD.md) |
| 12 | Đo lại ước thời gian walk-forward sau tăng tốc | 🔧 | placebo đo được 1.612 s/lượt (ước cũ 14 giờ ⇒ thật 6 giờ 10 phút với 10 lượt song song); các phần khác chưa ước lại | [WALK_FORWARD](design/WALK_FORWARD.md#thời-gian-máy) |
| 13 | SPA / DSR | ✅ 2026-11-03 | placebo thay SPA / DSR; DSR phụ cho 18 chuỗi thật: không chuỗi nào ≥ 0.95, LLM không tìm 0.65; bản nộp không có DSR (người dùng chốt 2026-12-22) | [WALK_FORWARD](design/WALK_FORWARD.md#dsr-phụ-tuỳ-chọn) |
| 14 | Web điều khiển và theo dõi | 🔧 | W1, W3b (web luận văn, 2026-10-30; trang placebo và ngưỡng Fisher 2026-10-31) xong; W2, W3–W6 còn. 2026-12-14: `/results/walkforward` (Bảng 4.8, Hình 4.4) đọc kết quả thật, do Codex viết; số khớp RESULTS, 663 test qua | [WEB_DASHBOARD](design/WEB_DASHBOARD.md) |
| 15 | Viết luận văn (bản nháp đủ chương) | 🔧 | 2026-11-03: `docs/thesis/Thesis.pdf` (có DSR) và `Thesis_noDSR.pdf` (**bản nộp**, chốt 2026-12-22); 2026-12-14 nâng theo bài 90 điểm: 7 chương, `Thesis.pdf` 103 trang / `Thesis_noDSR.pdf` 102, ≈ 27.900 chữ (giữ dưới 30.000, trần của báo cáo AI Turnitin) (thêm chương 3 toán 31 trang, 99 phương trình; Literature Review 16 trang; Expected Findings; Implications; Conclusion 6 mục), bản nháp Codex, Claude soát; chương Results 10 trang (7 bảng, 6 hình; người dùng chốt 2026-12-22, bỏ bản 27 trang); còn: chú giải Hình 5.3 và 5.4 đè lên dữ liệu; tiếng Anh, theo mẫu khoa; chờ người dùng đọc, viết lại, thầy duyệt; ngày bìa "January 2027"; ô chữ ký để trống | [thesis/CLAUDE.md](thesis/CLAUDE.md) |
| 16 | Walk-forward bổ sung với `gpt-4.1` ở vòng phản hồi | ⏸️ | 2026-12-13: client `1cb0ba3`, đóng băng `0f3aad6`. Chạy xong 35/35 lượt, $0,430 cho 52 lần gọi, 0 lượt rơi về blueprint cũ; kết quả ở `results/walkforward_gpt41/llm_mcts/`. Chờ người dùng xem kết quả, chưa phân tích, chưa đưa vào luận văn | [DECISIONS](DECISIONS.md) · [log](log/2026-12_GPT41_WALKFORWARD.md) |
| 17 | Sửa luận văn theo review Codex 2026-12-12 | 🔧 | 2026-12-13 đã sửa Thesis.tex (50 trang, tóm tắt vẫn một trang): "không phát hiện được" + CI ±0.6, A2 danh nghĩa (Holm 0.065), tìm nhầm IC 0 ở mốc 10k, lệch nhịp cài tín hiệu, placebo là đối chứng xáo bar, ngân sách lượt chấm và tỉ lệ lỗi, LLM không tìm 844 lượt, ngày đáo hạn, phụ lục `--blueprints`. Còn: kiểm lại số Codex chưa kiểm (IC giao dịch được, độ nhạy đáo hạn p 0.20) rồi mới đưa số vào | [RESULTS](RESULTS.md#soát-lại-sau-review-codex-2026-12-12) |
| 18 | Slide bảo vệ 15 phút | 🔧 | 2026-12-22: bản nháp `docs/thesis/Slides.pdf` (13 trang chính, 9 trang dự phòng) và `Slides_notes.pdf` (kèm lời nói tiếng Anh, ≈ 13 phút 40 giây); chờ người dùng đọc, viết lại lời nói và tập | [thesis/CLAUDE.md](thesis/CLAUDE.md) |
| 19 | Chạy bổ sung bài cài tín hiệu: 40 seed mới cho A1, A2 (RQ1a, RQ2b) | ✅ | 2026-12-23: xong 240/240, 5/120 lượt rơi về bộ ban đầu. LLM + MCTS 19/80 so với MCTS không LLM 4/80 (p = 0.0012); A1, A2 đều tìm lại được ở IC 0.1. MCTS không LLM bỏ khuôn RATIO lỗi: 7/80, LLM + MCTS vẫn hơn 15 điểm % [+3.5, +26.3]. Đã đưa phần 240 lượt vào luận văn (tóm tắt, chương 1, 4–7) và slide 9, 11, 12, dự phòng 2b; phần bỏ khuôn RATIO không đưa vào (người dùng, 2026-12-23) | [RESULTS](RESULTS.md#bài-cài-tín-hiệu-rq1-chạy-bổ-sung-40-seed-mới-a1-a2) · [LLM_FEEDBACK](design/LLM_FEEDBACK.md#chạy-bổ-sung-40-seed-mới-cho-a1-và-a2) |

## Câu chưa ai trả lời

- ⏸️ Gộp alpha: top-5 trọng số đều (proposal) hay thêm tổ hợp tuyến tính kiểu RiskMiner làm cấu hình phụ. Suy đoán của Claude: trọng số đều an toàn hơn vì ít dữ liệu.
- ⏸️ Placebo chính: hoán vị lợi suất (proposal, code đang dùng) hay đổi dấu theo ngày.
- ⏸️ Số seed 5 cho lần chạy thật: Claude đề xuất theo proposal, chưa xác nhận riêng. (K = 19 đang chạy; muốn K = 39 thì chạy thêm bộ 20–39 sau, không phải chạy lại.)
- ⏸️ Ngân sách placebo bằng lần thật nếu thời gian máy cho phép: Claude đề xuất.
- ⏸️ Ghi số lệnh và Sharpe sau phí của A như một dòng mô tả tín hiệu cài trong kết quả bài cài tín hiệu.

## Nợ

- `main.py walkforward summary` in p = 1.0 cho cấu hình không có placebo (nên là NaN); code đang đóng băng nên chưa sửa.
- Lần thật LLM + MCTS trung vị 509 lệnh mỗi cửa sổ, placebo 48: theo review Codex (cross-replay), chênh do danh mục khâu tìm chọn ra (danh mục thật chạy trên placebo vẫn 498 lệnh, danh mục placebo trên dữ liệu thật 44); chưa kiểm lại.
- Ngày đáo hạn lấy "thứ Năm thứ ba có trong dữ liệu" (`_compute_rollover_mask`), không theo lịch sở; sai 4 lần trong đoạn đánh giá; giữ danh mục cũ thì Sharpe 0.680 → 0.675, p 0.15 → 0.20 (Codex). Không sửa engine; ghi vào hạn chế.
- Bài cài tín hiệu cài s_t vào lợi suất t → t+1 nhưng lệnh khớp ở close t+1, nên chiến lược chỉ ăn lợi suất t+1 → t+2: RQ1 đo tìm lại công thức, không đo kiếm lời (đã kiểm code 2026-12-12).
- Viết lại các câu RQ1 sai sau review 2026-11-02 ([log](log/2026-11_LLM_FEEDBACK.md)): "A ngoài vùng" (chỉ đúng về cấu trúc, `sub(?, ?)` điền được A − hằng), "chia đoạn như cửa sổ 1" (thật ra là `Segments()` mặc định), "LLM tới A sớm hơn" (lần đầu chạm đo theo khối 500 vòng); báo tìm lại gần ở ngưỡng 0.7 / 0.8 / 0.9. Áp cho RESULTS, LLM_FEEDBACK, PLANTED_SIGNAL. Chữ trên web: ✅ 2026-12-23.

- `criteria_report` của `main.py planted summary` vẫn in đạt / trượt theo tiêu chí cũ (IC 0.05 ≥ 3/5), trong khi bài này đã đổi sang báo ngưỡng phát hiện.
- ≈ 7% lượt chấm lỗi (−10) — người dùng chốt 2026-10-30 để nguyên, ghi vào mục hạn chế (như nhau ở mọi cấu hình; sửa thì phải chạy lại mọi kết quả) vì biểu thức toàn hằng (`Input array/series must be 1D, got shape ()`); MCTS còn sinh `(0.1 + low)`. Cần lọc hằng theo nút cha. Sau mỗi lượt xem `MCTSEngine.error_summary()`.
- `CRITICAL_RULES` (dùng chung mọi biến thể prompt) còn xếp `ts_argmax` / `ts_argmin` vào nhóm "giữ chiều"; không sửa vì đổi hash prompt `current`. Template vẫn chọn theo `output_dim` khai báo.
- Rò rỉ qua trọng số LLM: `qwen3.5:4b` có thể đã đọc văn bản về 2020–2025. Đã ẩn tên thị trường trong prompt; đã dò mức và hướng VN30 theo tháng 2020–2025 (2026-10-31: không hơn đoán hằng, [RESULTS](RESULTS.md#rò-rỉ-qua-trọng-số-llm)); ngày cắt không công bố. Còn: so blueprint có tên và ẩn danh cùng ngân sách, nêu trong mục hạn chế.
- Dữ liệu khung phút thiếu 126 ngày (2023-03-22 → 2024-03-14) so với tệp 1H; kiểm tệp gốc trước khi chạy RQ trên khung phút.
- Template BOOLEAN luôn có vị thế (bar NaN và False thành short); RATIO 60–80 / 20–40 làm gốc `ts_zscore` gần như luôn short.
  - 2026-12-14 Claude đo trên lần thật (top-5 của 35 lượt mỗi cấu hình, chuỗi 60m đầy đủ): mọi gốc RATIO được chọn có max alpha < 60, nên khuôn RATIO thành vị thế hằng; chọn chiều −1 ⇒ luôn long, tức mua và giữ trá hình. MCTS không LLM 92 / 175 công thức top-5 là RATIO, cả 92 một phía ≥ 99 % số bar; tìm ngẫu nhiên 29 / 175, cả 29; LLM + MCTS 0 (173 NORMALIZED, 2 BOOLEAN). Khớp ρ với mua và giữ của chuỗi trung bình 5 seed: LLM + MCTS 0.07, MCTS không LLM 0.20, tìm ngẫu nhiên 0.32. ✅ Không nêu trong luận văn (người dùng, 2026-12-23).
- `generate_strategy_code` mới test với NORMALIZED; `generate_descriptive_name` còn tìm `self.feat.*`.
- `test_hardware_concurrency.py` gọi `run_mcts_pipeline` thật nên ghi thêm vào `results/mcts_stats.json` (thay đổi này không commit).
- `results/portfolio_summary.json`, `3tier_results.csv` tính theo công thức cũ, chỉ có chiến lược thế hệ đầu; `results/pushed/` khôi phục bằng `git checkout cfeb770 -- results/pushed`.
- Ảnh chữ ký và PDF đã ký trong `proposal/` chỉ nằm trên máy (`.gitignore`).
- Người dùng tự làm: báo thầy RQ2 cũ đã bỏ, câu hỏi đánh số lại và RQ1 đổi thước đo sang ngưỡng phát hiện; đăng xuất mọi phiên DeepSeek và Google (token cũ có thể còn hiệu lực).
