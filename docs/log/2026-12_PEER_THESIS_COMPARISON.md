# Nhật ký: so với một luận văn 90 điểm của BM Toán (2026-12-14)

Bài so: luận văn kỳ 2 năm học 2025-26 của BM Toán IU (người dùng cho biết được 90 điểm), đề tài rủi ro tín dụng (IRB, tương quan tài sản, worst-case loss cho doanh nghiệp niêm yết Việt Nam). Tệp do người dùng gửi, không lưu trong repo; không ghi tên, MSSV tác giả vì repo công khai. Bài của mình: `thesis/Thesis.pdf` bản 2026-12-13.

Tiêu chí do Claude đặt, gắn với thang chấm 100 điểm của khoa ([THESIS_GUIDE](../THESIS_GUIDE.md)). Số đếm bằng `pdftotext` / PyMuPDF trên hai PDF.

| Tiêu chí (tiêu chí khoa) | Đo bằng | Bài 90 điểm | Bài mình |
|---|---|---|---|
| Độ dài phần thân | trang chương 1–6 | ≈ 103 trang, ≈ 27.500 chữ cả bài | ≈ 31 trang, ≈ 11.500 chữ |
| Literature review (1: hiểu vấn đề, 15đ) | trang chương 2 | 13 trang, có mục "hạn chế của nghiên cứu trước" | 3 trang |
| Nền tảng toán (3: phương pháp, 20đ) | chương riêng; số phương trình đánh số | chương 3 riêng, 12 trang, 60 phương trình | không có chương riêng, 3 phương trình |
| Kết quả kỳ vọng trong Introduction (yêu cầu của khoa) | có mục / câu | mục 1.4 "Expected Findings" | không có |
| Ý nghĩa, ứng dụng (6: 10đ) | có mục riêng | 5.5.5 "Implications…", 6.3 "Contributions and Implications" | không có mục, không có câu "implication" |
| Độ dễ đọc | thuật ngữ có giải thích, ví dụ số | định nghĩa từng khái niệm kèm ví dụ (LGD 100 → thu hồi 60) | dày đặc, nhiều thuật ngữ không giải thích |
| Độ chặt của đánh giá (5: độ tin cậy, 10đ) | kiểm soát âm / dương, đóng băng, chỉnh đa so sánh | tập kiểm tra, ma trận nhầm lẫn, độ nhạy LGD | đóng băng trước khi chạy, placebo, bài cài tín hiệu, Holm, bootstrap: mạnh hơn rõ |
| Tài liệu tham khảo | số mục; đủ thông tin | 17 mục, nhiều mục thiếu tập / trang | 31 mục, đã kiểm với trang nhà xuất bản / arXiv |
| Mã nguồn, tái lập | phụ lục | trang QR tới Google Drive | QR tới GitHub, lệnh tái lập, bộ blueprint, lịch sử phát triển |
| Bảng / hình | số lượng | 15 bảng, 6 hình | 9 bảng, 8 hình |
| Kết quả so với mục tiêu (4: 20đ) | kết quả có trả lời mục tiêu đã nêu | kết quả mô tả, khớp mục tiêu | kết quả âm; chỉ đạt điểm nếu mục tiêu được nêu là "đánh giá" chứ không phải "tìm alpha thắng" |

Kết luận (Claude, chưa ai chốt): bài mình mạnh hơn ở phương pháp đánh giá và tái lập, yếu hơn ở phần khoa chấm nhiều điểm cho "hiểu vấn đề" và trình bày: literature review mỏng, thiếu chương nền tảng toán, thiếu kết quả kỳ vọng và mục ý nghĩa ứng dụng, văn khó đọc. Các việc sửa ghi ở [THESIS_CHECKLIST](../THESIS_CHECKLIST.md).

## 2026-12-14: lượt nâng thứ nhất

- Codex (gpt-6.2-sol, effort high) viết chương 1–4, 6, 7 theo brief; Claude soát công thức với code (sizing, ký quỹ, ví dụ chạy xuyên suốt tính lại tay đúng tới đồng, UCT max, Sharpe ddof 0, Fisher hai phía, Wilson, Holm, bootstrap, PSR/DSR), không có số thực nghiệm mới ngoài chương toán (ví dụ đồ chơi có nhãn), bỏ mẹo font cmsy6 của Codex vì build trên máy có mạng tự tải được.
- Đo lại: 102 trang (không DSR 101); Introduction 6, Literature Review 16, Mathematical Background 31, Methodology 10, Results 9, Discussion 6, Conclusion 3; 99 phương trình đánh số (không DSR 94); 31/31 tài liệu được trích; không còn "??"; overfull chỉ 3 ô ở trang chữ ký như trước.
- Còn: chương Results (9 trang, mục tiêu ≥ 15) chờ đưa số mới vào RESULTS; văn do máy viết, người dùng phải viết lại (Turnitin AI < 20 %).

## 2026-12-22: chương Results

- Codex (`gpt-6.1-sol`, effort high) viết lại chương 5: 9 → 27 trang, 16 bảng, 6 hình. Cả luận văn 122 trang (không DSR 120); ngoài chương 5 không đổi chữ nào.
- Claude soát: mọi số có trong RESULTS hoặc bản cũ; từng dòng bảng mới khớp RESULTS; không mất nhãn, không "??"; xem từng trang in. Sửa hai chỗ: câu "các cấu hình tìm kiếm gần 0 trong 2023" sai với MCTS không LLM (−1.12); trung vị độ đa dạng 95 → 30 (đếm lặp lượt IC 0 bốn lần, cắt phần lẻ) thành 96 → 30.5.
- Điểm yếu còn lại: câu rào đón ("does not establish…") lặp lại ở nhiều đoạn, nên cắt bớt khi viết lại.
- Cùng ngày, người dùng bỏ bản 27 trang (`3a57bb1`): dài quá mức cần, cả bài 33.464 chữ, vượt trần 30.000 của báo cáo AI Turnitin. Quay về bản 9 trang, thêm bảng lợi suất và rủi ro, bảng Sharpe theo cửa sổ, một đoạn tóm tắt; giữ trung vị 96 → 30.5; sửa câu "does not manufacture profits" (viết mạnh hơn bằng chứng) và câu "largest difference" (6/20 so với 2/20 bằng chênh 7/20 so với 3/20). Cả bài không DSR: 102 trang, 27.901 chữ đếm trên PDF.
