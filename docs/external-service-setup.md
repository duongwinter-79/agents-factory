# Hướng dẫn cài đặt và kết nối Trợ lý

Hướng dẫn này dành cho chủ máy, tức là người sở hữu và vận hành Trợ lý. Bạn không cần biết lập trình.

Trợ lý là một công cụ chạy ngay trên máy tính của bạn. Bạn chỉ cần terminal cho lần cài đặt đầu tiên. Sau đó, bạn làm việc với Trợ lý trên một trang gọi là Sổ việc, mở trong trình duyệt.

- **Terminal** là cửa sổ để gõ lệnh. Trên Windows, đó là PowerShell hoặc Command Prompt. Trên máy Mac, đó là ứng dụng Terminal.
- **Claude Code** là chương trình chạy Claude trên máy của bạn. Sổ việc dùng chương trình này để trò chuyện và làm việc.
- **Skill** là lệnh gõ ở trang **Trò chuyện** của Sổ việc, bắt đầu bằng dấu `/`, ví dụ `/setup`.

Tài liệu này hướng dẫn cách cài đặt, cách kết nối Gmail và các dịch vụ khác, và những gì Meta yêu cầu để Trợ lý đọc được tin nhắn trên Page Facebook. Instagram không nằm trong phạm vi hướng dẫn này.

## Những điều cần biết trước

**Giữ an toàn cho tài khoản**

- Đừng bao giờ dán mật khẩu, token, client secret hay mã đăng nhập vào khung chat. Token là một chuỗi bí mật cho phép truy cập tài khoản của bạn, nên cần được giữ kín như mật khẩu.
- Những thông tin bí mật này chỉ nên nằm trên máy của bạn. Đừng đưa chúng lên git, nơi lưu mã nguồn dùng chung.
- Thư mục `connectors/` chỉ dùng để ghi tên tài khoản. Đừng ghi token vào đó.

**Trợ lý hiện hoạt động thế nào**

- Khi bạn kết nối Gmail hay một dịch vụ khác, đó là tài khoản thật. Thư được gửi đi là thư thật.
- Trước mỗi lần gửi hoặc thay đổi, Sổ việc hiện toàn bộ nội dung để bạn đồng ý hoặc từ chối.
- Kill switch là công tắc dừng gửi, và mặc định đang bật. Khi công tắc này bật, Trợ lý chỉ đọc và soạn nháp.
- Riêng câu trả lời trên Page Facebook mới chỉ gửi giả lập: Trợ lý ghi lại là đã gửi, nhưng không có gì thực sự được gửi đi.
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

Lệnh này kiểm tra máy, hỏi tên và công việc của bạn, hỏi Trợ lý được xem những thư mục tài liệu nào, rồi mở Sổ việc để làm tiếp. Câu nào chưa muốn trả lời thì cứ nhấn Enter để bỏ qua. Đừng nhập mật khẩu hay token vào đây.

Trong Sổ việc, bạn bấm **Bắt đầu cài đặt** và Trợ lý sẽ dẫn bạn đi nốt các bước còn lại, mỗi lần một bước. Bước quan trọng nhất là tìm hiểu công việc: Trợ lý tìm hiểu công việc của bạn, tóm tắt lại để bạn kiểm tra và cho biết đã hiểu đủ để làm việc chưa.

Sau này, bạn mở **Sổ việc** bằng biểu tượng **Trợ lý** ngoài màn hình, hoặc chạy `.\tro-ly.cmd` hay `./tro-ly`. Bạn trò chuyện, giao việc, trả lời câu hỏi và xem kết quả ở đó. Đóng trang không làm mất gì.

Bất cứ lúc nào, bạn cũng có thể kiểm tra xem còn thiếu gì.

Windows:

```bat
.\doctor.cmd
```

Máy Mac hoặc Linux:

```bash
./doctor
```

Hãy đọc phần “Các bước cài đặt” và “Vấn đề cần xử lý” trong kết quả để biết cần làm thêm gì. Lệnh `doctor` không bao giờ hiển thị mật khẩu hay token.

Ở trang **Trò chuyện**, bạn có thể dùng các skill sau:

- `/setup`: làm tiếp các bước cài đặt còn thiếu
- `/learn`: tìm hiểu công việc của bạn, hoặc cập nhật khi có thay đổi
- `/doctor`: kiểm tra máy, giống lệnh `doctor`
- `/gmail`: đọc, soạn, gửi và sắp xếp thư, sau khi đã kết nối Gmail ở mục 2
- `/language`: để Trợ lý viết giống bạn, học từ thư và tin nhắn cũ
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

---

## 2. Kết nối Gmail và các dịch vụ khác (không bắt buộc)

Trợ lý dùng connector có sẵn trong tài khoản Claude của bạn. Bạn chỉ cần bấm **Connect** và đăng nhập, không phải tạo Client ID hay ứng dụng nào trên trang của Google.

### 2.1 Kết nối

1. Trong Sổ việc, mở trang **Kết nối** và bấm **Kết nối** ở dòng Gmail. Trang kết nối của Claude mở ra trong trình duyệt. Bạn cũng có thể tự mở https://claude.ai/customize/connectors rồi tìm Gmail.
2. Đăng nhập Claude bằng đúng tài khoản bạn dùng cho Claude Code, rồi bấm **Connect**.
3. Trang của Google hiện ra. Hãy chọn đúng hộp thư công việc và đọc kỹ các quyền được yêu cầu trước khi đồng ý. Để Trợ lý gửi và sắp xếp được thư, connector cần cả quyền gửi và quyền thay đổi hộp thư.
4. Quay lại Sổ việc và bấm **Kiểm tra lại**. Trợ lý dùng được Gmail từ tin nhắn tiếp theo của bạn.
5. Ở trang **Trò chuyện**, gõ `/gmail` để xem thử vài thư mới nhất và chắc chắn rằng bạn đã kết nối đúng hộp thư.

Các dịch vụ khác cũng làm như vậy. Mục quảng cáo Meta dùng để xem và quản lý quảng cáo, không đọc được tin nhắn của Page.

Nếu bạn dùng gói Claude của công ty, quản trị viên có thể phải bật connector trước.

### 2.2 Khi Trợ lý gửi thư

1. Trợ lý cho bạn xem người nhận, tiêu đề và toàn bộ nội dung.
2. Khi bạn đồng ý, một hộp xác nhận hiện ra với đúng lá thư sắp gửi: người nhận, tiêu đề và toàn bộ nội dung. Hãy đọc kỹ rồi mới bấm **Đồng ý**.
3. Trợ lý báo kết quả. Báo cáo ngày ghi lại số thao tác đã làm trong từng dịch vụ.

Nếu chưa muốn cho gửi thư, bạn cứ để kill switch bật. Trợ lý vẫn đọc và soạn thư trong khung chat được. Muốn cho phép gửi, hãy bấm **Cho phép gửi** ở trang **Cài đặt**, rồi trả lời hộp xác nhận của Windows. Trên máy Mac và Linux, hãy chạy `./kill-switch --off` trong terminal.

Nội dung thư mà Trợ lý đọc được gửi đến Claude để xử lý.

### 2.3 Khi gặp sự cố

- **Trợ lý không thấy Gmail:** mở trang **Kết nối** trong Sổ việc và bấm **Kiểm tra lại**. Kiểm tra xem Claude Code và trang claude.ai có dùng cùng một tài khoản không. Nếu máy đang đặt biến `ANTHROPIC_API_KEY`, Claude Code sẽ không dùng connector của tài khoản, nên bạn cần bỏ biến này.
- **Bị yêu cầu đăng nhập lại:** mở https://claude.ai/customize/connectors rồi kết nối lại Gmail.
- **Dịch vụ bạn cần không có trong danh sách:** bấm **Thêm dịch vụ khác** ở trang **Kết nối**, hoặc nhờ Trợ lý tìm địa chỉ chính thức.
- **Muốn ngắt kết nối:** ngắt trên chính trang đó. Bạn cũng có thể thu hồi quyền trong phần bảo mật của tài khoản Google.

Tài liệu tham khảo: https://code.claude.com/docs/en/mcp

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
3. Chạy `.\ads-csv.cmd` trên Windows hoặc `./ads-csv` trên máy Mac. Bạn cũng có thể gõ `/ads-csv` ở trang **Trò chuyện**.
4. Mở kết quả bằng tiếng Việt trong thư mục `reports/ads/`.

Nếu file có dòng tổng (summary row), Trợ lý sẽ không cộng dòng đó vào kết quả. Khi dòng tổng không khớp với số liệu chi tiết, hoặc khi không rõ một con số là hàng nghìn hay số thập phân, Trợ lý sẽ báo cho bạn và không ghi kết quả, thay vì tự đoán.

File `samples/ads/meta-ads-manager.csv` chỉ là ví dụ để bạn xem cấu trúc bảng.

Trợ lý chưa đọc được số liệu trực tiếp từ Meta. Nếu sau này có chức năng đó, Trợ lý chỉ cần xin quyền `ads_read`, không cần `ads_management`.

> **Chưa kiểm chứng:** Trợ lý chưa được thử với file CSV xuất từ tài khoản Ads Manager của bạn.

---

## 6. Những việc Trợ lý chưa làm được

- Chưa kiểm tra và đọc được tin nhắn thật của khách trên Page Facebook. Meta chưa cung cấp MCP chính thức cho việc này, nên cần có ứng dụng Meta và token của Page.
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
