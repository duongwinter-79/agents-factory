# Mỗi loại việc cần chuẩn bị gì

Mỗi file ở đây là danh sách chuẩn bị cho một loại việc: cần kết nối dịch vụ nào, cần công cụ, tài liệu và thông tin gì. Đây không phải quy trình. Trợ lý vẫn tự chọn cách làm theo từng trường hợp, và thiếu một mục cũng không bị chặn: nó làm phần làm được rồi nói rõ còn cần gì.

Danh sách riêng của bạn nằm trong `knowledge/jobs/` trên máy, không được đưa lên git. File trùng tên với file ở đây thì được đọc tiếp theo sau file đó. File có tên mới là một loại việc mới. Trợ lý đề xuất, còn bạn đồng ý thì mới được ghi.

Riêng `chi-phi/` chứa danh sách giấy tờ của từng loại chi phí, và `tin-nhan/` chứa gợi ý cho từng loại tin nhắn. Mẫu của cả hai nằm ở cuối trang này.

## Mẫu

```markdown
# Tên loại việc

Dùng khi: chủ nhờ làm những việc gì.

## Cần có

- Kết nối: gmail, để đọc và gửi thư
- Cho phép gửi: khi việc này gửi hoặc thay đổi dữ liệu thật
- Thư mục: nơi chứa tài liệu của việc này
- Công cụ: phần mềm hoặc trang web phải dùng
- Tài liệu: file chủ phải đưa, và dạng file dùng được
- Thông tin: điều phải biết trước khi làm

## Có thì tốt

- Tài liệu: thứ giúp kết quả tốt hơn, nhưng không có vẫn làm được

## Ghi chú

- Kinh nghiệm rút ra sau những lần làm thật.
```

- Chương trình tự kiểm tra được ba loại: **Kết nối**, **Cho phép gửi** và **Thư mục**. Các mục còn lại do Trợ lý đối chiếu với việc đang làm.
- Sau `Kết nối:` là tên dịch vụ, rồi đến dấu phẩy và lý do. Các tên có sẵn là `gmail`, `google-drive`, `meta-ads` và `page-facebook`. Với dịch vụ khác, dùng tên hiện ở trang **Kết nối**.
- Tên file chỉ gồm chữ thường không dấu, số và dấu gạch ngang, ví dụ `bao-gia.md`.

## Danh sách giấy tờ trong `chi-phi/`

Mỗi loại chi phí có một file, ví dụ `chi-phi/xang-dau.md`. Danh sách bạn đã duyệt nằm trong `knowledge/jobs/chi-phi/` và **thay thế** danh sách dùng chung có cùng tên, thay vì đọc nối tiếp.

- Mỗi giấy tờ viết trên một dòng, dạng `- mã-giấy-tờ: mô tả`. Hóa đơn luôn dùng mã `hoa-don`.
- Chương trình tự thêm phiếu chi hoặc chứng từ ngân hàng, tùy cách trả tiền. Đừng ghi lại hai mục này, trừ loại có dòng `Cộng vào chi phí: không`.
- `Tra cứu:` là ngày danh sách dùng chung được tra lại. Hãy đổi ngày này mỗi khi đổi nội dung, vì Trợ lý dựa vào đó để hỏi lại chủ một lần.
- `Duyệt:` và `Theo bản tra cứu:` chỉ có trong danh sách của chủ.

## Gợi ý trong `tin-nhan/`

Mỗi trường hợp có một file, ví dụ `tin-nhan/hoi-y-kien-mau.md`, gồm dòng `Dùng khi:`, phần `## Nên có` và phần `## Nên tránh`. Hãy ghi điều nên nói, đừng viết lời mẫu dùng chung, vì mỗi chủ có cách nói riêng. Gợi ý của chủ nằm trong `knowledge/jobs/tin-nhan/` và **thay thế** file cùng tên.
