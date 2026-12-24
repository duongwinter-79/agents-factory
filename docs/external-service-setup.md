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

Đường Trợ lý không dùng: connector Gmail trên trang claude.ai. Connector đó có quyền gửi. Trong thư mục này, Trợ lý chặn tool Gmail không phải của đường trên khi tên tool có chữ gmail. Nếu bạn đã nối connector đó thì tắt nó trong phiên này.

Trợ lý chỉ xin quyền đọc (`gmail.readonly`), và dùng địa chỉ `https://gmailmcp.googleapis.com/mcp/v1self`, nơi Google không đặt tool gửi, trả lời, chuyển tiếp.

### 2.1 Nêu hộp việc

Chạy `setup.cmd` hoặc `./setup`. Khi hỏi hộp Gmail việc, gõ đúng địa chỉ, dạng `tên@miền`. Không gõ mật khẩu.

### 2.2 Tạo Client ID trên trang Google

Trình duyệt mở ở đây vì Google chỉ cho tạo quyền trên trang của họ. Đăng nhập bằng đúng hộp việc.

1. Mở trang tạo nhanh cho một người dùng: https://console.cloud.google.com/auth/overview/personal?apis=ws,wsmcp,tasksmcp&clientType=web&isAgent=true
2. Chọn hoặc tạo project.
3. Đặt tên. Loại ứng dụng để **Web application**.
4. Ở **Authorized redirect URIs**, bấm **Add URI**, gõ `http://localhost:8080/callback`. Google ghi địa chỉ `https://claude.ai/api/mcp/auth_callback` cho Claude trên web. Claude Code trên máy không dùng địa chỉ đó.
5. Kiểm mục **Use this client for an AI-powered agent** đang được chọn.
6. Đọc và đồng ý chính sách của Google nếu bạn chấp nhận, rồi bấm **Continue**.
7. Giữ trang có Client ID và Client secret. Không dán secret vào chat.

Hộp Google Workspace của công ty có thể bị quản trị viên chặn bước này. Khi đó hỏi quản trị viên.

### 2.3 Nối

Trong terminal, tại thư mục trợ lý, chạy `gmail-connect.cmd` hoặc `./gmail-connect`.

1. Dán Client ID.
2. Claude Code hỏi Client secret vào ô bị che. Dán vào đó.
3. Trình duyệt mở trang Google. Chọn đúng hộp việc. Trang chỉ được xin quyền xem thư. Nếu thấy xin quyền gửi hay xóa thì dừng.

Báo `gmail` đã tồn tại thì gõ `claude mcp remove gmail` rồi chạy lại. Mở lại Claude Code sau khi nối.

### 2.4 Dùng

Gõ `/gmail`. Trợ lý tìm thư mới, đọc, lưu nguyên văn trên máy bạn, không đưa lên git, và soạn nháp vào hàng chờ. Bạn duyệt bằng `approve.cmd` hoặc `./approve`. Nội dung thư đi qua Claude để tóm tắt.

Trợ lý bỏ qua và nói lý do khi: thư cuối là của bạn, thư tự động, thư không gửi tới hộp đã nêu, hoặc thread dài hơn 50.000 ký tự. Trợ lý chưa đọc file đính kèm.

Trợ lý chưa gửi mail thật. Duyệt xong vẫn chỉ gửi giả.

### 2.5 Khi có lỗi

- `doctor.cmd` hoặc `./doctor` báo đã nối đúng địa chỉ chưa. Claude Code ghi `Connected` cả khi chưa đăng nhập, nên muốn biết chắc thì gõ `/gmail`.
- Bị bắt đăng nhập lại: gõ `claude mcp login gmail`. Google cho hết hạn sau 7 ngày nếu ứng dụng để chế độ Testing với loại người dùng External. Đổi mật khẩu Google cũng phải đăng nhập lại.
- Muốn gỡ: gõ `claude mcp logout gmail`, rồi `claude mcp remove gmail`.

Các bước trên trang Google lấy từ tài liệu Google, chưa thử với hộp thật.

Link để đọc thêm:

- https://developers.google.com/workspace/gmail/api/guides/configure-mcp-server
- https://code.claude.com/docs/en/mcp

---

## 3. Nối Facebook để Trợ lý nhận tin khách

Page là trang Facebook của việc bạn làm. Messenger là tin nhắn của Page.

Khách phải nhắn trước. Page không tự nhắn người chưa từng nhắn. Thời gian trả lời thường là 24 giờ. Nếu khách nhắn từ quảng cáo Click-to-Messenger, cửa sổ có thể tới 7 ngày.

### 3.1 Hai đường nhận tin

Tài liệu Meta có hai đường để ứng dụng đọc tin khách.

1. **Hỏi định kỳ (poll).** Máy bạn tự hỏi Meta xem có tin mới không, bằng Conversations API. Máy nhà làm được. Không cần địa chỉ web công khai.
2. **Webhook.** Meta gửi tin tới một địa chỉ web công khai. Địa chỉ phải dùng HTTPS, chứng chỉ hợp lệ, và trả lời Meta trong 5 giây. Chứng chỉ tự tạo không được chấp nhận. Máy nhà cần thêm một dịch vụ đường hầm (tunnel) mới có địa chỉ này. Nếu máy tắt và Meta gửi lỗi suốt 1 giờ, Meta ngắt webhook và phải đăng ký lại.

Kế hoạch chọn đường 1: hỏi mỗi 15 phút khi máy bật, không mở webhook. Máy tắt thì chưa đọc tin. Bật lại thì đọc tiếp.

Trợ lý chưa làm xong đường nào. Hiện chưa đọc tin khách thật.

Meta không có màn hình để đóng gói Trợ lý rồi cài vào Meta Business. Không có bước “upload gói Trợ lý”.

Màn hình Meta có thật, sau khi đã có ứng dụng Messenger:

1. App Dashboard, phần Messenger API Setup: nút **Connect** để gắn Page. Ô **Callback URL** và **Verify token** chỉ dùng cho đường webhook.
2. Page Settings, **Page Setup**, **Advanced Messaging**, **Connected apps**.
3. Meta Business Suite, **Settings**, **Conversation routing**.

Conversation routing dùng khi Page đã có ứng dụng nhắn tin nối qua Messenger API. Nó không thay bước tạo ứng dụng.

### 3.2 Các bước chủ làm trên trang Meta

Chưa kiểm trên máy: tạo ứng dụng Meta và gắn Page của bạn.

1. Mở trình duyệt. Trình duyệt mở ở đây vì Meta bắt tạo ứng dụng trên trang nhà phát triển.
2. Vào https://developers.facebook.com/apps/creation/
3. Đặt tên ứng dụng. Điền email.
4. Chọn mục đích **Engage with customers on Messenger**. Mục đích đã chọn thì không gỡ được.
5. Trong App Dashboard, mở mục đích đó. Quyền cần có gồm `pages_messaging`, `pages_show_list`, `pages_manage_metadata`, `pages_read_engagement`, `business_management`, và `public_profile`. Quyền `pages_read_engagement` cần cho đường hỏi định kỳ. Nếu chưa thấy quyền này, tự thêm.
6. Ở **Generate access tokens**, bấm **Connect**. Đăng nhập Facebook bằng tài khoản quản lý Page. Chọn đúng Page. Bấm tiếp.
7. Không copy token vào chat. Nếu màn hình hiện token, giữ token trên máy. Không đưa lên git.
8. Người cấp quyền phải được làm việc nhắn tin trên Page.

Bỏ qua **Configure webhooks** và **Add Subscriptions**. Hai mục đó dành cho đường webhook. Nếu sau này dùng webhook, tài liệu Meta còn yêu cầu công bố ứng dụng.

#### Có cần App Review không

Tài liệu Meta chưa thống nhất ở điểm này:

- Trang tổng quan Messenger Platform nói không cần App Review nếu bạn chỉ nhận và gửi tin cho Page của chính mình.
- Trang Conversations API nói cần Advanced Access để đọc hội thoại với người không có vai trò trên ứng dụng. Khách thật là người như vậy. Trang tổng quan nói Advanced Access cần App Review.

Đừng nộp App Review ngay, và cũng đừng coi như chắc chắn không cần. Khi Trợ lý có bước đọc tin, thử trước: nhờ một người không có vai trò trên ứng dụng nhắn cho Page, rồi xem Trợ lý có đọc được tin đó không. Nếu không đọc được, xin Advanced Access.

Chưa kiểm trên máy: ứng dụng còn Standard Access có đọc được tin khách thật hay không.

Nếu sau này nộp ứng dụng, chọn loại trả lời có người tham gia, hoặc trả lời tay. Loại tự động hoàn toàn phải trả lời mọi tin khách trong 30 giây. Trợ lý hỏi tin mỗi 15 phút, nên không hợp loại đó.

### 3.3 Tin khách được trả lời thế nào, khi đã nối

Tài liệu Meta mô tả đường này. Trợ lý chưa chạy đường này.

1. Khách nhắn Page.
2. Mỗi 15 phút khi máy bật, Trợ lý hỏi Meta xem có tin mới không.
3. Trợ lý đọc nội dung tin.
4. Trợ lý soạn câu trả lời.
5. Ở chế độ đang xây, bạn phải đồng ý đúng bản nháp.
6. Trợ lý gửi câu trả lời bằng Send API, trong thời gian trả lời, bằng token của Page.
7. Kill switch bật thì Trợ lý không gửi.

Trợ lý chưa có bước đọc tin từ Meta. Trợ lý chưa lưu token Page. Trợ lý chưa gọi Send API. Gửi hiện vẫn là gửi giả.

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

Nếu file có dòng tổng (summary row), Trợ lý bỏ dòng đó khi cộng. Nếu dòng tổng không khớp, Trợ lý báo và không ghi kết quả. Nếu không chắc một con số là hàng nghìn hay số lẻ, Trợ lý cũng báo, không đoán.

File mẫu `samples/ads/meta-ads-manager.csv` chỉ để xem dạng bảng.

Đọc số trực tiếp từ Meta chưa nối. Nếu sau này nối, chỉ xin quyền `ads_read`. Không xin `ads_management`.

Chưa kiểm trên máy: xuất CSV từ tài khoản Ads Manager của bạn.

---

## 6. Việc Trợ lý chưa làm được

1. Chưa có bước hỏi tin mới từ Meta.
2. Chưa có chỗ lưu token Page.
3. Chưa gọi Send API. Gửi Facebook vẫn là gửi giả.
4. Chưa đọc tin khách thật.
5. Kill switch vẫn chặn gửi.
6. Ở chế độ đang xây, mọi gửi vẫn cần bạn đồng ý đúng bản nháp.
7. Video chưa có lệnh, chưa có skill.

Link để đọc thêm:

- https://developers.facebook.com/documentation/business-messaging/messenger-platform/overview
- https://developers.facebook.com/documentation/business-messaging/messenger-platform/create-an-app
- https://developers.facebook.com/documentation/business-messaging/messenger-platform/conversations
- https://developers.facebook.com/documentation/business-messaging/messenger-platform/webhooks
- https://developers.facebook.com/documentation/business-messaging/messenger-platform/conversation-routing
- https://developers.facebook.com/documentation/business-messaging/messenger-platform/policy
- https://www.facebook.com/business/help/834508185328904
- https://www.facebook.com/business/help/415420934987251
