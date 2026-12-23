# agents-factory

Nhà máy agent local. Chủ dùng Claude Code. Không cần gõ lệnh máy.

Chưa nối Gmail, Facebook live, hay ads Insights. Hộp Gmail việc vẫn chưa xác nhận. Không có token trong repo.

File theo chủ máy (`knowledge/`, `language/style.json`, `state/`, queue, drafts, logs, reports) nằm local và bị gitignore. Mẫu generic ở `samples/`.

## Mặc định an toàn

- Mode: `development` (`state/mode`). Thiếu file thì coi như development.
- Kill switch: `on` (`state/kill_switch`). Thiếu file thì coi như bật.
- Hạn mức reply auto: 30 / ngày.
- Cap token/usage: không đặt.
- Factory không tự promote.

Mọi gửi đi qua send gate. Hiện chỉ gửi giả. Gửi giả khi chưa có approve của chủ bị từ chối. Gửi khi kill switch bật bị từ chối. Không đổi ngân sách ads.

## Chủ làm gì

1. Cài Claude Code và đăng nhập gói Pro.
2. Mở Claude Code tại thư mục nhà máy.
3. Gõ skill:

- `/setup` — hỏi ngành, đối tượng, giọng, Gmail nếu chủ nêu, Page nếu chủ nêu; tạo khung local
- `/doctor` — kiểm tra máy; không in secret
- `/language` — hỏi và học cách nói tiếng Việt của chủ hiện tại
- `/daily-report` — tạo hoặc mở báo cáo ngày tiếng Việt
- `/approval-queue` — hàng chờ và yes/no một việc
- `/kill-switch` — xem trạng thái; chỉ chủ tắt
- `/usage` — cửa sổ 5 giờ / tuần và đề xuất cap

Câu hỏi init diễn ra trong phiên Claude Code, bằng tiếng Việt. Chủ trả lời. Không bịa câu trả lời. Không hỏi token hay mật khẩu.

Nếu `/doctor` báo máy thiếu bộ chạy nội bộ, `/setup` nói một bước cài. Chủ không cần học lệnh máy.

Báo cáo ngày ghi vào `reports/daily/YYYY-MM-DD.md`, kèm mẫu 5 tin và thông báo usage.

Kế hoạch: `plans/agents-factory.plan.md`.
