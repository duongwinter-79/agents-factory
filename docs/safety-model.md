# Lớp bảo vệ khi gửi

Trang này nói Trợ lý chặn được gì, và chưa chặn được gì.

## Khi nào Trợ lý được tự gửi

Chỉ ở production, và chỉ khi tất cả đúng:

- Tin khách hỏi đúng một câu về giờ, giá, hoặc địa chỉ. Tin có từ lạ, có số, hoặc có thêm ý khác thì chờ chủ. Trợ lý không đoán.
- Câu trả lời giống hệt template cộng với dữ kiện đang có trong `knowledge/`. Câu đã chỉnh theo `/language` thì chờ chủ. Muốn tự gửi câu đó thì chủ sửa template.
- Tin đó chưa được trả lời, và còn hạn mức trong ngày.
- File cấu hình đọc được.

Danh sách từ quen nằm ở `FILLER` trong `factory/classify.py`. Danh sách ngắn nên lúc đầu nhiều tin sẽ chờ chủ.

Chưa có model nào soạn hay soát tin. Cổng A5 là máy đọc lại tin gốc theo luật cố định, không phải một người soát thứ hai. Giá viết bằng chữ, như "hai trăm nghìn", chưa kiểm được. Chủ đọc kỹ khi duyệt.

## Chủ duyệt

`approve.cmd` hoặc `./approve` hiện nguyên văn người nhận, tin khách, và câu trả lời, rồi hỏi mã của đúng bản đó. Mỗi lần duyệt gửi được một lần. Nháp đổi thì mã đổi.

Nếu máy hỏng giữa lúc gửi, bản đó không tự gửi lại. Chủ kiểm trên Page rồi soạn bản mới.

## Đọc Gmail

- Quyền xin từ Google chỉ là đọc, và địa chỉ MCP không có tool gửi. Đây là lớp chặn chính.
- `.claude/settings.json` cấm mọi tool Gmail khác. Hook `gmail-guard` chỉ cho tìm và đọc thread, kể cả khi Google thêm tool mới. Hook không chạy được thì lệnh bị chặn.
- Hook `gmail-capture` lưu nguyên văn thread Google trả về. Claude không gõ lại nội dung khách.
- Mọi trả lời Gmail chờ chủ, kể cả ở production. Gửi thử Gmail không được tính là bằng chứng để promote.

Chưa chặn được: Claude vẫn đọc nội dung thư, nên thư xấu có thể dụ Claude làm việc khác trong phiên. Đừng cho phép lệnh lạ khi đang chạy `/gmail`. Connector Gmail có tên không chứa chữ gmail thì hook không thấy.

## Chưa chặn được

Duyệt và tắt kill switch cần terminal có người ngồi. `.claude/settings.json` cũng cấm Claude sửa `state/`, `logs/`, và `queue/approvals/`. Hai lớp này chặn nhầm lẫn và chặn tin khách dụ Trợ lý làm thay.

Chúng **không phải khóa**. Chương trình chạy cùng tài khoản máy với chủ vẫn sửa được các file đó. Tài liệu Claude Code cũng nói rule cho lệnh shell không phải ranh giới bảo mật.

Vì vậy, trước khi gửi thật, token Page phải nằm ở một tiến trình khác, chạy bằng tài khoản máy khác. Tiến trình đó tự kiểm approve. Claude không đọc được token và không ghi được approve. Phần này chưa làm.

## Trước khi lên production

Lệnh `promote-check` đòi:

- Ít nhất 5 bản khác nhau đã gửi có duyệt, và mỗi loại tự gửi đã thử ít nhất một lần.
- Giờ, giá, địa chỉ không còn là dữ kiện mẫu.
- Template có chỗ điền dữ kiện. Cấu hình không lỗi.
- Kill switch và gửi khi chưa duyệt đều đã thử và bị từ chối.

## Đọc phần trăm usage

Claude Code đưa phần trăm cửa sổ 5 giờ và 7 ngày cho lệnh `statusLine`. Muốn Trợ lý đọc, chủ thêm vào `.claude/settings.local.json`:

```json
{
  "statusLine": { "type": "command", "command": ".claude/run-factory usage-record" }
}
```

Lệnh này thay status line đang dùng trong thư mục trợ lý. Số chỉ có với gói Pro, Max, hoặc Ultra, sau câu trả lời đầu tiên của phiên. Chưa có số thì Trợ lý ghi `usage not read`.
