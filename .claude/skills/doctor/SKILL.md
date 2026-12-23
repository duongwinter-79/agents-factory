---
name: doctor
description: Kiểm tra máy chủ, Claude Code, và MCP cần cho nhà máy agent local. Báo những gì còn thiếu. Không in secret, token, hay nội dung .env.
when_to_use: Khi chủ hỏi máy đã sẵn sàng chưa, doctor, kiểm tra cài đặt, MCP đã nối chưa, hoặc Claude Code đã có chưa.
user-invocable: true
allowed-tools: Bash(python3 -m factory doctor) Bash(python -m factory doctor) Read
---

# Doctor

Mục đích: kiểm tra máy của chủ và Claude Code, xem MCP cần thiết đã nối chưa, rồi báo phần còn thiếu bằng tiếng Việt.

## Việc cần làm

1. Chạy từ thư mục repo:

```bash
python3 -m factory doctor
```

Trên Windows, nếu `python3` không có thì dùng `python -m factory doctor`. Đường dẫn có dấu cách thì quote.

2. Đọc kết quả và nói lại cho chủ bằng tiếng Việt:
   - Hệ điều hành, Python, Claude Code CLI
   - Mode và kill switch
   - Gmail việc đã xác nhận chưa
   - Facebook / ads đang dán tay hay CSV, chưa live
   - MCP local nếu kiểm được
   - Danh sách còn thiếu

3. Nếu lệnh `claude` không có, bảo chủ cài Claude Code và đăng nhập tài khoản Pro.

## Cấm

- Không in token, mật khẩu, cookie, hay nội dung `.env`.
- Không đọc `.env`.
- Không bịa địa chỉ Gmail.
- Không yêu cầu chủ dán token vào chat.
- Không tự tắt kill switch.
- Không nối Gmail khi hộp việc chưa được chủ nêu.

## Gmail

Hộp Gmail việc vẫn chưa xác nhận cho đến khi chủ nêu đúng hộp. Nếu doctor báo chưa xác nhận, nói rõ mục đó còn mở.
