---
name: doctor
description: Kiểm tra máy của chủ và báo bằng tiếng Việt những gì còn thiếu, không hiển thị thông tin bí mật. Nếu thiếu phần mềm nền, đưa đúng một lệnh cài phù hợp với máy.
when_to_use: Khi chủ hỏi máy đã sẵn sàng chưa, muốn kiểm tra cài đặt, MCP đã nối chưa, hoặc đã có Claude Code chưa.
user-invocable: true
allowed-tools: Bash(./doctor) Bash(doctor.cmd) Bash(.claude/run-factory doctor) Bash(.claude/run-factory.cmd doctor) Read
---

# Kiểm tra máy

Mục đích: kiểm tra máy của chủ và Claude Code, rồi cho chủ biết bằng tiếng Việt những gì còn thiếu. Đừng yêu cầu chủ lên mạng tìm bộ cài.

## Cách chạy

Skill `/doctor` chạy cùng lệnh mà chủ có thể gõ trong terminal.

Windows:

```powershell
.\doctor.cmd
```

macOS hoặc Linux:

```bash
./doctor
```

## Nội dung cần báo lại cho chủ

- Máy đã sẵn sàng hay chưa, và danh sách những gì còn thiếu.
- Máy đã có phần mềm nền (Python) hay chưa. Nếu thiếu, đưa đúng một lệnh phù hợp:
  - Windows: `winget install --id Python.Python.3.12 -e`
  - macOS: `brew install python`
  - Linux: `sudo apt-get install -y python3`
- Chế độ hiện tại và trạng thái công tắc dừng gửi.
- Những bước cài đặt chưa xong, gồm cả các dịch vụ chưa kết nối. Đề nghị chủ gõ `/setup` để làm tiếp.
- Page Facebook đã kết nối chưa, và có lỗi gì khi đọc tin không. Nếu chưa kết nối, chỉ chủ đến trang **Facebook** của Sổ việc.

Nếu máy chưa có Claude Code, hãy đề nghị chủ cài đặt rồi đăng nhập bằng tài khoản Pro.

## Những điều không được làm

- Không yêu cầu chủ mở trình duyệt để tìm bộ cài.
- Không đọc file `.env`, và không hiển thị nội dung `.env`, token, mật khẩu hay cookie.
- Không yêu cầu chủ dán token vào khung chat.
- Không tự đoán địa chỉ Gmail của chủ.
- Không tự tắt công tắc dừng gửi.
