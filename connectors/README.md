# Thông tin kết nối

Thư mục này chỉ ghi tên tài khoản và phạm vi quyền (scope), không chứa token.

- **Gmail, Google Drive, quảng cáo Meta và các dịch vụ khác:** kết nối qua tài khoản Claude của chủ. Bấm **Kết nối** ở trang **Kết nối** của Sổ việc. Thông tin đăng nhập do Claude và nhà cung cấp dịch vụ giữ, không lưu ở đây.
- **Tin nhắn trên Page Facebook:** kết nối ở trang **Facebook** của Sổ việc, theo `docs/facebook-page.md`. File `facebook.json` ở đây chỉ ghi tên Page. Khóa của Page được cất ở nơi khác trên máy.
- **File CSV quảng cáo:** chỉ hỗ trợ file xuất từ Meta Ads Manager.

Trợ lý không đọc file `.env` và không tự nhập token.
