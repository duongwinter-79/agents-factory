---
name: setup
description: Tạo khung local cho chủ hiện tại, rồi cấu hình Gmail việc, Facebook, và cách chạy. Hỏi chủ nêu hộp Gmail. Không bịa địa chỉ. Không xin token trong chat. File theo chủ máy không đưa lên git.
when_to_use: Khi chủ muốn cài đặt, init, setup, cấu hình Gmail, Facebook, hoặc bắt đầu chạy agent.
user-invocable: true
disable-model-invocation: true
argument-hint: "[init|gmail|facebook|run]"
allowed-tools: Bash(python3 -m factory init *) Bash(python3 -m factory setup *) Bash(python3 -m factory setup-gmail *) Bash(python3 -m factory setup-facebook *) Bash(python3 -m factory doctor) Bash(python -m factory init *) Bash(python -m factory setup) Read
---

# Setup

Mục đích: đi từng bước với chủ hiện tại để tạo khung local, cấu hình Gmail, thông tin Facebook, và chạy agent. Nói tiếng Việt.

File theo chủ máy nằm local và không đẩy git. Mẫu generic nằm trong `samples/`.

## 0. Init local

Chạy trước:

```bash
python3 -m factory init
```

Hoặc:

```bash
python3 -m factory setup --init
```

Lệnh hỏi ngắn: ngành, đối tượng, giọng, Gmail việc chỉ nếu chủ nêu, tên Page nếu chủ nêu. Không hỏi token hay mật khẩu. Không bịa câu trả lời.

Sau init, đọc file local:

- `language/style.json`
- `knowledge/`
- `state/`
- `connectors/`

Rồi chạy:

```bash
python3 -m factory setup
python3 -m factory doctor
```

## 1. Gmail việc

Hộp Gmail việc **vẫn chưa xác nhận** cho đến khi chủ nêu.

- Hỏi chủ: hộp Gmail nào là mail việc?
- Không bịa địa chỉ. Không đoán từ tên người dùng.
- Không nối Gmail MCP khi chủ chưa nêu đúng hộp.
- Không yêu cầu chủ dán token, mật khẩu, hay mã OAuth vào chat.
- Chủ tự kết nối Gmail MCP trên máy sau khi đã nêu hộp.

Khi chủ đã nêu một địa chỉ, ghi lại vào file local:

```bash
python3 -m factory setup-gmail --mailbox "ĐỊA_CHỈ_CHỦ_NÊU"
```

Nếu chủ chưa nêu, dừng ở bước hỏi. Để Gmail là mục còn mở.

## 2. Facebook

- Hỏi tên Page nếu chủ muốn ghi nhận.
- Không xin Page access token trong chat.
- Chưa nối live: chủ dán thread vào file, factory soạn nháp.
- Không mở webhook. Không làm Instagram.

Khi chủ nêu tên Page:

```bash
python3 -m factory setup-facebook --page "TÊN_PAGE_CHỦ_NÊU"
```

## 3. Ads

- Bắt đầu từ CSV Ads Manager.
- Không đổi ngân sách, bid, hay trạng thái chiến dịch.

## 4. Chạy agent

- Máy Windows: quote đường dẫn có dấu cách.
- Cài Claude Code, đăng nhập Pro. Không set `ANTHROPIC_API_KEY` nếu muốn dùng quota Pro.
- Mặc định: mode `development`, kill switch bật.
- Việc gửi hiện là gửi giả, cần chủ approve từng bản.
- Skill hữu ích: `/doctor`, `/language`, `/daily-report`, `/approval-queue`, `/kill-switch`, `/usage`.

## Cấm

- Không bịa Gmail.
- Không xin token trong chat.
- Không đọc `.env`.
- Không tự tắt kill switch.
- Không tự promote production.
- Không đưa knowledge, language, state, queue, drafts, logs, reports của chủ lên git.
