---
name: doctor
description: Kiểm tra máy chủ, Claude Code, và MCP cần cho nhà máy agent local. Báo những gì còn thiếu bằng tiếng Việt. Không in secret, token, hay nội dung .env.
when_to_use: Khi chủ hỏi máy đã sẵn sàng chưa, doctor, kiểm tra cài đặt, MCP đã nối chưa, hoặc Claude Code đã có chưa.
user-invocable: true
allowed-tools: Bash(.claude/run-factory doctor) Bash(.claude/run-factory.cmd doctor) Read
---

# Doctor

Mục đích: kiểm tra máy của chủ và Claude Code, rồi báo phần còn thiếu bằng tiếng Việt. Chủ chỉ gõ `/doctor`. Không bảo chủ gõ lệnh máy.

## Chủ làm gì

1. Mở Claude Code tại thư mục nhà máy.
2. Gõ `/doctor`.
3. Đọc kết quả skill nói lại.

## Skill nói lại

- Máy đã sẵn sàng chưa
- Bộ chạy nội bộ đã có chưa. Nếu thiếu, nói ngắn và bảo chủ mở `/setup` để xem một bước cài
- Mode và kill switch
- Gmail việc đã xác nhận chưa
- Facebook / ads đang dán tay hay CSV, chưa live
- MCP local nếu kiểm được
- Danh sách còn thiếu

Nếu Claude Code chưa có, bảo chủ cài Claude Code và đăng nhập tài khoản Pro.

## Cấm

- Không bảo chủ gõ lệnh máy.
- Không in token, mật khẩu, cookie, hay nội dung `.env`.
- Không đọc `.env`.
- Không bịa địa chỉ Gmail.
- Không yêu cầu chủ dán token vào chat.
- Không tự tắt kill switch.
- Không nối Gmail khi hộp việc chưa được chủ nêu.

## Gmail

Hộp Gmail việc vẫn chưa xác nhận cho đến khi chủ nêu đúng hộp. Nếu doctor báo chưa xác nhận, nói rõ mục đó còn mở.
