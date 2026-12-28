# Thông tin kết nối

Thư mục này chỉ ghi tên tài khoản và phạm vi quyền (scope), không chứa token.

- **Gmail, Google Drive, quảng cáo Meta và các dịch vụ khác:** kết nối qua tài khoản Claude của chủ. Gõ `/setup` để kết nối. Thông tin đăng nhập do Claude và nhà cung cấp dịch vụ giữ, không lưu ở đây.
- **Tin nhắn trên Page Facebook:** chưa kết nối, nên Trợ lý chưa trả lời được tin nhắn của khách. Theo kế hoạch, Trợ lý sẽ kiểm tra tin mới mỗi 15 phút khi máy đang bật, không dùng webhook.
- **File CSV quảng cáo:** chỉ hỗ trợ file xuất từ Meta Ads Manager.

Trợ lý không đọc file `.env` và không tự nhập token.
