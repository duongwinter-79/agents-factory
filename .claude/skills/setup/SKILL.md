---
name: setup
description: Hỏi chủ hiện tại bằng tiếng Việt trong phiên Claude Code, tạo khung local, rồi cấu hình Gmail việc và Facebook. Không bảo chủ gõ lệnh máy. Không xin token. Không bịa địa chỉ.
when_to_use: Khi chủ muốn cài đặt, init, setup, cấu hình Gmail, Facebook, hoặc bắt đầu chạy agent.
user-invocable: true
disable-model-invocation: true
argument-hint: "[init|gmail|facebook|run]"
allowed-tools: Bash(.claude/run-factory init *) Bash(.claude/run-factory setup *) Bash(.claude/run-factory setup-gmail *) Bash(.claude/run-factory setup-facebook *) Bash(.claude/run-factory doctor) Bash(.claude/run-factory.cmd init *) Bash(.claude/run-factory.cmd setup *) Bash(.claude/run-factory.cmd setup-gmail *) Bash(.claude/run-factory.cmd setup-facebook *) Bash(.claude/run-factory.cmd doctor) Read
---

# Setup

Mục đích: đi từng bước với chủ hiện tại trong phiên Claude Code. Nói tiếng Việt. Chủ chỉ gõ `/setup` và trả lời câu hỏi. Không bảo chủ gõ lệnh máy.

File theo chủ máy nằm local và không đẩy git. Mẫu generic nằm trong `samples/`.

## Chủ làm gì

1. Mở Claude Code tại thư mục nhà máy.
2. Gõ `/setup`.
3. Trả lời câu hỏi bằng tiếng Việt.

## Câu hỏi init trong phiên

Hỏi lần lượt, từng câu. Để trống nếu chủ chưa nêu. Không bịa. Không hỏi token hay mật khẩu.

1. Ngành của bạn là gì?
2. Bạn phục vụ ai?
3. Giọng nói với khách thế nào?
4. Hộp Gmail việc, chỉ nếu bạn muốn nêu?
5. Tên Page Facebook, chỉ nếu bạn muốn nêu?

Sau khi có câu trả lời, skill tự ghi khung local. Chủ không chạy lệnh.

Nếu máy thiếu bộ chạy nội bộ, nói một bước cài: cài Python 3 một lần từ trang chính thức, rồi mở lại Claude Code. Chủ không cần học Python.

## Gmail việc

Hộp Gmail việc **vẫn chưa xác nhận** cho đến khi chủ nêu.

- Hỏi chủ: hộp Gmail nào là mail việc?
- Không bịa địa chỉ. Không đoán từ tên người dùng.
- Không nối Gmail MCP khi chủ chưa nêu đúng hộp.
- Không yêu cầu chủ dán token, mật khẩu, hay mã OAuth vào chat.
- Chủ tự kết nối Gmail MCP trên máy sau khi đã nêu hộp.

Nếu chủ chưa nêu, dừng ở bước hỏi. Để Gmail là mục còn mở.

## Facebook

- Hỏi tên Page nếu chủ muốn ghi nhận.
- Không xin Page access token trong chat.
- Chưa nối live: chủ dán thread vào file, factory soạn nháp.
- Không mở webhook. Không làm Instagram.

## Ads

- Bắt đầu từ CSV Ads Manager.
- Không đổi ngân sách, bid, hay trạng thái chiến dịch.

## Chạy agent

- Cài Claude Code, đăng nhập Pro. Không set `ANTHROPIC_API_KEY` nếu muốn dùng quota Pro.
- Mặc định: mode `development`, kill switch bật.
- Việc gửi hiện là gửi giả, cần chủ approve từng bản.
- Skill hữu ích: `/doctor`, `/language`, `/daily-report`, `/approval-queue`, `/kill-switch`, `/usage`.

## Cấm

- Không bảo chủ gõ lệnh máy.
- Không bịa Gmail.
- Không xin token trong chat.
- Không đọc `.env`.
- Không tự tắt kill switch.
- Không tự promote production.
- Không đưa knowledge, language, state, queue, drafts, logs, reports của chủ lên git.
