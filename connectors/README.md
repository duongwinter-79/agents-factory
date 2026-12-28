# Thông tin kết nối

Thư mục này chỉ ghi tên tài khoản và phạm vi quyền (scope), không chứa token.

- **Gmail:** chưa xác nhận hộp thư công việc. Chủ sẽ hỏi lại khách hàng để biết đúng địa chỉ, nên đừng tự điền. Sau khi có địa chỉ, chủ chạy `.\gmail-connect.cmd` hoặc `./gmail-connect` để kết nối. Thông tin đăng nhập do Claude Code giữ, không lưu ở đây.
- **Facebook:** chưa kết nối, nên Trợ lý chưa trả lời được tin nhắn của khách. Theo kế hoạch, Trợ lý sẽ kiểm tra tin mới mỗi 15 phút khi máy đang bật, không dùng webhook.
- **Quảng cáo:** chỉ hỗ trợ Meta, bắt đầu từ file CSV. Chưa kết nối Ads Insights.

Trợ lý không đọc file `.env` và không tự nhập token.
