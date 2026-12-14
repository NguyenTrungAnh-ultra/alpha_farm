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
