# Trợ lý bảo vệ bạn khi gửi tin như thế nào

Trang này giải thích những rủi ro Trợ lý đã ngăn được và những rủi ro vẫn còn.

## Khi nào Trợ lý được tự trả lời khách

Trợ lý chỉ tự trả lời ở chế độ chính thức (`production`), và phải thỏa mãn tất cả các điều kiện sau:

- Khách chỉ hỏi đúng một câu về giờ mở cửa, giá hoặc địa chỉ. Nếu tin nhắn có từ lạ, có số, có ý phủ định hoặc có thêm ý khác, Trợ lý sẽ chờ bạn duyệt chứ không tự đoán.
- Câu trả lời giống hệt mẫu đã duyệt, kèm thông tin hiện có trong `knowledge/`. Câu đã được chỉnh theo `/language` vẫn phải chờ duyệt. Nếu muốn câu đó được gửi tự động, bạn hãy sửa trực tiếp câu trả lời mẫu.
- Người nhận, cuộc trò chuyện và nội dung tin nhắn khớp với bản Trợ lý đã lưu trong `inbox/` khi đọc tin.
- Với Messenger, khách nhắn chưa quá 24 giờ. Sau đó, Meta chỉ cho người thật trả lời, nên tin phải chờ bạn duyệt.
- Tin nhắn đó chưa được trả lời, và Trợ lý chưa dùng hết số câu trả lời tự động trong ngày.
- Các file cấu hình đọc được bình thường.

Sau khi bỏ lời chào và những cụm từ có trong thông tin của bạn (như tên gói), phần còn lại của tin nhắn phải khớp trọn vẹn với một mẫu câu hỏi trong `QUESTIONS` hoặc `TOPICS` ở file `factory/classify.py`. Các mẫu này còn ít, nên thời gian đầu sẽ có nhiều tin phải chờ bạn duyệt.

Hiện chưa có mô hình AI nào tham gia soạn hay kiểm tra câu trả lời. Bước kiểm tra A5 chỉ đọc lại tin gốc theo các quy tắc cố định, không thay thế được một người kiểm tra thứ hai. Trợ lý chặn những con số và những lời hứa thường gặp (như miễn phí, giao hàng, bảo hành) khi `knowledge/` không nhắc đến. Tuy nhiên, các bước kiểm tra này chỉ so từng từ và từng con số, nên không phát hiện được:

- Giá viết bằng chữ, chẳng hạn “hai trăm nghìn”.
- Giá có thật nhưng ghi nhầm cho gói khác, hoặc giờ có thật nhưng ghi nhầm ngày.
- Ý trái ngược với thông tin của bạn, chẳng hạn “có giao hàng” trong khi `knowledge/` ghi “không giao hàng”.
- Lời hứa diễn đạt theo cách khác lạ.

Vì vậy, bạn hãy đọc kỹ trước khi duyệt.

## Cách duyệt một câu trả lời

Lệnh `.\approve.cmd` hoặc `./approve` hiện người nhận, nguyên văn tin nhắn của khách và nguyên văn câu trả lời, rồi yêu cầu bạn gõ mã của đúng bản đó. Mỗi lần duyệt chỉ gửi được một lần. Nếu bản nháp thay đổi, mã cũng thay đổi và bạn phải duyệt lại.

Sau khi bạn xem xong, lệnh này chuyển các bản đã duyệt cho send gate để gửi (hiện là gửi giả lập). Nếu kill switch đang bật, các bản đó được giữ lại. Khi bạn tắt kill switch và chạy lại `approve`, chúng sẽ được gửi mà không cần duyệt lại, trừ khi nội dung đã thay đổi hoặc không còn qua được các bước kiểm tra.

Nếu máy gặp sự cố giữa lúc gửi, Trợ lý sẽ không tự gửi lại bản đó và sẽ nhắc bạn trong lần chạy `approve` sau. Bạn cần vào Page kiểm tra xem tin đã đến chưa, rồi soạn bản mới nếu cần.

## Khi đọc Gmail

- Trợ lý chỉ xin Google quyền đọc thư, và địa chỉ Gmail MCP đang dùng không có công cụ gửi. Đây là lớp bảo vệ chính.
- File `.claude/settings.json` cấm tất cả các công cụ Gmail khác. Ngoài ra, hook `gmail-guard` chỉ cho phép tìm và đọc thư, kể cả khi sau này Google bổ sung công cụ mới. Nếu hook này không chạy được, thao tác sẽ bị chặn.
- Hook `gmail-capture` lưu nguyên văn nội dung Google trả về, nên Claude không phải gõ lại lời của khách.
- Mọi câu trả lời qua Gmail đều phải chờ bạn duyệt, kể cả ở chế độ chính thức. Các lần gửi giả lập qua Gmail không được tính vào điều kiện để chuyển sang chế độ chính thức.

Rủi ro vẫn còn: Claude phải đọc nội dung thư, nên một lá thư có ý đồ xấu vẫn có thể dụ Claude làm việc khác trong phiên đó. Khi đang chạy `/gmail`, đừng cho phép những lệnh bạn không hiểu rõ. Ngoài ra, hook không nhận ra được connector Gmail nào không có chữ “gmail” trong tên.

## Những gì chưa ngăn được

Muốn duyệt hoặc tắt kill switch, phải có người trực tiếp thao tác trong terminal. File `.claude/settings.json` cũng cấm Claude sửa `state/`, `logs/`, `inbox/` và `queue/approvals/`, đọc file `.env`, và chạy các lệnh duyệt, gửi, tắt kill switch hoặc chuyển chế độ. Hai lớp này giúp tránh nhầm lẫn và ngăn tin nhắn của khách dụ Trợ lý làm thay bạn.

Tuy nhiên, chúng **không phải là ổ khóa thật sự**. Bất kỳ chương trình nào chạy bằng tài khoản máy tính của bạn vẫn có thể sửa các file đó. Chính tài liệu của Claude Code cũng nói rằng quy tắc dành cho lệnh shell không phải là ranh giới bảo mật.

Vì vậy, trước khi gửi tin thật, token của Page phải được giao cho một chương trình riêng, chạy bằng một tài khoản máy tính khác. Chương trình đó sẽ tự kiểm tra xem bạn đã duyệt hay chưa, còn Claude không đọc được token và không tạo được xác nhận duyệt. Phần này chưa được xây dựng.

## Điều kiện để chuyển sang chế độ chính thức

Hiện chưa có lệnh dành cho chủ để chuyển chế độ, nên Trợ lý vẫn ở chế độ thử nghiệm. Khi phần này hoàn thiện, bước kiểm tra `promote-check` sẽ yêu cầu:

- Đã gửi giả lập ít nhất 5 bản khác nhau có sự duyệt của bạn, và mỗi loại câu trả lời tự động đã được thử ít nhất một lần. Chỉ tính những lần gửi đúng với câu trả lời mẫu hiện tại, và chỉ tính từ sau lần gần nhất có tin sai hoặc thiếu bước kiểm tra.
- Giờ mở cửa, giá và địa chỉ là thông tin thật, không còn là dữ liệu mẫu.
- Câu trả lời mẫu có chỗ để điền thông tin, và các file cấu hình không có lỗi.
- Đã thử gửi khi kill switch đang bật và khi chưa duyệt, và cả hai lần đều bị từ chối.

## Xem phần trăm hạn mức đã dùng

Claude Code cung cấp phần trăm hạn mức 5 giờ và 7 ngày thông qua `statusLine`. Nếu muốn Trợ lý đọc được số liệu này, hãy thêm đoạn sau vào `.claude/settings.local.json`:

```json
{
  "statusLine": { "type": "command", "command": ".claude/run-factory usage-record" }
}
```

Thiết lập này sẽ thay thế thanh trạng thái (status line) bạn đang dùng trong thư mục của Trợ lý. Số liệu chỉ có với các gói Pro, Max hoặc Ultra, và chỉ xuất hiện sau câu trả lời đầu tiên của phiên. Khi chưa có số liệu, Trợ lý ghi `usage not read`.

Trợ lý chưa đo được số token của từng lần chạy. Nếu muốn đặt giới hạn trong `state/limits.json`, hãy dùng `usage_percent_cap`. Nếu đặt `token_cap`, mọi câu trả lời đều phải chờ bạn duyệt. Nếu xóa file này, các giới hạn trở về mặc định, và báo cáo ngày sẽ nhắc bạn.
