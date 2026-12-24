# Connectors

Thư mục này chỉ ghi tên tài khoản và scope. Không chứa token.

- Gmail việc: chưa xác nhận. Chủ sẽ hỏi khách. Không bịa địa chỉ. Xác nhận rồi thì chủ chạy `gmail-connect.cmd` hoặc `./gmail-connect`; quyền đăng nhập do Claude Code giữ, không nằm ở đây.
- Facebook: chưa nối. Kế hoạch là hỏi tin mỗi 15 phút khi máy bật, không mở webhook. Chưa nối thì chưa trả lời tin khách.
- Ads: chỉ Meta, bắt đầu từ CSV. Chưa nối Insights.

Agent không đọc `.env`, không nhập token.
