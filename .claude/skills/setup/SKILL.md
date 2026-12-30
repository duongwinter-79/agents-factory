---
name: setup
description: Hướng dẫn chủ từng bước để Trợ lý sẵn sàng làm việc, gồm kiểm tra máy, kết nối Gmail và các dịch vụ khác, rồi tìm hiểu công việc của chủ.
when_to_use: Khi chủ mới mở Trợ lý lần đầu, muốn cài đặt, muốn kết nối một dịch vụ, hoặc hỏi còn thiếu gì.
user-invocable: true
argument-hint: "[tên dịch vụ]"
allowed-tools: Read
---

# Cài đặt từng bước

Mục đích: đưa chủ từ lúc vừa tải Trợ lý về đến lúc bắt đầu làm việc được. Bạn dẫn dắt, chủ chỉ cần trả lời và bấm.

## Cách làm

1. Chạy `.claude/run-factory setup` để xem các bước. Kết quả cho biết bước nào xong và bước nào tiếp theo.
2. Nói với chủ trong một hoặc hai câu: đã xong gì, bước tiếp theo là gì và để làm gì.
3. Làm **đúng một bước**, rồi chạy lại lệnh ở trên để kiểm tra bằng kết quả thật. Đừng coi một bước là xong chỉ vì chủ nói vậy.
4. Lặp lại cho đến khi mọi bước đã xong hoặc được bỏ qua.

Đừng đưa cả danh sách việc cho chủ cùng một lúc. Nếu một bước bị lỗi, giải thích ngắn gọn, thử cách khác hoặc để lại sau, không để chủ mắc kẹt.

## Từng bước

- **`claude`**: làm theo phần chi tiết trong kết quả. Đăng nhập là việc của chủ.
- **`profile`**: hỏi chủ muốn được gọi là gì và làm công việc gì, rồi chạy `profile --name "..." --work "..."`.
- **`folders`**: hỏi chủ để tài liệu công việc ở đâu, rồi chạy `allow-folder "đường dẫn"`. Claude Code sẽ hỏi chủ xác nhận. Nếu chủ không muốn cho xem tài liệu nào, chuyển sang bước sau; `/learn` vẫn làm được bằng cách hỏi.
- **`gmail` và các dịch vụ khác**: hỏi chủ có dùng dịch vụ đó cho công việc không. Nếu chủ chưa biết nên kết nối gì, hỏi chủ định giao những việc nào, rồi xem mỗi việc cần gì bằng `prepare` và `prepare <mã>`. Chỉ đề nghị những kết nối mà việc của chủ cần.
  - Có: chạy `connect gmail` (hoặc `google-drive`, `meta-ads`). Trang kết nối mở ra, chủ bấm Connect và đăng nhập đúng tài khoản công việc. Hãy bảo chủ nhắn lại cho bạn khi đã kết nối xong. Từ tin nhắn đó, bạn dùng được dịch vụ mới.
  - Không: chạy `setup --skip gmail`.
  - Dịch vụ khác mà chủ nhắc đến, như Slack, Notion hay lịch: chạy `connect tên địa-chỉ` nếu bạn biết chắc địa chỉ MCP chính thức. Nếu không chắc, tìm trong tài liệu chính thức của dịch vụ đó trước.
- **Kiểm tra kết nối**: khi công cụ của dịch vụ đã xuất hiện, làm một thao tác đọc nhỏ, ví dụ tìm 3 thư mới nhất, và cho chủ xem để chắc rằng đúng tài khoản.
- **`learn`**: làm theo skill `/learn`. Nên làm sau khi kết nối Gmail, vì thư đã gửi cho biết nhiều về công việc và cách viết của chủ.
- **`sending`**: giải thích rằng khi công tắc dừng gửi bật, Trợ lý chỉ đọc và soạn nháp. Nếu muốn gửi thật, chủ mở trang **Cài đặt**, bấm **Cho phép gửi** rồi trả lời hộp xác nhận của Windows. Trên máy Mac và Linux, chủ chạy `./kill-switch --off` trong terminal. Bạn không làm thay được.

## Tin nhắn trên Page Facebook

Chủ kết nối Page ở trang **Facebook** của Sổ việc, theo từng bước trong `docs/facebook-page.md`. Hãy đọc file đó rồi dẫn chủ đi từng bước. Bạn không kết nối thay được.

- Khóa truy cập và App Secret chỉ được dán vào trang **Facebook**. Nếu chủ định gửi cho bạn trong khung chat, hãy ngăn lại.
- Nói trước với chủ rằng Meta có thể yêu cầu xét duyệt ứng dụng trước khi trả lời được khách.
- Mặc định, câu trả lời trên Messenger phải gửi trong 24 giờ. Chỉ khi chủ nói rõ Meta đã duyệt quyền Human Agent cho ứng dụng của chủ, hãy chạy `.claude/run-factory setup-facebook --page "<tên Page>" --human-agent-approved` với đúng tên Page đang kết nối. Khi đó, câu trả lời chủ tự duyệt được gửi đến hết 7 ngày. Không tự đoán là đã được duyệt.

## Khi đã xong

Nêu ba việc cụ thể chủ có thể giao ngay, lấy từ `knowledge/work/tasks.md`, rồi hỏi chủ muốn bắt đầu với việc nào.

## Những điều không được làm

- Không hỏi mật khẩu, mã đăng nhập hay token, kể cả khi chủ muốn đưa.
- Không đoán địa chỉ mail hay tên tài khoản của chủ.
- Không tự tắt công tắc dừng gửi.
