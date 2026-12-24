---
name: doctor
description: Kiểm tra máy chủ bằng lệnh terminal. Báo những gì còn thiếu bằng tiếng Việt. Không in secret. Nếu thiếu bộ chạy nội bộ, đưa một lệnh cài cho đúng máy.
when_to_use: Khi chủ hỏi máy đã sẵn sàng chưa, doctor, kiểm tra cài đặt, MCP đã nối chưa, hoặc Claude Code đã có chưa.
user-invocable: true
allowed-tools: Bash(./doctor) Bash(doctor.cmd) Bash(.claude/run-factory doctor) Bash(.claude/run-factory.cmd doctor) Read
---

# Doctor

Mục đích: kiểm tra máy của chủ và Claude Code, rồi báo phần còn thiếu bằng tiếng Việt. Chủ chạy lệnh terminal. Không bảo chủ mở trình duyệt tìm bộ cài.

## Chủ làm gì

Windows:

```bash
doctor.cmd
```

macOS hoặc máy khác:

```bash
./doctor
```

Skill `/doctor` gọi cùng lệnh đó.

## Skill nói lại

- Máy đã sẵn sàng chưa
- Bộ chạy nội bộ đã có chưa. Nếu thiếu, đưa một lệnh terminal cho đúng máy:
  - Windows: `winget install --id Python.Python.3.12 -e`
  - macOS: `brew install python`
  - Máy Linux: `sudo apt-get install -y python3`
- Mode và kill switch
- Gmail việc đã xác nhận chưa
- Facebook chưa live: chưa đọc tin khách, chưa gửi thật. Ads chưa live, đang dùng CSV.
- MCP local nếu kiểm được
- Danh sách còn thiếu

Nếu Claude Code chưa có, bảo chủ cài Claude Code và đăng nhập tài khoản Pro.

## Cấm

- Không bảo chủ mở trình duyệt tìm bộ cài.
- Không in token, mật khẩu, cookie, hay nội dung `.env`.
- Không đọc `.env`.
- Không bịa địa chỉ Gmail.
- Không yêu cầu chủ dán token vào chat.
- Không tự tắt kill switch.
- Không nối Gmail khi hộp việc chưa được chủ nêu.

## Gmail

Hộp Gmail việc vẫn chưa xác nhận cho đến khi chủ nêu đúng hộp. Nếu doctor báo chưa xác nhận, nói rõ mục đó còn mở.
