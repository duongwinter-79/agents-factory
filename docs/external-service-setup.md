# Hướng dẫn cài đặt và kết nối Trợ lý

Hướng dẫn này dành cho chủ máy, tức là người sở hữu và vận hành Trợ lý. Bạn không cần biết lập trình.

Trợ lý là một công cụ chạy ngay trên máy tính của bạn. Bạn điều khiển nó theo hai cách: gõ lệnh trong terminal, hoặc gõ skill trong Claude Code.

- **Terminal** là cửa sổ để gõ lệnh. Trên Windows, đó là PowerShell hoặc Command Prompt. Trên máy Mac, đó là ứng dụng Terminal.
- **Claude Code** là chương trình trò chuyện với Claude, cài trên máy của bạn.
- **Skill** là lệnh gõ trong Claude Code, bắt đầu bằng dấu `/`, ví dụ `/setup`.

Mục tiêu cuối cùng là để Trợ lý nhận tin nhắn của khách trên Page Facebook và soạn sẵn câu trả lời cho bạn duyệt. Tài liệu này hướng dẫn cách cài đặt, cách kết nối Gmail nếu bạn cần, và những gì Meta yêu cầu để Trợ lý đọc được tin nhắn. Instagram không nằm trong phạm vi hướng dẫn này.

## Những điều cần biết trước

**Giữ an toàn cho tài khoản**

- Đừng bao giờ dán mật khẩu, token, client secret hay mã đăng nhập vào khung chat. Token là một chuỗi bí mật cho phép truy cập tài khoản của bạn, nên cần được giữ kín như mật khẩu.
- Những thông tin bí mật này chỉ nên nằm trên máy của bạn. Đừng đưa chúng lên git, nơi lưu mã nguồn dùng chung.
- Thư mục `connectors/` chỉ dùng để ghi tên tài khoản. Đừng ghi token vào đó.

**Trợ lý hiện hoạt động thế nào**

- Trợ lý mới chỉ gửi giả lập: nó ghi lại là đã gửi, nhưng không có gì thực sự được gửi đi.
- Ở chế độ thử nghiệm (`development`), kể cả gửi giả lập cũng cần bạn duyệt đúng bản nháp đó trước.
- Kill switch là công tắc dừng gửi, và mặc định đang bật. Khi công tắc này bật, Trợ lý không gửi gì cả.
- Trợ lý không tự đoán địa chỉ Gmail công việc của bạn. Bạn cần tự nhập địa chỉ này.
- Meta không có bước đóng gói Trợ lý thành một ứng dụng để cài vào Meta Business, và tài liệu của Meta cũng không nhắc đến cách làm nào như vậy.

Một số bước sẽ mở trình duyệt, vì bạn phải tự đăng nhập hoặc vì thao tác đó chỉ làm được trên trang của Google hay Meta. Bạn không cần lên mạng tìm bộ cài Trợ lý.

---

## 1. Cài đặt Trợ lý

Mở terminal, chuyển vào thư mục của Trợ lý rồi chạy lệnh cài đặt. Trên Windows, hãy gõ cả `.\` ở đầu lệnh, vì PowerShell cần phần này.

Windows:

```bat
.\setup.cmd
```

Máy Mac hoặc Linux:

```bash
./setup
```

Lệnh này sẽ hỏi bạn về ngành nghề, đối tượng khách hàng, giọng văn, địa chỉ Gmail và tên Page Facebook. Câu nào chưa có câu trả lời thì cứ để trống. Đừng nhập mật khẩu hay token vào đây.

Sau đó, mở các file `prices.md`, `hours.md` và `address.md` trong thư mục `knowledge/`, rồi thay thông tin của cửa hàng mẫu bằng thông tin thật. Khi chưa thay, Trợ lý sẽ không soạn câu trả lời về giá, giờ mở cửa hay địa chỉ.

Tiếp theo, kiểm tra xem máy đã sẵn sàng chưa.

Windows:

```bat
.\doctor.cmd
```

Máy Mac hoặc Linux:

```bash
./doctor
```

Hãy đọc phần “Còn thiếu” trong kết quả để biết cần làm thêm gì. Lệnh `doctor` không bao giờ hiển thị mật khẩu hay token.

Trong Claude Code, bạn có thể dùng các skill sau:

- `/setup`: cài đặt, giống lệnh `setup`
- `/doctor`: kiểm tra máy, giống lệnh `doctor`
- `/gmail`: đọc thư mới và soạn câu trả lời, sau khi đã kết nối Gmail ở mục 2
- `/language`: chỉnh giọng văn tiếng Việt theo ý bạn
- `/approval-queue`: xem các bản nháp đang chờ duyệt và từ chối bản không phù hợp
- `/kill-switch`: xem công tắc dừng gửi đang bật hay tắt
- `/daily-report`: tạo hoặc mở báo cáo trong ngày
- `/usage`: xem bạn đã dùng bao nhiêu hạn mức Claude Code
- `/ads-csv`: phân tích file CSV quảng cáo bạn đã để trong thư mục `ads/`

Nếu lệnh cài đặt báo máy còn thiếu phần mềm nền, hãy chạy lệnh dưới đây ứng với máy của bạn. Đó là Python, phần mềm mà Trợ lý cần để chạy. Bạn chỉ cần cài, không cần biết cách dùng.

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

Cài xong, hãy chạy lại `.\setup.cmd` hoặc `./setup`.

### 1.1 Cài Claude Code nếu máy chưa có

1. Gõ `claude --version` trong terminal.
2. Nếu màn hình hiện số phiên bản, máy đã có Claude Code và bạn có thể chuyển sang bước 5.
3. Nếu máy báo không tìm thấy lệnh, hãy cài bằng một trong các lệnh dưới đây.

Windows, dùng PowerShell:

```powershell
irm https://claude.ai/install.ps1 | iex
```

Windows, dùng Command Prompt:

```bat
curl -fsSL https://claude.ai/install.cmd -o install.cmd && install.cmd && del install.cmd
```

Windows, dùng winget:

```bat
winget install Anthropic.ClaudeCode
```

Máy Mac:

```bash
curl -fsSL https://claude.ai/install.sh | bash
```

Máy Mac, dùng Homebrew:

```bash
brew install --cask claude-code
```

4. Đóng terminal, mở lại một cửa sổ mới rồi gõ `claude --version` để kiểm tra.
5. Gõ `claude`. Ở lần chạy đầu tiên, trình duyệt sẽ mở trang đăng nhập.
6. Đăng nhập bằng tài khoản Claude Pro của bạn.
7. Nếu muốn dùng hạn mức của gói Pro, đừng đặt biến môi trường `ANTHROPIC_API_KEY`. Lệnh `doctor` sẽ nhắc nếu biến này đang được đặt.

> **Chưa kiểm chứng:** việc cài Claude Code và đăng nhập gói Pro chưa được thử trên máy của bạn.

---

## 2. Kết nối Gmail (không bắt buộc)

Bạn chỉ cần làm phần này nếu muốn Trợ lý đọc thư công việc. Mỗi Trợ lý chỉ kết nối với một hộp thư công việc. Đừng kết nối hộp thư cá nhân.

Trợ lý đọc thư qua Gmail MCP, một cầu nối chính thức của Google giúp Claude Code truy cập hộp thư sau khi bạn đăng nhập. Trợ lý chỉ xin quyền đọc (`gmail.readonly`) và dùng địa chỉ `https://gmailmcp.googleapis.com/mcp/v1self`. Ở địa chỉ này, Google không cung cấp công cụ gửi, trả lời hay chuyển tiếp thư.

Trợ lý không dùng connector Gmail trên trang claude.ai, vì connector đó có quyền gửi thư. Khi bạn làm việc trong thư mục này, Trợ lý chặn mọi công cụ khác có chữ “gmail” trong tên. Nếu trước đây bạn đã kết nối connector đó, hãy tắt nó trong phiên làm việc này.

### 2.1 Khai báo hộp thư công việc

Chạy `.\setup.cmd` hoặc `./setup`. Khi được hỏi về Gmail, hãy nhập đầy đủ địa chỉ theo dạng `tên@miền`. Đừng nhập mật khẩu.

### 2.2 Tạo Client ID trên trang của Google

Client ID giống như thẻ nhận diện, giúp Google biết ứng dụng nào đang xin quyền đọc thư. Google chỉ cho tạo Client ID trên trang của họ, nên bạn cần làm bước này trong trình duyệt. Nhớ đăng nhập bằng đúng hộp thư công việc.

1. Mở trang thiết lập nhanh dành cho một người dùng: https://console.cloud.google.com/auth/overview/personal?apis=ws,wsmcp,tasksmcp&clientType=web&isAgent=true
2. Chọn một project có sẵn hoặc tạo project mới.
3. Đặt tên cho ứng dụng và giữ nguyên loại ứng dụng là **Web application**.
4. Ở mục **Authorized redirect URIs**, bấm **Add URI** rồi nhập `http://localhost:8080/callback`. Tài liệu của Google có nhắc đến địa chỉ `https://claude.ai/api/mcp/auth_callback`, nhưng địa chỉ đó dành cho Claude trên web, không dùng cho Claude Code trên máy bạn.
5. Kiểm tra để chắc chắn mục **Use this client for an AI-powered agent** đã được chọn.
6. Đọc chính sách của Google. Nếu đồng ý, hãy đánh dấu chấp nhận rồi bấm **Continue**.
7. Giữ trang này mở, vì bước tiếp theo cần đến Client ID và Client secret. Đừng dán Client secret vào khung chat.

Nếu bạn dùng Google Workspace của công ty, quản trị viên có thể đã chặn thao tác này. Khi đó, hãy nhờ quản trị viên hỗ trợ.

### 2.3 Kết nối

Mở terminal trong thư mục của Trợ lý rồi chạy `.\gmail-connect.cmd` hoặc `./gmail-connect`.

1. Dán Client ID khi được hỏi.
2. Claude Code sẽ hỏi Client secret trong một ô được che ký tự. Dán Client secret vào ô đó.
3. Trình duyệt mở trang đăng nhập của Google. Hãy chọn đúng hộp thư công việc và đọc kỹ các quyền được yêu cầu. Trang này chỉ nên xin quyền xem thư. Nếu thấy yêu cầu quyền gửi hoặc xóa thư, hãy dừng lại.

Nếu máy báo `gmail` đã tồn tại, hãy gõ `claude mcp remove gmail` rồi chạy lại lệnh kết nối. Sau khi kết nối xong, bạn cần đóng và mở lại Claude Code.

### 2.4 Sử dụng

Gõ `/gmail` trong Claude Code. Trợ lý sẽ tìm thư mới, đọc và tóm tắt cho bạn, rồi đưa câu trả lời nháp vào hàng chờ. Khi sẵn sàng duyệt, bạn chạy `.\approve.cmd` hoặc `./approve`.

Trợ lý lưu nguyên văn các thư đã đọc trên máy bạn và không đưa lên git. Tuy nhiên, nội dung thư vẫn được gửi đến Claude để tóm tắt.

Trợ lý sẽ bỏ qua một cuộc trao đổi và cho bạn biết lý do trong các trường hợp sau:

- Thư gần nhất là do chính bạn gửi.
- Đó là thư tự động.
- Thư không gửi đến hộp thư bạn đã khai báo.
- Cuộc trao đổi dài hơn 50.000 ký tự.

Trợ lý chưa đọc được file đính kèm và cũng chưa gửi thư thật. Sau khi bạn duyệt, lệnh `approve` chỉ gửi giả lập. Nếu kill switch đang bật, bản đã duyệt được giữ lại. Khi muốn gửi, bạn tắt kill switch rồi chạy lại `approve`.

### 2.5 Khi gặp sự cố

- **Muốn kiểm tra kết nối:** chạy `.\doctor.cmd` hoặc `./doctor` để biết Trợ lý có đang dùng đúng địa chỉ Gmail MCP không. Lưu ý rằng Claude Code hiện `Connected` kể cả khi bạn chưa đăng nhập. Muốn chắc chắn, hãy thử gõ `/gmail`.
- **Bị yêu cầu đăng nhập lại:** gõ `claude mcp login gmail`. Nếu ứng dụng Google của bạn thuộc loại External và đang ở trạng thái Testing, phiên đăng nhập sẽ hết hạn sau 7 ngày. Bạn cũng phải đăng nhập lại sau khi đổi mật khẩu Google.
- **Muốn ngắt kết nối:** gõ `claude mcp logout gmail`, sau đó gõ `claude mcp remove gmail`.

> **Chưa kiểm chứng:** các bước trên trang Google được viết theo tài liệu của Google và chưa được thử với một hộp thư thật.

Tài liệu tham khảo:

- https://developers.google.com/workspace/gmail/api/guides/configure-mcp-server
- https://code.claude.com/docs/en/mcp

---

## 3. Kết nối Facebook để nhận tin nhắn của khách

Page là trang Facebook của doanh nghiệp bạn, còn Messenger là nơi khách nhắn tin cho Page.

Meta chỉ cho phép Page trả lời những người đã nhắn tin trước. Thời hạn được tính từ tin nhắn cuối của khách, và tính lại mỗi khi khách nhắn thêm:

- **Trong 24 giờ:** trả lời bình thường, kể cả tự động.
- **Sau 24 giờ, đến hết 7 ngày:** chỉ người thật được trả lời, và ứng dụng phải được Meta duyệt quyền **Human Agent**. Câu trả lời phải đúng điều khách hỏi, không được gửi tự động.
- **Sau 7 ngày:** không trả lời được nữa, cho đến khi khách nhắn lại.

Nếu khách nhắn từ quảng cáo Click-to-Messenger, thời hạn thông thường cũng có thể dài hơn 24 giờ. Trợ lý chưa tính trường hợp này.

Để xin quyền Human Agent, hãy mở App Dashboard, vào **App Review**, chọn **Permissions and Features** rồi tìm **Human Agent**. Khi Meta đã duyệt, bạn gõ `/setup facebook` và cho Trợ lý biết. Trước đó, Trợ lý giữ giới hạn 24 giờ. Khi dán tin nhắn cũ hơn 24 giờ, hãy ghi thêm dòng `Thời gian: 2026-12-28T09:30` để Trợ lý biết khách nhắn lúc nào.

> **Chưa kiểm chứng:** tài liệu của Meta cấm dùng quyền này cho tin nhắn tự động, nhưng chưa nói rõ về câu trả lời do phần mềm soạn sẵn rồi được người thật đọc và duyệt. Hãy mô tả đúng cách làm này khi nộp App Review.

### 3.1 Hai cách nhận tin nhắn

Theo tài liệu của Meta, một ứng dụng có thể đọc tin nhắn của khách theo hai cách:

1. **Kiểm tra định kỳ (poll).** Máy của bạn chủ động hỏi Meta xem có tin mới không, thông qua Conversations API. Cách này chạy được trên máy tính cá nhân và không cần địa chỉ web công khai.
2. **Webhook.** Meta tự gửi tin nhắn đến một địa chỉ web công khai của bạn. Địa chỉ đó phải dùng HTTPS, có chứng chỉ hợp lệ (không chấp nhận chứng chỉ tự tạo) và phản hồi Meta trong vòng 5 giây. Máy tính cá nhân muốn có địa chỉ như vậy thì phải dùng thêm một dịch vụ đường hầm (tunnel). Nếu máy tắt và Meta gửi lỗi liên tục trong 1 giờ, Meta sẽ ngắt webhook và bạn phải đăng ký lại.

Dự án này chọn cách thứ nhất: kiểm tra tin mới mỗi 15 phút khi máy đang bật. Khi máy tắt, Trợ lý không đọc được tin, nhưng sẽ đọc tiếp khi bạn bật máy lại.

Hiện tại chưa cách nào hoàn thành, nên Trợ lý chưa đọc được tin nhắn thật của khách.

Meta cũng không có trang nào để bạn tải Trợ lý lên rồi cài vào Meta Business. Sau khi tạo ứng dụng Messenger, bạn sẽ làm việc với các trang sau:

1. **App Dashboard**, phần Messenger API Setup: bấm **Connect** để gắn Page với ứng dụng. Hai ô **Callback URL** và **Verify token** chỉ dùng cho webhook.
2. **Page Settings**: vào **Page Setup**, chọn **Advanced Messaging** rồi **Connected apps**.
3. **Meta Business Suite**: vào **Settings** rồi chọn **Conversation routing**.

Conversation routing chỉ có tác dụng khi Page đã kết nối với một ứng dụng nhắn tin qua Messenger API. Nó không thay thế được bước tạo ứng dụng.

### 3.2 Các bước cần làm trên trang của Meta

1. Mở trang tạo ứng dụng dành cho nhà phát triển: https://developers.facebook.com/apps/creation/
2. Đặt tên cho ứng dụng và điền email.
3. Chọn mục đích sử dụng **Engage with customers on Messenger**. Hãy chọn cẩn thận, vì mục đích đã chọn thì không gỡ bỏ được.
4. Trong App Dashboard, mở mục đích sử dụng vừa chọn và kiểm tra các quyền. Ứng dụng cần có `pages_messaging`, `pages_show_list`, `pages_manage_metadata`, `pages_read_engagement`, `business_management` và `public_profile`. Nếu chưa thấy `pages_read_engagement`, hãy tự thêm, vì việc kiểm tra tin định kỳ cần quyền này.
5. Ở mục **Generate access tokens**, bấm **Connect**. Đăng nhập bằng tài khoản Facebook quản lý Page, chọn đúng Page rồi tiếp tục. Người cấp quyền phải là người được phép xử lý tin nhắn của Page.
6. Nếu màn hình hiện token, hãy lưu lại trên máy của bạn. Đừng dán token vào khung chat hay đưa lên git.

Bạn có thể bỏ qua **Configure webhooks** và **Add Subscriptions**, vì hai mục này chỉ dành cho webhook. Nếu sau này chuyển sang webhook, tài liệu của Meta còn yêu cầu bạn công bố ứng dụng.

> **Chưa kiểm chứng:** việc tạo ứng dụng Meta và gắn Page chưa được thử với tài khoản của bạn.

#### Có cần App Review không?

App Review là quy trình Meta xét duyệt ứng dụng. Tài liệu của Meta hiện chưa thống nhất về điểm này:

- Trang tổng quan của Messenger Platform nói rằng bạn không cần App Review nếu chỉ nhận và gửi tin cho Page của chính mình.
- Trang Conversations API lại nói rằng ứng dụng cần Advanced Access mới đọc được tin nhắn của những người không có vai trò trong ứng dụng, mà khách hàng thật chính là những người như vậy. Trang tổng quan nói rằng muốn có Advanced Access thì phải qua App Review.

Vì vậy, bạn chưa nên nộp App Review ngay, nhưng cũng đừng chắc chắn rằng sẽ không cần. Khi Trợ lý có chức năng đọc tin, hãy thử trước: nhờ một người không có vai trò trong ứng dụng nhắn tin cho Page, rồi xem Trợ lý có đọc được không. Nếu không đọc được, lúc đó hãy xin Advanced Access.

> **Chưa kiểm chứng:** chưa rõ ứng dụng ở mức Standard Access có đọc được tin nhắn của khách thật hay không.

Nếu sau này phải nộp ứng dụng để xét duyệt, hãy chọn loại trả lời có người tham gia hoặc trả lời thủ công. Ứng dụng thuộc loại tự động hoàn toàn phải trả lời mọi tin nhắn trong vòng 30 giây, trong khi Trợ lý chỉ kiểm tra tin mới mỗi 15 phút.

### 3.3 Quy trình trả lời khách sau khi kết nối

Quy trình dưới đây dựa trên tài liệu của Meta. Trợ lý chưa chạy được quy trình này.

1. Khách nhắn tin cho Page.
2. Trợ lý hỏi Meta xem có tin mới không, mỗi 15 phút một lần khi máy đang bật.
3. Trợ lý đọc nội dung tin nhắn.
4. Trợ lý soạn câu trả lời nháp.
5. Ở chế độ thử nghiệm, bạn duyệt đúng bản nháp đó.
6. Trợ lý dùng token của Page để gửi câu trả lời qua Send API, miễn là vẫn còn trong thời hạn trả lời.

Nếu kill switch đang bật, Trợ lý sẽ không gửi gì.

Hiện tại, Trợ lý chưa đọc được tin từ Meta, chưa lưu token của Page và chưa dùng Send API. Mọi lần gửi vẫn chỉ là giả lập.

---

## 4. Tin nhắn tự động và Meta Business Agent

Đây là hai tính năng của Meta, không phải của Trợ lý.

### 4.1 Tin nhắn tự động trong Inbox

Bạn cần làm các bước này trên máy tính:

1. Mở Meta Business Suite trong trình duyệt.
2. Chọn đúng doanh nghiệp của bạn.
3. Mở Inbox.
4. Bấm **Automations**.
5. Bấm **Create automation**.
6. Chọn một mẫu có sẵn, hoặc chọn **Start from scratch** để tự tạo từ đầu.
7. Lưu lại. Bạn có thể bật hoặc tắt tin nhắn tự động bằng mục **Status**.

Meta có sẵn các mẫu như lời chào, thông báo vắng mặt, câu hỏi thường gặp, địa chỉ, giờ mở cửa và trả lời theo từ khóa. Đây là những câu soạn sẵn do Meta gửi, không lấy từ phần kiến thức bạn đã nhập cho Trợ lý.

> **Chưa kiểm chứng:** việc tạo tin nhắn tự động chưa được thử trên tài khoản Meta của bạn.

### 4.2 Meta Business Agent

Meta Business Agent là công cụ AI riêng của Meta, khác với Trợ lý. Tài khoản của bạn có thể chưa được mở tính năng này.

1. Kiểm tra để chắc chắn Page đã bật tính năng nhắn tin.
2. Mở Meta Business Suite trên máy tính.
3. Bấm **All tools**.
4. Bấm **Meta Business Agent**.
5. Làm theo hướng dẫn trên màn hình.

Khi Meta Business Agent đang trả lời một cuộc trò chuyện, bạn sẽ thấy nhãn **Business Agent responding**. Trong lúc đó, các ứng dụng khác không thể trả lời như bình thường. Bạn có thể chọn bên nào được ưu tiên trả lời ở **Connected apps** hoặc **Conversation routing**.

> **Chưa kiểm chứng:** việc bật Meta Business Agent chưa được thử trên Page của bạn.

---

## 5. Phân tích số liệu quảng cáo

Trợ lý chỉ đọc số liệu. Nó không thay đổi ngân sách, giá thầu hay chiến dịch của bạn. Khi dùng file CSV, bạn cũng không cần token quảng cáo.

1. Trong Ads Manager, bấm **Reports**, chọn **Export table data** rồi chọn **CSV**.
2. Lưu file vào thư mục `ads/`.
3. Chạy `.\ads-csv.cmd` trên Windows hoặc `./ads-csv` trên máy Mac. Bạn cũng có thể gõ `/ads-csv` trong Claude Code.
4. Mở kết quả bằng tiếng Việt trong thư mục `reports/ads/`.

Nếu file có dòng tổng (summary row), Trợ lý sẽ không cộng dòng đó vào kết quả. Khi dòng tổng không khớp với số liệu chi tiết, hoặc khi không rõ một con số là hàng nghìn hay số thập phân, Trợ lý sẽ báo cho bạn và không ghi kết quả, thay vì tự đoán.

File `samples/ads/meta-ads-manager.csv` chỉ là ví dụ để bạn xem cấu trúc bảng.

Trợ lý chưa đọc được số liệu trực tiếp từ Meta. Nếu sau này có chức năng đó, Trợ lý chỉ cần xin quyền `ads_read`, không cần `ads_management`.

> **Chưa kiểm chứng:** Trợ lý chưa được thử với file CSV xuất từ tài khoản Ads Manager của bạn.

---

## 6. Những việc Trợ lý chưa làm được

- Chưa kiểm tra và đọc được tin nhắn thật của khách từ Meta.
- Chưa có chỗ lưu token của Page.
- Chưa dùng Send API. Việc gửi lên Facebook vẫn chỉ là giả lập.
- Chưa có lệnh hay skill nào để làm video.

Dù sau này các chức năng trên hoàn thành, kill switch vẫn chặn được mọi lần gửi. Ở chế độ thử nghiệm, bạn vẫn phải duyệt từng bản nháp trước khi gửi.

Tài liệu tham khảo:

- https://developers.facebook.com/documentation/business-messaging/messenger-platform/overview
- https://developers.facebook.com/documentation/business-messaging/messenger-platform/create-an-app
- https://developers.facebook.com/documentation/business-messaging/messenger-platform/conversations
- https://developers.facebook.com/documentation/business-messaging/messenger-platform/webhooks
- https://developers.facebook.com/documentation/business-messaging/messenger-platform/conversation-routing
- https://developers.facebook.com/documentation/business-messaging/messenger-platform/policy
- https://www.facebook.com/business/help/834508185328904
- https://www.facebook.com/business/help/415420934987251
