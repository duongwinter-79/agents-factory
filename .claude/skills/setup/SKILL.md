---
name: setup
description: Chạy setup trợ lý trong terminal, hỏi chủ bằng tiếng Việt, tạo khung local, rồi cấu hình Gmail việc và Facebook. Không xin token. Không bịa địa chỉ. Không bảo chủ tìm trang cài.
when_to_use: Khi chủ muốn cài đặt, init, setup, cấu hình Gmail, Facebook, hoặc bắt đầu chạy agent.
user-invocable: true
disable-model-invocation: true
argument-hint: "[init|gmail|facebook|run]"
allowed-tools: Bash(./setup) Bash(./setup *) Bash(setup.cmd) Bash(setup.cmd *) Bash(./doctor) Bash(doctor.cmd) Bash(.claude/run-factory setup *) Bash(.claude/run-factory setup-gmail *) Bash(.claude/run-factory setup-facebook *) Bash(.claude/run-factory.cmd setup *) Bash(.claude/run-factory.cmd setup-gmail *) Bash(.claude/run-factory.cmd setup-facebook *) Read
---

# Setup

Mục đích: setup trợ lý bằng lệnh terminal. Nói tiếng Việt. Chủ không cần học Python. Không bảo chủ mở trình duyệt tìm bộ cài.

File theo chủ máy nằm local và không đẩy git. Mẫu generic nằm trong `samples/`.

## Chủ làm gì

Windows:

```bash
setup.cmd
```

macOS hoặc máy khác:

```bash
./setup
```

Skill `/setup` gọi cùng lệnh đó.

Lệnh hỏi lần lượt: ngành, đối tượng, giọng, Gmail việc chỉ nếu chủ nêu, tên Page nếu chủ nêu. Để trống nếu chưa nêu. Không bịa. Không hỏi token hay mật khẩu.

## Nếu máy thiếu bộ chạy nội bộ

Nói một lệnh terminal cho đúng máy. Không đưa link tải.

- Windows: `winget install --id Python.Python.3.12 -e`
- macOS: `brew install python`
- Máy Linux: `sudo apt-get install -y python3`

Sau lệnh đó, chạy lại `setup.cmd` hoặc `./setup`.

## Gmail việc

Hộp Gmail việc **vẫn chưa xác nhận** cho đến khi chủ nêu.

- Hỏi chủ: hộp Gmail nào là mail việc?
- Không bịa địa chỉ. Không đoán từ tên người dùng.
- Không nối Gmail MCP khi chủ chưa nêu đúng hộp.
- Không yêu cầu chủ dán token, mật khẩu, hay mã OAuth vào chat.
- Nêu hộp xong, chủ tự chạy `gmail-connect.cmd` hoặc `./gmail-connect` trong terminal. Chỉ quyền đọc. Đọc thư bằng `/gmail`.

Nếu chủ chưa nêu, dừng ở bước hỏi. Để Gmail là mục còn mở.

## Facebook

- Hỏi tên Page nếu chủ muốn ghi nhận.
- Không xin Page access token trong chat.
- Mục tiêu là đọc tin Page bằng cách hỏi Meta mỗi 15 phút khi máy bật. Bước này chưa làm. Không nói máy nhà không nhận được tin.
- Chưa nối thì chưa nhận tin khách và chưa soạn trả lời khách.
- Không mở webhook. Không làm Instagram.

## Ads

- Chủ để CSV Ads Manager vào `ads/`, rồi gõ `/ads-csv`.
- Không đổi ngân sách, bid, hay trạng thái chiến dịch.
- Không xin token ads.

## Chạy agent

- Cài Claude Code, đăng nhập Pro. Không set `ANTHROPIC_API_KEY` nếu muốn dùng quota Pro.
- Mặc định: mode `development`, kill switch bật.
- Việc gửi hiện là gửi giả, cần chủ approve từng bản.
- Kiểm tra máy: `doctor.cmd` hoặc `./doctor`, hoặc `/doctor`.
- Skill hữu ích: `/doctor`, `/gmail`, `/language`, `/ads-csv`, `/daily-report`, `/approval-queue`, `/kill-switch`, `/usage`.

## Cấm

- Không bảo chủ mở trình duyệt tìm bộ cài.
- Không bịa Gmail.
- Không xin token trong chat.
- Không đọc `.env`.
- Không tự tắt kill switch.
- Không tự promote production.
- Không đưa knowledge, language, state, queue, drafts, logs, reports của chủ lên git.
