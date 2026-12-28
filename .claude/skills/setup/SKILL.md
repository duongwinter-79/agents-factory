---
name: setup
description: Chạy phần cài đặt Trợ lý trong terminal, hỏi chủ bằng tiếng Việt, tạo các thư mục cần thiết trên máy, rồi khai báo Gmail công việc và Facebook. Không xin token, không tự đoán địa chỉ, không yêu cầu chủ lên mạng tìm bộ cài.
when_to_use: Khi chủ muốn cài đặt, init, setup, cấu hình Gmail hoặc Facebook, hoặc bắt đầu chạy agent.
user-invocable: true
disable-model-invocation: true
argument-hint: "[gmail|facebook]"
allowed-tools: Bash(./setup) Bash(./setup *) Bash(setup.cmd) Bash(setup.cmd *) Bash(./doctor) Bash(doctor.cmd) Bash(.claude/run-factory setup *) Bash(.claude/run-factory setup-gmail *) Bash(.claude/run-factory setup-facebook *) Bash(.claude/run-factory.cmd setup *) Bash(.claude/run-factory.cmd setup-gmail *) Bash(.claude/run-factory.cmd setup-facebook *) Read
---

# Cài đặt

Mục đích: giúp chủ cài đặt Trợ lý bằng lệnh trong terminal. Hãy trả lời bằng tiếng Việt. Chủ không cần biết Python và không cần lên mạng tìm bộ cài.

Dữ liệu riêng của chủ chỉ nằm trên máy và không được đưa lên git. Các file mẫu dùng chung nằm trong `samples/`.

## Cách chạy

Skill `/setup` chạy cùng lệnh mà chủ có thể gõ trong terminal.

Windows:

```powershell
.\setup.cmd
```

macOS hoặc Linux:

```bash
./setup
```

Nếu chủ gõ kèm một mục, chỉ làm đúng mục đó. Đừng thêm chữ này vào sau `setup`, vì lệnh không nhận:

- `/setup gmail`: hỏi chủ địa chỉ hộp thư công việc, rồi chạy `.claude/run-factory setup-gmail --mailbox <địa chỉ>`.
- `/setup facebook`: hỏi chủ tên Page, rồi chạy `.claude/run-factory setup-facebook --page <tên Page>`.

Lệnh `setup` lần lượt hỏi về ngành nghề, đối tượng khách hàng, giọng văn, địa chỉ Gmail công việc và tên Page. Nếu chủ chưa trả lời được câu nào, hãy để trống, đừng tự điền. Lệnh không hỏi token hay mật khẩu.

Khi Claude chạy lệnh này, lệnh không hỏi được từng câu. Hãy hỏi chủ trong khung chat rồi truyền câu trả lời qua `--industry`, `--audience`, `--tone`, `--gmail` và `--facebook-page`, hoặc đề nghị chủ tự chạy lệnh trong terminal.

Cài xong, nhắc chủ thay thông tin của cửa hàng mẫu trong `knowledge/prices.md`, `hours.md` và `address.md` bằng thông tin thật. Khi chưa thay, Trợ lý không soạn câu trả lời từ các file đó.

## Nếu máy thiếu phần mềm nền

Trợ lý cần Python để chạy. Nếu máy chưa có, hãy đưa đúng một lệnh phù hợp, không gửi link tải:

- Windows: `winget install --id Python.Python.3.12 -e`
- macOS: `brew install python`
- Linux: `sudo apt-get install -y python3`

Cài xong thì chạy lại `.\setup.cmd` hoặc `./setup`.

## Gmail công việc

Hộp thư công việc **chưa được coi là xác nhận** cho đến khi chủ tự nêu địa chỉ.

- Hỏi chủ dùng hộp thư Gmail nào cho công việc. Đừng tự nghĩ ra địa chỉ hay đoán từ tên người dùng.
- Chưa kết nối Gmail MCP khi chủ chưa nêu đúng hộp thư.
- Sau khi nêu địa chỉ, chủ tự chạy `.\gmail-connect.cmd` hoặc `./gmail-connect` trong terminal. Kết nối này chỉ có quyền đọc. Sau đó, chủ đọc thư bằng `/gmail`.
- Không yêu cầu chủ dán token, mật khẩu hay mã OAuth vào khung chat.

Nếu chủ chưa có câu trả lời, hãy dừng ở đây và ghi nhận rằng Gmail vẫn cần hoàn tất sau.

## Facebook

- Hỏi tên Page nếu chủ muốn khai báo. Không xin Page access token trong khung chat.
- Mặc định, câu trả lời trên Messenger phải gửi trong 24 giờ. Chỉ khi chủ nói rõ Meta đã duyệt quyền Human Agent cho ứng dụng của chủ, hãy chạy `.claude/run-factory setup-facebook --page <tên Page> --human-agent-approved`. Khi đó, câu trả lời chủ tự duyệt được gửi đến hết 7 ngày. Không tự đoán là đã được duyệt.
- Giải thích rằng khi chưa kết nối, Trợ lý chưa nhận được tin nhắn và chưa soạn được câu trả lời cho khách.
- Theo kế hoạch, Trợ lý sẽ kiểm tra tin mới từ Meta mỗi 15 phút khi máy đang bật, nhưng phần này chưa được xây dựng. Đừng nói với chủ rằng máy tính cá nhân không nhận được tin.
- Không thiết lập webhook và không làm phần Instagram.

## Quảng cáo

- Chủ lưu file CSV xuất từ Ads Manager vào `ads/`, rồi gõ `/ads-csv`.
- Không thay đổi ngân sách, bid hay trạng thái chiến dịch.
- Không xin token quảng cáo.

## Bắt đầu sử dụng

- Chủ cần cài Claude Code và đăng nhập tài khoản Pro. Nếu muốn dùng hạn mức của gói Pro, đừng đặt biến `ANTHROPIC_API_KEY`.
- Mặc định, Trợ lý ở chế độ thử nghiệm (`development`) và kill switch đang bật.
- Hiện tại Trợ lý chỉ gửi giả lập, và chủ phải duyệt từng bản.
- Để kiểm tra máy, dùng `.\doctor.cmd`, `./doctor` hoặc `/doctor`.
- Các skill hữu ích khác: `/gmail`, `/language`, `/ads-csv`, `/daily-report`, `/approval-queue`, `/kill-switch`, `/usage`.

## Những điều không được làm

- Không yêu cầu chủ mở trình duyệt để tìm bộ cài.
- Không tự đoán địa chỉ Gmail.
- Không xin token trong khung chat.
- Không đọc file `.env`.
- Không tự tắt kill switch.
- Không tự chuyển sang chế độ chính thức (`production`).
- Không đưa dữ liệu của chủ trong `knowledge`, `language`, `state`, `queue`, `drafts`, `logs` hay `reports` lên git.
