# Sổ quyết định

Mỗi quyết định một dòng, bản hiện hành: đổi ý thì sửa đúng dòng đó, kèm ngày và lý do. Cuộc bàn và số đo dẫn tới quyết định nằm ở [log/](log/).
"Claude" ở cột Ai = Claude chọn, người dùng chưa chốt riêng.

## Câu hỏi nghiên cứu và quy tắc chung

| Quyết định | Ngày | Ai | Lý do |
|---|---|---|---|
| Bỏ RQ2 cũ (toán tử cơ bản vs chỉ báo kỹ thuật); luận văn ghi vào hướng phát triển | 2026-10-29 | người dùng | không trả lời câu chính; chỉ báo vốn là tổ hợp toán tử cơ bản; với ngưỡng phát hiện ≈ IC 0.1 gần chắc "không phân biệt được" |
| Đánh số lại: RQ3 cũ (bằng chứng tìm thấy) thành RQ2; proposal giữ số cũ | 2026-10-29 | người dùng | còn hai câu hỏi |
| RQ1 đổi thước đo: LLM có giúp quy trình phát hiện tín hiệu tốt hơn không, đo bằng bài cài tín hiệu chạy cho từng cấu hình (ngưỡng phát hiện có / không LLM); Sharpe ngoài mẫu các cấu hình chỉ còn là mô tả | 2026-10-31 | người dùng (hướng 1 Claude đề xuất) | 877 ngày ngoài mẫu chỉ phát hiện được chênh Sharpe ≈ 1.0–1.25; bài cài tín hiệu kiểm soát được nhiễu và vẫn phục vụ câu hỏi chính (quy trình có tìm thấy hơn may mắn không) |
| LLM vào vòng tìm kiếm: một vòng phản hồi (top-10 biểu thức đoạn học → LLM viết 10 blueprint mới → MCTS tiếp), thay cho sinh một lần; sửa luật chiều trong prompt (bỏ ví dụ `ts_zscore(?)`), sinh lại bộ blueprint; placebo và bài cài tín hiệu chạy lại trên hệ thống mới. Bài cài tín hiệu RQ1 dùng 2 A kinh điển + 2 A lạ | 2026-10-31 | người dùng (đề xuất của Claude) | sinh một lần thì RQ1 chỉ đo độ phủ của bộ khung; mô hình nhỏ bắt chước ví dụ trong prompt (`ts_zscore` ở 16/20 blueprint) |
| Câu RQ1 chính: cùng giới hạn độ dài công thức, LLM đưa MCTS tới tín hiệu đúng sớm hơn hay chặn đường; đo tỉ lệ tìm lại A theo mốc ngân sách (50.000 = sinh một lần, 100.000 = sau phản hồi), cả theo lượt chấm lẫn thời gian thật | 2026-10-31 | người dùng | blueprint thu vùng tìm 10²⁷ lần; "nhanh hơn" chỉ có nghĩa khi biết A trong hay ngoài vùng |
| Duyệt thiết kế RQ1: một vòng phản hồi, 10 blueprint mới, ngân sách 50/50; Ollama seed cố định, temperature 0.3; 4 A chốt trước khi sinh lại blueprint; một phép so chính (4 Fisher hai phía, Holm); tìm ngẫu nhiên ramped half-and-half; RQ2 theo từng A, luật IC 0.2; ngưỡng dừng LLM 48 giờ | 2026-10-31 | người dùng (đề xuất của Claude) | tránh chọn A theo kết quả và câu cá giữa 180 ô |
| A lạ (A3, A4): chỉ loại khi hằng, \|Spearman\| ≥ 0.7 với A1 / A2, cùng dạng cây với A1 / A2, không có toán tử `ts_*`, ADF p ≥ 0.05 trên đoạn tìm, hoặc ≥ 1% của 10.000 công thức ngẫu nhiên (seed 2026) có \|Spearman\| ≥ 0.7 với nó; ADF và độ đông áp cả cho A1 / A2 (chỉ kiểm, trượt thì hỏi người dùng) | 2026-10-31 | người dùng (đề xuất của Claude) | mức giá như `high + low` làm tiêu chí tìm lại gần báo nhầm vì mọi đường giá tương quan ≈ 0.99 |
| A1 đổi thành `ts_corr(pv_close, pv_volume, 10)` (chiều +1), thay `ts_zscore(pv_close, 10)` | 2026-10-31 | người dùng (đề xuất của Claude) | A1 cũ trượt luật độ đông trên đoạn tìm cửa sổ 1 (6.87% > 1%); mọi dạng hồi quy về trung bình trên mức giá đều đông |
| Bốn A của RQ1 chốt (trước khi sinh lại blueprint): A1 `ts_corr(close, volume, 10)`, A2 `ts_mean(close − open, 10)`, A3 `ts_argmin(volume, 10)` (seed 1, ứng viên thứ 78), A4 `ts_argmax(ts_zscore(volume, 10), 5)` (seed 2, ứng viên thứ 3); mỗi A cài dưới dạng `ts_zscore(A, 10)`, chiều +1. `results/planted_rq1/planted_formulas.json` sha256 `6ada312f…8be7` | 2026-10-31 | theo luật đã duyệt (máy chọn) | độ đông 0.21% / 0.17% / 0.30% / 0.36%; ADF p < 10⁻¹² |
| LLM không tìm: sinh một lần 100 công thức hoàn chỉnh (10 yêu cầu theo lô, bật suy nghĩ, seed cố định), đóng băng; mỗi cửa sổ chấm hết trên lưới tham số template rồi cùng đường chọn top-5; chỉ seed 1 (LLM không thấy dữ liệu nên seed khác cho cùng kết quả) | 2026-10-31 | Claude | ngoại lệ ngân sách ghi rõ; giống phép thử rò rỉ của Alpha Jungle |
| TSMOM: vị thế = dấu lợi suất quá khứ qua L bar, không chia theo biến động; L ∈ {1 ngày, 1 tuần, 1 tháng} quy ra bar, chọn trên đoạn kiểm định từng cửa sổ | 2026-10-31 | Claude | bản chuyển sang bar trong ngày của Moskowitz 2012; số hợp đồng do engine cố định |
| So Sharpe các cấu hình walk-forward: chênh Sharpe trên lợi suất ngày nối 7 cửa sổ, khoảng tin cậy 95% bằng stationary bootstrap theo cặp (khối trung bình 10 ngày, 10.000 lần, seed cố định), kèm ρ | 2026-10-31 | Claude | phần mô tả của RQ1; giữ tương quan giữa các cấu hình |
| Giữ chế độ suy nghĩ của `qwen3.5:4b` khi sinh blueprint | 2026-10-31 | người dùng | tắt nhanh ≈ 25× nhưng có thể làm blueprint kém đi |
| Mỗi yêu cầu LLM xin nhiều blueprint cùng lúc (10 cho vòng phản hồi; bộ ban đầu 2 × 10), kiểm hợp lệ từng cái, một yêu cầu sửa cho cái bị loại; giữ đủ các ô mô tả (không cắt IC 0 / IC 0.05 của cấu hình so sánh) | 2026-10-31 | người dùng (đề xuất của Claude) | giữ suy nghĩ mà thời gian LLM mỗi vòng ≈ 100 s thay vì ≈ 15 phút |
| Sửa vòng phản hồi, giữ suy nghĩ: `num_ctx` 32.768; bỏ giới hạn chờ khi xếp hàng Ollama; prompt phản hồi không cho xem cửa sổ trong công thức; ghi lý do lỗi vào `runs.csv`. Placebo và 90 ô LLM + MCTS của RQ1 chạy lại; trước đó chạy thử cả quy trình trên mẫu nhỏ, cùng mức song song | 2026-11-01 | người dùng (đề xuất của Claude) | lần chạy đầu vòng phản hồi hỏng ở 69/133 lượt placebo ([log](log/2026-11_LLM_FEEDBACK.md)) |
| Chặn suy nghĩ lan man: mỗi yêu cầu sinh blueprint tối đa 16.384 token sinh (gồm suy nghĩ); bị cắt hoặc rỗng thì hỏi lại tối đa 2 lần với seed kế tiếp, vẫn bật suy nghĩ; ghi số lần hỏi lại vào `runs.csv`. Chạy thử lại 10 lượt trước khi chạy thật | 2026-11-01 | người dùng (đề xuất của Claude) | chạy thử: 4/10 lượt tràn ngữ cảnh 32.768, một yêu cầu sinh 30.041 token; câu trả lời tốt đo được 8–14 nghìn |
| Quy tắc dữ liệu thật: mọi lựa chọn ghi vào tài liệu và đóng băng trước lần chạy walk-forward đầu tiên; chạy một lần, không sửa theo kết quả. Mọi lần chỉnh trước đó chỉ chạy trên dữ liệu đã xáo | 2026-10-29 | người dùng | tránh chỉnh theo kết quả |
| Không dùng năm 2025 trong bài cài tín hiệu (giữ ngoài mọi bài test); walk-forward dùng 2025 làm ngoài mẫu | 2026-10-29 | người dùng | 2025 chỉ dùng một lần |
| LLM chính chạy máy (Ollama); gỡ code DeepSeek / Gemini, bỏ `token.txt`, `cookies.txt`, `api.txt`. Ngoại lệ 2026-12-13: OpenAI `gpt-4.1-2025-04-14` cho walk-forward bổ sung (dòng dưới), khoá chỉ trong `.env` | 2026-10-28 / 2026-12-13 | người dùng | luận văn ghi rõ mô hình local; ngoại lệ để trả lời "LLM có quá yếu không" |
| Walk-forward bổ sung: `gpt-4.1-2025-04-14` thay LLM ở **vòng phản hồi** (giữ 20 blueprint qwen `20261031_rq1`, ngân sách, seed, đường chọn top-5); chạy thật 5 seed × 7 cửa sổ, không placebo, `results/walkforward_gpt41/`, đóng băng riêng; trần chi phí $2.5; kết quả ra sao cũng báo, là phần bổ sung, không thay hệ thống chính; lưu kết quả, phân tích sau. Code lần này do Codex (gpt-6.2-sol) viết | 2026-12-13 | người dùng | điểm cắt 06/2024 ⇒ cửa sổ 5–7 sạch; OpenAI tắt snapshot 2027-01-14 nên phải chạy và lưu prompt / reply trước đó; tài khoản ≈ $3 |
| Tệp nháp cũ vào `archive/` | 2026-10-13 | người dùng | |
| Chạy bổ sung bài cài tín hiệu: seed 11–50, A1 + A2, IC 0 / 0.1, `llm_mcts` và `mcts_only` (240 lượt); RQ1a một phép Fisher hai phía ở mốc 100.000, RQ2b Fisher một phía + Holm cho A1, A2; kết luận chỉ trên seed mới, kết quả chính giữ nguyên, ra sao cũng báo. Tiêu chí chốt trước khi chạy: [LLM_FEEDBACK](design/LLM_FEEDBACK.md#chạy-bổ-sung-40-seed-mới-cho-a1-và-a2) | 2026-12-22 | người dùng (đề xuất của Claude) | 20 lượt mỗi bên chỉ có ≈ 21 % cơ hội phát hiện chênh 35 % / 15 %; giữ mô hình 4B vì đổi mô hình là đổi hệ thống |
| Tách ảnh hưởng khuôn RATIO: chạy 80 lượt MCTS không LLM **bỏ** khuôn RATIO (seed 11–50, A1 + A2, IC 0.1), không sửa khuôn; chỉ để giải thích. Tiêu chí: [LLM_FEEDBACK](design/LLM_FEEDBACK.md#tách-ảnh-hưởng-của-khuôn-ratio) | 2026-12-23 | người dùng (đề xuất của Claude) | sửa khuôn thì phải chọn ngưỡng sau khi xem kết quả và chạy lại bên có LLM |
| Đưa kết quả và kết luận của lần chạy bổ sung 240 lượt vào luận văn và slide; **không** viết phần 80 lượt bỏ khuôn RATIO (chỉ giữ trong [RESULTS](RESULTS.md#bỏ-khuôn-ratio-ở-mcts-không-llm)), cũng không thêm câu hạn chế về khuôn RATIO | 2026-12-23 | người dùng | kết quả mới đổi câu trả lời RQ1 |

## Reward và chọn ứng viên

| Quyết định | Ngày | Ai | Lý do |
|---|---|---|---|
| Reward đóng băng cho mọi lần chạy luận văn: `sharpe` (`0.6 · s_sharpe + 0.4 · s_ic`, không cổng). `gated` / `soft` giữ để chạy lại được nhật ký | 2026-10-29 | người dùng | không lệch theo độ dài dữ liệu như Calmar; khớp thước đo chính của proposal; không báo nhầm trên placebo với dữ liệu dài |
| HMM chỉ mô tả rủi ro, không loại chiến lược nào | 2026-10-28 | người dùng (đối chiếu proposal) | bootstrap toàn giai đoạn vì thế không rò vào kết quả |
| Xoá tiêu chí danh mục (`meets_criteria`, `force_add`, loại theo tương quan) và phạt −100 FSA | 2026-10-28 | người dùng | code chết (FSA chỉ kích khi reward > 1.0) |
| Lọc `reward > 0` trước khi chọn: giữ tới khi làm gộp top-5 | 2026-10-28 | người dùng | |
| Top-5 là 5 biểu thức khác nhau, mỗi biểu thức giữ bộ tham số template tốt nhất | 2026-10-28 | người dùng | trước đó top-5 gộp trùng công thức |
| Chọn top-5 trên đoạn kiểm định tách riêng, xếp hạng trong ≤ 100 biểu thức khác nhau tốt nhất của đoạn học | 2026-10-28 | người dùng | reward trong mẫu bị chọn-quá-khớp |

## Bài cài tín hiệu

| Quyết định | Ngày | Ai | Lý do |
|---|---|---|---|
| Báo theo **ngưỡng phát hiện** ứng với lượng dữ liệu, không theo đạt / trượt ở IC 0.05 | 2026-10-29 | người dùng | proposal chỉ ghi các mức IC "for example"; IC 0.05 nằm dưới mức nhiễu của lượng dữ liệu hiện có |
| Luật chọn công thức cài A: blueprint đầu tiên có ≥ 2 ô `?` và gốc NORMALIZED, `?` → `close`, mọi cửa sổ 10; trùng nguyên văn một blueprint ⇒ blueprint kế tiếp | 2026-10-28 | Claude, chốt trước khi xem bộ | A phải biểu diễn được bằng bộ blueprint nhưng không có sẵn |
| Thêm vào luật trên: công thức điền ra hằng ⇒ blueprint kế tiếp; có số hạng chết mà không hằng thì giữ | 2026-10-30 | người dùng | không có tín hiệu để cài |
| β hiệu chỉnh theo IC Spearman trung bình trên 20 hoán vị (seed 1001–1020), một β mỗi độ mạnh | 2026-10-28 | Claude | hiệu chỉnh từng seed buộc β âm để triệt tiêu IC ngẫu nhiên của placebo |
| "Tìm lại gần": \|Spearman\| ≥ 0.7 trên giá trị thô của biểu thức; báo kèm phân bố tương quan | 2026-10-30 | người dùng | RQ2 hỏi có tìm ra quan hệ được cài không; 0.7 là quy ước |
| So thêm vị thế của top-5 với vị thế của A | 2026-10-30 | người dùng | xem công thức tìm được có giao dịch giống A không |

## Walk-forward

| Quyết định | Ngày | Ai | Lý do |
|---|---|---|---|
| Cửa sổ nở dần từ 2018-08-13, đánh giá 6 tháng lăn 6 tháng, 7 cửa sổ 2022-07 → 2025-12, khung 60m | 2026-10-29 | người dùng | 2 năm tìm chỉ phát hiện được IC ≥ 0.1; đánh đổi: 3,5 năm ngoài mẫu ⇒ Sharpe tối thiểu chứng minh được ≈ 1.07 thay vì 0.85 |
| Placebo bộ k, cửa sổ w: mỗi cửa sổ hoán vị riêng, seed tất định theo (k, w) | 2026-10-30 | người dùng | |
| Đoạn kiểm định 12 tháng ngay trước đoạn đánh giá | 2026-10-30 | người dùng (đề xuất của Claude) | bài cài tín hiệu cửa sổ 1 đã chạy với cách chia này |
| Placebo: K = 19, mỗi bộ MCTS seed 1, bộ có Sharpe NaN không tính vào K | 2026-10-30 | người dùng (đề xuất của Claude) | K = 19 là nhỏ nhất cho p = 0.05; bỏ bộ NaN làm p thận trọng hơn |
| p placebo so Sharpe chuỗi thật MCTS seed 1 (cùng seed, cùng phép đo với placebo); Sharpe trung bình 5 seed báo kèm, không tính p | 2026-11-02 | người dùng (đề xuất của agent review) | trung bình 5 danh mục làm chuỗi mượt hơn một danh mục, lợi cho lần thật so với placebo 1 seed; chạy placebo 5 seed tốn thêm ≈ 64 giờ |
| Placebo thay SPA / DSR làm kiểm định chính của RQ2; DSR chỉ tính cho 18 chuỗi thật ngoài mẫu (N = 18), là phần phụ. **Bản nộp không có DSR** (`Thesis_noDSR.pdf`, câu bản "không DSR" ở WALK_FORWARD); số DSR vẫn giữ trong RESULTS | 2026-11-03, chốt bản nộp 2026-12-22 | người dùng (đề xuất của Claude) | placebo chạy lại cả quy trình nên đã tính mọi lần thử; DSR chỉ thêm thông tin cho LLM không tìm (Sharpe 1.10, không có placebo) |
| Để nguyên ≈ 7% lượt chấm lỗi do biểu thức toàn hằng, ghi vào mục hạn chế | 2026-10-30 | người dùng | như nhau ở mọi cấu hình; sửa thì phải chạy lại mọi kết quả |
| Bài cài tín hiệu: cả ba mức IC đủ 10 seed | 2026-10-30 | người dùng | đồng số seed, tránh chạy thêm chỉ ở ô có kết quả lạ |
| Thứ tự: placebo → cấu hình so sánh → đóng băng → chạy thật một lần | 2026-10-29 | người dùng | thử đường ống trước khi chạm dữ liệu thật |
| Tăng tốc backtest trước khi chạy tiếp; kết quả phải giống hệt bản cũ | 2026-10-30 | người dùng | |

## Bộ blueprint

| Quyết định | Ngày | Ai | Lý do |
|---|---|---|---|
| Sinh lại bộ blueprint bằng prompt mới rồi mới đóng băng; prompt ẩn tên thị trường | 2026-10-29 | người dùng | bộ cũ có 2/20 blueprint chép nguyên ví dụ trong prompt; giảm rò rỉ qua trọng số LLM |
| Chỉnh prompt / tham số bằng lô nhỏ trước, rồi mới sinh bộ thật | 2026-10-29 | người dùng | lô thử không chấm trên dữ liệu nào |
| Tiêu chí bộ thật: 0 trùng nguyên văn ví dụ prompt; không hai blueprint cùng khung; mọi blueprint có ≥ 1 `?` và biên dịch được; 4B, 20 blueprint. 4B không đạt sau 5 lần sinh ⇒ thử `ollama-9b`; không dùng bộ viết tay | 2026-10-28 / 29 | người dùng | |
| Loại blueprint không có ô `?` (áp cho cả `main.py generate`) | 2026-10-28 | người dùng | không có `?` thì MCTS chỉ còn chọn cửa sổ |
| Cấu hình sinh: prompt `anon_shapes`, temperature mặc định 0.3 | 2026-10-29 | Claude | biên dịch lần đầu 100%, gốc đa dạng hơn `anon_rules` |

## Web

| Quyết định | Ngày | Ai | Lý do |
|---|---|---|---|
| Mở từ xa qua Tailscale, không Cloudflare, không tên miền; ⛔ `tailscale funnel` | 2026-10-28 | người dùng | chỉ người dùng xem |
| Từ thiết bị trong tailnet được xem, khởi chạy và dừng | 2026-10-28 | người dùng | |
| Không nhập dữ liệu cũ vào DB | 2026-10-28 | người dùng | tính theo công thức cũ |
| W1 làm cùng bài cài tín hiệu; W3a (web chỉ xem) làm sớm; W2–W5 sau | 2026-10-28 / 29 | người dùng | khó hình dung kết quả qua chat |
