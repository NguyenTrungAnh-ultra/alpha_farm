# Nhật ký: walk-forward bổ sung với gpt-4.1 (2026-12)

Quyết định: [DECISIONS](../DECISIONS.md). Backlog: [PLAN](../PLAN.md) việc 16. Kết quả nằm ở `results/walkforward_gpt41/llm_mcts/` (gitignore), đóng băng ở `results/walkforward_gpt41/frozen.json` (`0f3aad6`).

- 2026-12-13, chạy thử cửa sổ 5 seed 1: $0.0127, 2 yêu cầu, nhận 9/10 blueprint mới, LLM 7,75 s, cả lượt 943 s.
- 2026-12-13, 34 lượt còn lại, 6 worker, xong 13:27. Đo trên `runs.csv` và `openai_calls/*.jsonl`:
  - đủ 35 dòng (7 cửa sổ × 5 seed), 35 `run_label` khác nhau trong log gọi API;
  - 52 lần gọi, 95.237 token vào, 29.925 token ra, **tổng $0,430** (trần $2,5);
  - mọi reply là `gpt-4.1-2025-04-14`, `finish_reason` đều `stop`; 0 lượt thử lại, 0 lượt rơi về blueprint cũ;
  - 339 blueprint mới (8–10 mỗi lượt); bị loại sau lần sửa: toán tử không có 7 (`ts_delta`…), chiều 2, độ sâu 1, trùng 1;
  - LLM tổng 262 s; MCTS cộng dồn 11,1 giờ-worker; tỉ lệ chấm lỗi 11,3 %.
- `summary` đã ghi `summary.csv`, `returns.csv`, `comparison.csv` (rỗng vì không có cấu hình so sánh trong thư mục này). Chưa phân tích Sharpe: người dùng sẽ xem sau.
