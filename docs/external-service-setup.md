# Hướng dẫn chủ máy: cài và nối Trợ lý

Hướng dẫn này dành cho chủ máy. Không cần biết lập trình.

Trợ lý là công cụ trên máy của bạn. Bạn gõ lệnh trong terminal, hoặc gõ skill trong Claude Code.

Terminal là cửa sổ để gõ lệnh. Trên Windows, mở PowerShell hoặc Command Prompt. Trên máy Mac, mở Terminal.

Claude Code là chương trình chat trên máy. Skill là lệnh bắt đầu bằng dấu `/`, ví dụ `/setup`.

Mục tiêu: Trợ lý nhận tin khách trên Page Facebook và soạn câu trả lời. Hướng dẫn này nói cách cài, cách nối Gmail nếu bạn cần, và cách Meta bắt nối để Trợ lý nhận tin.

Hướng dẫn này không gồm Instagram.

## Việc cần nhớ

1. Không dán mật khẩu vào chat.
2. Không dán token vào chat. Token là mã bí mật để vào tài khoản.
3. Không dán client secret vào chat.
4. Không dán mã đăng nhập vào chat.
5. Bí mật ở lại máy bạn. Không đưa lên git. Git là nơi lưu mã nguồn dùng chung.
6. Thư mục `connectors/` chỉ ghi tên tài khoản. Không ghi token vào đó.
7. Trợ lý hiện chỉ gửi giả. Gửi giả nghĩa là máy ghi nhận đã gửi, nhưng không gửi ra Facebook.
8. Ở chế độ đang xây, bạn phải đồng ý đúng bản nháp trước khi gửi giả.
9. Kill switch đang bật. Kill switch là công tắc dừng gửi. Khi bật, Trợ lý không gửi.
10. Hộp Gmail việc chưa có sẵn. Bạn tự nêu địa chỉ. Không đoán địa chỉ.
11. Meta không có bước đóng gói Trợ lý thành một gói để cài trong Meta Business. Tài liệu Meta không mô tả gói đó.

Nếu một bước bảo mở trình duyệt, đó là vì bạn phải tự đăng nhập, hoặc vì việc đó chỉ làm được trên trang của Google hoặc Meta. Không mở trình duyệt để tìm bộ cài Trợ lý.

---

## 1. Cài Trợ lý

Mở terminal. Vào thư mục trợ lý.

Windows:

```bat
setup.cmd
```

Máy Mac hoặc máy khác:

```bash
./setup
```

`setup` hỏi ngành, đối tượng, giọng nói, Gmail nếu bạn muốn nêu, và tên Page nếu bạn muốn nêu. Để trống nếu chưa biết. Không gõ mật khẩu. Không gõ token.

Rồi kiểm tra máy.

Windows:

```bat
doctor.cmd
```

Máy Mac hoặc máy khác:

```bash
./doctor
```

`doctor` không in mật khẩu hay token. Đọc phần “Còn thiếu”.

Trong Claude Code:

- `/setup` — chạy cùng việc với lệnh setup
- `/doctor` — chạy cùng việc với lệnh doctor
- `/language` — hỏi cách nói tiếng Việt của bạn
- `/approval-queue` — xem việc chờ bạn, rồi đồng ý hoặc từ chối
- `/kill-switch` — xem công tắc dừng gửi
- `/daily-report` — tạo hoặc mở báo cáo ngày
- `/usage` — xem mức dùng Claude Code
- `/ads-csv` — đọc file CSV quảng cáo, nếu bạn đã để file vào `ads/`

Nếu setup báo máy thiếu bộ chạy nội bộ, chạy đúng một lệnh sau. Bộ chạy nội bộ là phần mềm Trợ lý cần để khởi động. Bạn không cần học phần mềm đó.

Windows:

```bat
winget install --id Python.Python.3.12 -e
```

Máy Mac:

```bash
brew install python
```

Máy Linux:

```bash
sudo apt-get install -y python3
```

Sau khi cài xong, chạy lại `setup.cmd` hoặc `./setup`.

### 1.1 Cài Claude Code nếu máy chưa có

1. Gõ `claude --version`.
2. Nếu màn hình hiện số phiên bản, máy đã có Claude Code.
3. Nếu máy báo không tìm thấy lệnh, cài bằng một lệnh đúng loại máy.

Windows, PowerShell:

```powershell
irm https://claude.ai/install.ps1 | iex
```

Windows, Command Prompt:

```bat
curl -fsSL https://claude.ai/install.cmd -o install.cmd && install.cmd && del install.cmd
```

Hoặc trên Windows:

```bat
winget install Anthropic.ClaudeCode
```

Máy Mac:

```bash
curl -fsSL https://claude.ai/install.sh | bash
```

Hoặc trên máy Mac:

```bash
brew install --cask claude-code
```

4. Đóng terminal. Mở terminal mới. Gõ lại `claude --version`.
5. Gõ `claude`. Lần đầu, trình duyệt mở trang đăng nhập. Trình duyệt mở ở đây vì bạn phải tự đăng nhập tài khoản Pro.
6. Đăng nhập tài khoản Pro.
7. Không đặt biến `ANTHROPIC_API_KEY` nếu bạn muốn dùng gói Pro. Doctor sẽ báo nếu biến này đang bật.

Chưa kiểm trên máy: cài Claude Code và đăng nhập Pro trên máy bạn.

---

## 2. Nối Gmail, chỉ nếu bạn cần mail việc

Chưa nêu hộp Gmail thì chưa nối. Chỉ một hộp việc. Không nối mail cá nhân.

Đường Trợ lý dùng: Gmail MCP của Google. MCP là cầu nối để Claude Code đọc hộp thư sau khi bạn đăng nhập.

Đường Trợ lý không dùng: connector Gmail trên trang claude.ai. Ở chế độ Auto, Claude có thể gửi mail mà không hỏi bạn.

1. Chạy `setup.cmd` hoặc `./setup`.
2. Khi hỏi hộp Gmail việc, gõ đúng địa chỉ. Dạng địa chỉ là `tên@miền`.
3. Không gõ mật khẩu Gmail.
4. Tạo quyền trên Google Cloud. Trình duyệt mở ở đây vì Google bắt tạo quyền trên trang Google Cloud.
5. Đăng nhập đúng hộp việc.
6. Bật Gmail API và Gmail MCP API.
7. Tạo OAuth client. Chọn mục **Use this client for an AI-powered agent**. Nếu bỏ mục này, lần đăng nhập sau sẽ báo lỗi `invalid token`.
8. Redirect URI với Claude Code là `http://localhost:8080/callback` nếu bạn dùng cổng `8080`.
9. Không dùng địa chỉ `https://claude.ai/api/mcp/auth_callback`. Địa chỉ đó dành cho Claude trên web.
10. Copy Client ID. Giữ Client secret trên máy. Không dán secret vào chat.
11. Trong terminal, tại thư mục trợ lý, gõ:

```bash
claude mcp add --transport http --scope user --client-id YOUR_CLIENT_ID --client-secret --callback-port 8080 gmail https://gmailmcp.googleapis.com/mcp/v1
```

Thay `YOUR_CLIENT_ID` bằng Client ID. Khi máy hỏi secret, gõ vào ô bị che.

12. Gõ `claude mcp list`. Nếu dòng `gmail` hiện `Needs authentication`, gõ `claude mcp login gmail`.
13. Trình duyệt mở trang Google. Chọn đúng hộp việc.
14. Hỏi Claude Code tìm một thư đã gửi. So người gửi với hộp bạn đã nêu. Nếu khác, gõ `claude mcp logout gmail` và đăng nhập lại.
15. Trong phiên mail, chọn chế độ Manual. Không chọn Always allow cho gửi, trả lời, chuyển tiếp, xóa, hoặc spam.

Nối Gmail xong vẫn chưa có nghĩa Trợ lý được gửi mail thật. Trợ lý hiện vẫn gửi giả.

Google chưa viết đủ bước Gmail MCP cho Claude Code trên Windows. Các bước trên chưa kiểm trên máy bạn.

Link để đọc thêm:

- https://developers.google.com/workspace/gmail/api/guides/configure-mcp-server
- https://code.claude.com/docs/en/mcp

---

## 3. Nối Facebook để Trợ lý nhận tin khách

Page là trang Facebook của việc bạn làm. Messenger là tin nhắn của Page.

Khách phải nhắn trước. Page không tự nhắn người chưa từng nhắn. Thời gian trả lời thường là 24 giờ. Nếu khách nhắn từ quảng cáo Click-to-Messenger, cửa sổ có thể tới 7 ngày.

### 3.1 Meta bắt gì

Tài liệu Messenger Platform nói đường nhận tin là webhook. Webhook là địa chỉ web công khai. Meta gửi tin khách tới địa chỉ đó.

Địa chỉ đó phải dùng HTTPS. Chứng chỉ bảo mật phải hợp lệ. Chứng chỉ tự tạo không được chấp nhận. Máy chủ phải trả lời Meta trong 5 giây. Máy nhà bạn không có địa chỉ công khai đó. Vì vậy máy nhà không nhận được tin Meta đẩy tới.

Meta không có màn hình để đóng gói Trợ lý rồi cài vào Meta Business. Không có bước “upload gói Trợ lý”.

Màn hình Meta có thật, sau khi đã có ứng dụng Messenger:

1. App Dashboard, phần Messenger API Setup: ô **Callback URL** và **Verify token**, rồi nút **Connect** để gắn Page.
2. Page Settings, **Page Setup**, **Advanced Messaging**, **Connected apps**.
3. Meta Business Suite, **Settings**, **Conversation routing**.

Conversation routing dùng khi Page đã có ứng dụng nhắn tin nối qua Messenger API. Nó không thay bước tạo ứng dụng và webhook.

### 3.2 Các bước chủ làm trên trang Meta

Chưa kiểm trên máy: tạo ứng dụng Meta và gắn Page của bạn.

1. Mở trình duyệt. Trình duyệt mở ở đây vì Meta bắt tạo ứng dụng trên trang nhà phát triển.
2. Vào https://developers.facebook.com/apps/creation/
3. Đặt tên ứng dụng. Điền email.
4. Chọn mục đích **Engage with customers on Messenger**. Mục đích đã chọn thì không gỡ được.
5. Trong App Dashboard, mở mục đích đó. Quyền bắt buộc gồm `pages_messaging`, `pages_show_list`, `pages_manage_metadata`, `business_management`, và `public_profile`.
6. Ở **Configure webhooks**, điền Callback URL và Verify token. Callback URL phải là địa chỉ HTTPS công khai, chứng chỉ hợp lệ.
7. Ở **Generate access tokens**, bấm **Connect**. Đăng nhập Facebook bằng tài khoản quản lý Page. Chọn đúng Page. Bấm tiếp.
8. Bấm **Add Subscriptions**. Chọn trường `messages`. Bấm **Confirm**.
9. Công bố ứng dụng trên App Dashboard. Tài liệu webhook yêu cầu ứng dụng đã được công bố. Để công bố, Meta đòi biểu tượng ứng dụng, đường dẫn chính sách quyền riêng tư, và đường dẫn xóa dữ liệu.
10. Không copy token vào chat. Nếu màn hình hiện token, giữ token trên máy. Không đưa lên git.
11. Người cấp quyền phải được làm việc nhắn tin trên Page.

Standard Access chỉ nhận tin từ người có vai trò trên ứng dụng: quản trị, nhà phát triển, hoặc người thử.

Advanced Access mới nhận tin khách thật, người không có vai trò trên ứng dụng. Advanced Access cần App Review. Nếu ứng dụng dùng cho người không có vai trò trên ứng dụng, còn cần xác minh doanh nghiệp.

Câu “chỉ dùng cho Page của mình” không có nghĩa là đã đọc được tin khách thật khi ứng dụng còn Standard Access.

Nếu sau này nộp ứng dụng, chọn loại trả lời có người tham gia, hoặc trả lời tay. Loại tự động hoàn toàn phải trả lời mọi tin khách trong 30 giây. Trợ lý chưa có máy chủ webhook, nên chưa làm được loại đó.

### 3.3 Tin khách được trả lời thế nào, khi đã nối

Tài liệu Meta mô tả đường này. Trợ lý chưa chạy đường này.

1. Khách nhắn Page.
2. Meta gửi thông báo tới Callback URL của ứng dụng.
3. Ứng dụng đọc nội dung tin.
4. Ứng dụng soạn câu trả lời.
5. Ứng dụng gửi câu trả lời bằng Send API, trong thời gian trả lời, bằng token của Page.
6. Ở chế độ đang xây, bạn vẫn phải đồng ý đúng bản nháp.
7. Kill switch bật thì Trợ lý không gửi.

Máy nhà chưa có Callback URL. Chủ chưa hoàn tất được bước webhook trên máy nhà. Việc đó cần một địa chỉ HTTPS công khai và chứng chỉ hợp lệ. Trợ lý chưa có máy chủ đó. Trợ lý chưa lưu token Page. Trợ lý chưa gọi Send API. Gửi hiện vẫn là gửi giả.

### 3.4 Ghi chú tạm: dán chat

Dán chat không phải đường chính.

Khi webhook chưa có, bạn có thể lưu một file `.txt` vào `inbox/`, rồi gõ `paste.cmd`, `./paste`, hoặc `/paste`. Trợ lý soạn nháp vào `drafts/` và đưa việc vào `/approval-queue`. Bạn vẫn tự gửi trên Inbox nếu muốn khách nhận tin ngay.

---

## 4. Tin tự động của Meta, và Meta Business Agent

Hai việc này của Meta. Không phải Trợ lý.

### 4.1 Tin tự động có sẵn trên Inbox

Làm trên máy tính.

1. Mở Meta Business Suite. Trình duyệt mở vì Inbox nằm trên trang Meta.
2. Chọn đúng doanh nghiệp.
3. Mở Inbox.
4. Bấm **Automations**.
5. Bấm **Create automation**.
6. Chọn một mẫu, hoặc **Start from scratch**.
7. Lưu. Bật hoặc tắt bằng **Status**.

Mẫu gồm tin chào, tin báo vắng, câu hỏi thường gặp, địa chỉ, giờ mở cửa, từ khóa. Đây là câu soạn sẵn của Meta. Không phải Trợ lý đọc file kiến thức của bạn.

Chưa kiểm trên máy: tạo automation trên tài khoản Meta của bạn.

### 4.2 Meta Business Agent

Meta Business Agent là công cụ AI của Meta. Không phải Trợ lý. Tính năng có thể chưa mở cho tài khoản bạn.

1. Mở Meta Business Suite trên máy tính.
2. Page phải bật nhắn tin.
3. Bấm **All tools**.
4. Bấm **Meta Business Agent**.
5. Làm các bước trên màn hình.
6. Hội thoại đang được Meta Business Agent trả lời hiện nhãn **Business Agent responding**.

Khi Meta Business Agent đang giữ hội thoại, ứng dụng khác không trả lời như bình thường. Bạn chọn ai trả lời trước tại **Connected apps** hoặc **Conversation routing**.

Chưa kiểm trên máy: bật Meta Business Agent trên Page của bạn.

---

## 5. Số liệu quảng cáo

Trợ lý chỉ đọc số. Không đổi ngân sách. Không đổi giá thầu. Không đổi chiến dịch. Không cần token quảng cáo cho bước CSV.

1. Trong Ads Manager, bấm **Reports**, rồi **Export table data**, chọn **CSV**.
2. Để file vào thư mục `ads/`.
3. Windows: gõ `ads-csv.cmd`. Máy Mac: gõ `./ads-csv`. Hoặc gõ `/ads-csv`.
4. Mở kết quả tiếng Việt trong `reports/ads/`.

File mẫu `samples/ads/meta-ads-manager.csv` chỉ để xem dạng bảng.

Đọc số trực tiếp từ Meta chưa nối. Nếu sau này nối, chỉ xin quyền `ads_read`. Không xin `ads_management`.

Chưa kiểm trên máy: xuất CSV từ tài khoản Ads Manager của bạn.

---

## 6. Việc Trợ lý chưa làm được

1. Chưa có máy chủ webhook. Máy nhà không nhận tin Meta đẩy tới.
2. Chưa có chỗ lưu token Page.
3. Chưa gọi Send API. Gửi Facebook vẫn là gửi giả.
4. Chưa đọc tin khách thật.
5. Kill switch vẫn chặn gửi.
6. Ở chế độ đang xây, mọi gửi vẫn cần bạn đồng ý đúng bản nháp.
7. Video chưa có lệnh, chưa có skill.

Link để đọc thêm:

- https://developers.facebook.com/documentation/business-messaging/messenger-platform/overview
- https://developers.facebook.com/documentation/business-messaging/messenger-platform/create-an-app
- https://developers.facebook.com/documentation/business-messaging/messenger-platform/webhooks
- https://developers.facebook.com/documentation/business-messaging/messenger-platform/conversation-routing
- https://developers.facebook.com/documentation/business-messaging/messenger-platform/policy
- https://www.facebook.com/business/help/834508185328904
- https://www.facebook.com/business/help/415420934987251
