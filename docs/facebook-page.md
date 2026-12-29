# Kết nối Page Facebook

Trang này dành cho người cài đặt. Bạn làm các bước dưới đây một lần, ngay trên máy của chủ Page. Sau đó, chủ Page chỉ cần dùng trang **Facebook** trong Sổ việc.

> **Chưa kiểm chứng:** phần này đã được thử với một máy chủ đóng vai Facebook, chưa được thử với Page thật. Vì vậy, hãy đi đúng thứ tự và chỉ cho tự trả lời khi các bước thử đã ổn.

## Điều cần biết trước

- **Có thể phải chờ Meta xét duyệt.** Tài liệu của Meta chưa thống nhất: có trang nói ứng dụng dùng cho Page của chính mình thì không cần xét duyệt, có trang nói phải được duyệt mới đọc được tin của khách. Khi chưa được duyệt, ứng dụng có thể chỉ làm việc với những người có vai trò trong ứng dụng. Bước 5 cho bạn biết Page của bạn thuộc trường hợp nào.
- **Trợ lý chỉ đọc tin khi máy đang bật và Trợ lý đang mở.** Mặc định, nó đọc tin mới mỗi 15 phút. Bạn chọn được mỗi 5 phút hoặc mỗi 1 phút.
- **Trợ lý chỉ đọc những gì khách viết sau khi kết nối.** Tin cũ vẫn nằm trên Page để bạn tự trả lời.

## Bước 1. Chuẩn bị

1. Cài Trợ lý trên máy của chủ Page bằng `.\setup.cmd`, rồi mở Sổ việc.
2. Giữ nguyên trạng thái chặn gửi. Bạn sẽ cho phép gửi ở bước 6.
3. Đăng nhập Facebook trên máy đó bằng tài khoản có toàn quyền với Page.
4. Trong Meta Business Suite, mở **Inbox** rồi **Automations**, và tắt các tin nhắn tự động. Nếu có **Meta Business Agent**, hãy tắt luôn. Khi Meta đã tự trả lời, Trợ lý coi như khách đã được trả lời và sẽ bỏ qua tin đó.

## Bước 2. Tạo ứng dụng trên trang của Meta

1. Mở https://developers.facebook.com/apps/creation/, đặt tên cho ứng dụng và điền email.
2. Chọn mục đích sử dụng liên quan đến Messenger (**Engage with customers on Messenger**) và mục đích quản lý Page. Meta đôi khi đổi tên các mục này.
3. Trong phần quyền của ứng dụng, thêm đủ các quyền sau:

| Quyền | Dùng để |
|---|---|
| `pages_show_list` | thấy Page của bạn |
| `pages_messaging` | đọc và trả lời tin nhắn |
| `pages_manage_metadata` | đọc danh sách cuộc trò chuyện |
| `pages_read_engagement` | đọc nội dung trên Page |
| `pages_read_user_content` | đọc bình luận của khách |
| `pages_manage_engagement` | trả lời bình luận |
| `pages_manage_posts` | đăng bài |
| `business_management` | cần khi Page thuộc một tài khoản doanh nghiệp |

Nếu chỉ cần tin nhắn, bạn có thể bỏ ba quyền về bình luận và đăng bài. Khi đó, Sổ việc sẽ báo rằng chưa đọc được bình luận.

## Bước 3. Lấy khóa truy cập

1. Mở https://developers.facebook.com/tools/explorer/ và chọn đúng ứng dụng vừa tạo.
2. Thêm các quyền ở bảng trên, rồi bấm nút tạo khóa của người dùng (**User Token**).
3. Khi Facebook hỏi, chọn đúng Page và đồng ý.
4. Để trang này mở. Ở một thẻ khác, mở phần cài đặt cơ bản của ứng dụng để xem **App ID** và **App Secret**.

Khóa và App Secret quan trọng như mật khẩu. Đừng gửi chúng qua tin nhắn, đừng lưu vào file và đừng dán vào trang **Trò chuyện**.

## Bước 4. Kết nối trong Sổ việc

1. Mở trang **Facebook** trong Sổ việc.
2. Dán khóa, App ID và App Secret vào đúng ô, rồi bấm **Kết nối**.
3. Nếu tài khoản có nhiều Page, hãy chọn một Page.

Sổ việc đổi khóa đó lấy khóa dùng lâu dài của riêng Page, rồi chỉ giữ lại khóa của Page. App Secret không được lưu. Nếu bạn để trống App ID và App Secret, khóa có thể hết hạn sau vài giờ.

Nếu Sổ việc báo còn thiếu quyền, hãy quay lại bước 2 và 3 để thêm, rồi ngắt kết nối và kết nối lại.

## Bước 5. Thử đọc tin

Hãy viết trước ít nhất một câu trả lời ở trang **Trả lời**, ví dụ cho câu “Shop có giao hàng tận nơi không?”.

1. **Thử với người có vai trò trong ứng dụng.** Dùng một tài khoản Facebook khác, đã được thêm vào phần vai trò (**App roles**) của ứng dụng. Từ tài khoản đó, nhắn cho Page đúng câu bạn vừa viết sẵn.
2. Trong Sổ việc, bấm **Đọc tin mới ngay**. Tin phải hiện ở phần **Chờ bạn trả lời**, kèm câu trả lời của bạn.
3. **Thử với người bình thường.** Nhờ một người không có vai trò gì trong ứng dụng nhắn cho Page, rồi đọc tin lại.

Nếu tin của người bình thường không hiện ra, hoặc Sổ việc báo ứng dụng cần được Meta xét duyệt, thì bạn phải nộp **App Review** để xin Advanced Access cho các quyền ở bước 2. Trong lúc chờ, chủ Page vẫn trả lời khách trên Page như trước.

Khi nộp, hãy chọn loại trả lời có người tham gia. Loại tự động hoàn toàn phải trả lời mọi tin trong vòng 30 giây, và Trợ lý không làm như vậy.

> **Chưa kiểm chứng:** nếu ứng dụng chưa được công bố, bài đăng và bình luận gửi qua ứng dụng có thể chỉ hiện với người có vai trò trong ứng dụng. Sau bài đăng đầu tiên, hãy xem Page bằng một tài khoản khác.

## Bước 6. Thử trả lời

1. Bấm **Cho phép gửi**, rồi xác nhận trong hộp của Windows.
2. Mở một tin đang chờ, đọc lại câu trả lời, bấm **Gửi** rồi **Gửi ngay**.
3. Mở Page để chắc rằng khách đã nhận được đúng câu đó.

Trước mỗi lần gửi, Sổ việc đọc lại cuộc trò chuyện. Nếu khách vừa nhắn thêm, hoặc đã có người trả lời trên Page, câu đó không được gửi.

## Bước 7. Cho tự trả lời

Phần **Tự trả lời** ở trang **Facebook** cho biết còn thiếu gì. Bạn cần:

- Duyệt và gửi 5 câu trả lời khác nhau cho khách thật. Bài đăng cũng được tính.
- Có ít nhất một lần câu trả lời viết sẵn bị giữ lại vì bạn đang chặn gửi. Nếu làm đúng thứ tự ở bước 5, bạn đã có mục này.
- Có ít nhất một lần câu trả lời viết sẵn được giữ lại để chờ bạn duyệt. Mục này tự có khi một khách hỏi câu viết sẵn sau bước 6.
- Thay hết thông tin của cửa hàng mẫu trong **Hiểu biết**.

Khi đủ, nút **Cho phép tự trả lời** hiện ra. Bấm nút đó rồi xác nhận trong hộp của Windows. Trên máy Mac và Linux, chủ chạy `python3 -m factory promote` trong terminal, tại thư mục của Trợ lý.

Từ lúc đó, Trợ lý tự gửi câu trả lời khi có đủ các điều kiện sau:

- Khách hỏi đúng câu bạn đã viết sẵn, không kèm ý nào khác.
- Bạn đã duyệt và gửi câu trả lời đó một lần, đúng lời văn hiện tại.
- Khách nhắn chưa quá 24 giờ, và hôm đó chưa hết 30 câu tự động.

Mọi tin khác vẫn chờ bạn. Bài đăng luôn chờ bạn.

## Khi có vấn đề

| Bạn thấy | Cách xử lý |
|---|---|
| Khóa đã hết hạn hoặc bị thu hồi | Làm lại bước 3 và 4. Việc này thường xảy ra khi chủ tài khoản đổi mật khẩu Facebook. |
| Ứng dụng thiếu quyền hoặc cần xét duyệt | Xem lại bước 2 và bước 5. |
| Quá thời hạn trả lời | Đã quá 24 giờ. Hãy trả lời trên Page, hoặc xin quyền **Human Agent** theo `docs/external-service-setup.md`. |
| Chưa rõ Facebook đã nhận hay chưa | Mở Page để kiểm tra. Trợ lý không tự gửi lại, để khách không nhận hai lần. |
| Có câu tự trả lời bị sai | Ở phần **Đã gửi gần đây**, bấm **Câu này sai**. Trợ lý ngừng tự trả lời ngay. Hãy tự nhắn lại cho khách và sửa câu đó ở trang **Trả lời**. |
| Muốn dừng tất cả | Bấm **Dừng gửi** ở trang **Cài đặt**. |

Muốn ngừng dùng, bấm **Ngắt kết nối** ở cuối trang **Facebook**, rồi gỡ ứng dụng trong phần cài đặt của tài khoản Facebook. Nếu máy bị mất, hãy gỡ ứng dụng ngay để khóa trên máy đó hết tác dụng.

## Khóa của Page được giữ thế nào

Trên Windows, khóa được mã hóa bằng chính tài khoản Windows của bạn. Người khác chép file đó đi thì không dùng được. Tuy nhiên, một chương trình chạy bằng tài khoản Windows của bạn vẫn có thể mở được khóa. Trên máy Mac và Linux, khóa chưa được mã hóa, chỉ có tài khoản của bạn đọc được file. Phần **Những gì chưa ngăn được** trong `docs/safety-model.md` nói rõ hơn.
