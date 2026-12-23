# Hướng dẫn chủ máy: thử trợ lý và nối dịch vụ ngoài

Hướng dẫn này dành cho chủ máy. Không cần biết lập trình.

Trợ lý là bộ công cụ chạy trên máy của bạn. Bạn gõ lệnh trong terminal, hoặc gõ skill trong Claude Code.

Terminal là cửa sổ để gõ lệnh. Trên Windows, mở PowerShell hoặc Command Prompt. Trên máy Mac, mở Terminal.

Claude Code là chương trình chat trên máy. Skill là lệnh bắt đầu bằng dấu `/`, ví dụ `/setup`.

Hướng dẫn này không gồm Instagram.

## Việc cần nhớ

1. Không dán mật khẩu vào chat.
2. Không dán token vào chat. Token là mã bí mật để vào tài khoản.
3. Không dán client secret vào chat. Client secret là mã bí mật của ứng dụng Google.
4. Không dán mã đăng nhập vào chat.
5. Bí mật ở lại máy bạn. Không đưa lên git. Git là nơi lưu mã nguồn dùng chung.
6. Thư mục `connectors/` chỉ ghi tên tài khoản. Không ghi token vào đó.
7. Trợ lý hiện chỉ gửi giả. Gửi giả nghĩa là máy ghi nhận đã gửi, nhưng không gửi ra ngoài.
8. Muốn gửi giả, bạn phải đồng ý đúng bản nháp đó.
9. Kill switch đang bật. Kill switch là công tắc dừng gửi. Khi bật, trợ lý không gửi.
10. Hộp Gmail việc chưa có sẵn. Bạn tự nêu địa chỉ. Không đoán địa chỉ.

Nếu một bước bảo mở trình duyệt, đó là vì bạn phải tự đăng nhập, hoặc vì việc đó chỉ làm được trên trang của Google hoặc Meta. Không mở trình duyệt để tìm bộ cài trợ lý.

## Lệnh bạn dùng mỗi ngày

Mở terminal. Vào thư mục trợ lý.

Windows:

```bat
setup.cmd
```

```bat
doctor.cmd
```

```bat
paste.cmd
```

```bat
ads-csv.cmd
```

Máy Mac hoặc máy khác:

```bash
./setup
```

```bash
./doctor
```

```bash
./paste
```

```bash
./ads-csv
```

`setup` hỏi ngành, đối tượng, giọng nói, Gmail nếu bạn muốn nêu, và tên Page nếu bạn muốn nêu. Để trống nếu chưa nêu.

`doctor` kiểm tra máy. Nó không in mật khẩu hay token.

`paste` đọc file chat trong thư mục `inbox/`, soạn nháp tiếng Việt vào `drafts/`, rồi đưa việc vào hàng chờ. Lệnh này không gửi tin.

`ads-csv` đọc file CSV trong thư mục `ads/`, rồi ghi kết quả tiếng Việt vào `reports/ads/`. Lệnh này không đổi ngân sách, giá thầu, hay chiến dịch. Không cần token.

Trong Claude Code, bạn cũng có thể gõ:

- `/setup` — chạy cùng việc với lệnh setup
- `/doctor` — chạy cùng việc với lệnh doctor
- `/language` — hỏi cách nói tiếng Việt của bạn
- `/paste` — đọc file chat trong `inbox/` rồi soạn nháp
- `/ads-csv` — đọc file CSV trong `ads/` rồi phân tích quảng cáo
- `/daily-report` — tạo hoặc mở báo cáo ngày
- `/approval-queue` — xem việc chờ bạn, rồi đồng ý hoặc từ chối
- `/kill-switch` — xem công tắc dừng gửi
- `/usage` — xem mức dùng Claude Code

Nếu setup báo máy thiếu bộ chạy nội bộ, chạy đúng một lệnh sau. Bộ chạy nội bộ là phần mềm trợ lý cần để khởi động. Bạn không cần học phần mềm đó.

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

Nếu lệnh cài báo lỗi, đọc dòng lỗi trên màn hình. Chụp hoặc chép dòng lỗi. Không dán mật khẩu máy vào chat. Sau khi cài xong, chạy lại `setup.cmd` hoặc `./setup`.

---

## 1. Việc thử được ngay

Lúc này trợ lý chưa nối Gmail. Chưa nối Facebook. Chưa đọc số quảng cáo trực tiếp.

Bạn vẫn thử được ba việc:

1. Dán một đoạn chat Facebook vào file.
2. Xuất file số liệu quảng cáo.
3. Chạy setup, doctor, và các skill.

Không cần tạo ứng dụng Meta. Không cần token.

### 1.1 Chuẩn bị trợ lý

1. Mở terminal.
2. Vào thư mục trợ lý.
3. Windows: gõ `setup.cmd`. Máy Mac: gõ `./setup`.
4. Trả lời từng câu trên màn hình. Để trống nếu chưa biết.
5. Khi hỏi hộp Gmail việc, chỉ gõ địa chỉ nếu bạn đã chắc. Dạng địa chỉ là `tên@miền`.
6. Khi hỏi tên Page Facebook, chỉ gõ tên Page nếu bạn muốn ghi nhận.
7. Không gõ mật khẩu. Không gõ token.
8. Chạy `doctor.cmd` hoặc `./doctor`.
9. Đọc phần “Còn thiếu” trên màn hình.

Nếu setup không chạy: xem máy đã vào đúng thư mục trợ lý chưa. Nếu báo thiếu bộ chạy nội bộ, làm lệnh cài ở mục trên.

### 1.2 Dán một đoạn chat Facebook

Thread là một đoạn hội thoại. Ví dụ: khách hỏi giờ mở cửa, bạn trả lời.

Lưu file chat thật vào thư mục `inbox/` trong thư mục trợ lý. File đó ở lại máy bạn. Không đưa lên git.

Các bước bạn làm được ngay:

1. Mở trình duyệt. Trình duyệt mở ở đây vì Inbox Facebook nằm trên trang Meta.
2. Vào Meta Business Suite.
3. Mở Inbox.
4. Mở một hội thoại với khách.
5. Đọc tin khách gửi.
6. Tạo một file chữ trên máy. Dùng Notepad trên Windows, hoặc TextEdit trên máy Mac.
7. Gõ đúng các dòng sau. Thay phần sau dấu hai chấm bằng nội dung thật.

```text
Kênh: Facebook Messenger (dán tay, chưa nối connector)
Người gửi: tên-khách
Thread: mã-hội-thoại
Cửa sổ: mở
Nội dung: tin khách gửi
```

8. Với tin nhắn Messenger, dòng `Cửa sổ:` ghi `mở` nếu còn trong thời gian trả lời. Ghi `đóng` nếu đã hết thời gian.
9. Với bình luận trên bài, dòng `Kênh:` có chữ `comment`. Không bắt buộc dòng `Cửa sổ:`.
10. Lưu file thành `.txt`. Để file vào thư mục `inbox/`.
11. Windows: gõ `paste.cmd`. Máy Mac: gõ `./paste`. Hoặc gõ `/paste` trong Claude Code.
12. Nếu có nhiều file trong `inbox/`, gõ thêm tên file. Ví dụ Windows: `paste.cmd chat-khach.txt`. Máy Mac: `./paste chat-khach.txt`.
13. Mở file nháp tiếng Việt trong thư mục `drafts/`. Tên file kết thúc bằng `.md`.
14. Gõ `/approval-queue`. Đọc từng việc. Gõ yes nếu đồng ý. Gõ no nếu không đồng ý.
15. Ở chế độ đang xây, trợ lý chỉ gửi giả sau khi bạn đồng ý đúng bản nháp đó.
16. Kill switch đang bật thì trợ lý không gửi.
17. Nếu muốn trả lời khách thật lúc này, bạn tự gửi trên Inbox. Trợ lý chưa gửi Facebook thật.

Nếu không thấy file trong `inbox/`, lệnh nói bạn lưu file `.txt` vào thư mục đó.

Nếu file thiếu dòng `Kênh:`, `Người gửi:`, `Thread:`, `Nội dung:`, hoặc tin Messenger thiếu dòng `Cửa sổ:`, lệnh nói đúng dòng cần sửa.

Nếu không thấy Inbox: kiểm tra bạn đã vào đúng Page chưa. Bạn phải là người quản lý Page.

Mẫu trong thư mục `samples/inbox/` chỉ để xem cách viết file. Đó không phải chỗ lưu chat thật của bạn.

Chưa kiểm trên máy: dán thread thật của bạn rồi để trợ lý soạn nháp.

### 1.3 Xuất file số liệu quảng cáo

CSV là file bảng số. Ads Manager là trang quản lý quảng cáo Meta.

Lưu file CSV thật vào thư mục `ads/` trong thư mục trợ lý. File đó ở lại máy bạn. Không đưa lên git.

Trợ lý không đổi ngân sách. Không đổi giá thầu. Không đổi chiến dịch. Việc đó bạn tự làm trên trang quảng cáo nếu cần. Không cần token.

Các bước xuất file:

1. Mở trình duyệt. Trình duyệt mở ở đây vì Ads Manager nằm trên trang Meta.
2. Vào Meta Ads Manager.
3. Nhìn góc trên bên phải bảng báo cáo. Tìm nút **Reports**.
4. Bấm **Reports**.
5. Bấm **Export table data**.
6. Chọn loại file **CSV**. Không chọn Excel.
7. Bấm **Export**.
8. Chờ file tải về máy.
9. Để file CSV vào thư mục `ads/`.
10. Windows: gõ `ads-csv.cmd`. Máy Mac: gõ `./ads-csv`. Hoặc gõ `/ads-csv` trong Claude Code.
11. Nếu có nhiều file trong `ads/`, gõ thêm tên file. Ví dụ Windows: `ads-csv.cmd so-lieu.csv`. Máy Mac: `./ads-csv so-lieu.csv`.
12. Mở file kết quả tiếng Việt trong thư mục `reports/ads/`.
13. Nếu muốn xem báo cáo ngày, gõ `/daily-report`. Báo cáo ghi số quảng cáo là snapshot CSV, hoặc ghi `not read` nếu chưa đọc được.

Nếu không thấy file trong `ads/`, lệnh nói bạn để file CSV vào thư mục đó.

Nếu file không phải CSV, lệnh bảo bạn xuất lại và chọn CSV.

Nếu file thiếu cột như `Impressions`, `Clicks`, hoặc `Amount spent`, lệnh nói bạn xuất lại bảng có các cột đó.

Cột tiếng Việt trợ lý cũng đọc được: `Lượt hiển thị`, `Lượt click`, `Số tiền đã chi tiêu`.

Cách khác trên cùng trang Ads Manager:

1. Mở menu Ads Manager.
2. Vào **Ads Reporting**.
3. Mở một báo cáo đã lưu.
4. Bấm **Export**.

Khoảng ngày xuất tối đa là 37 tháng tính từ ngày bạn yêu cầu.

Nếu không thấy nút **Reports**: kiểm tra bạn đang ở bảng báo cáo, không phải trang tạo quảng cáo. Kiểm tra bạn đã vào đúng tài khoản quảng cáo chưa.

File mẫu `samples/ads/meta-ads-manager.csv` chỉ để xem dạng bảng. Đó không phải chỗ lưu số liệu thật của bạn.

Chưa kiểm trên máy: xuất CSV từ tài khoản Ads Manager của bạn.

### 1.4 Việc khác thử được ngay

1. Gõ `/doctor`. Đọc máy đã sẵn sàng chưa.
2. Gõ `/approval-queue`. Xem việc đang chờ bạn.
3. Gõ `/daily-report`. Mở báo cáo ngày.
4. Gõ `/kill-switch`. Xem công tắc dừng gửi. Chỉ bạn được tắt.
5. Gõ `/language` nếu muốn chỉnh cách nói.
6. Gõ `/usage` nếu muốn xem mức dùng.
7. Không đặt biến `ANTHROPIC_API_KEY` nếu bạn muốn dùng gói Pro. Doctor sẽ báo nếu biến này đang bật.

---

## 2. Nối Gmail cho Claude Code

Có hai đường Gmail. Không làm cả hai.

Đường trợ lý dùng: Gmail MCP của Google. MCP là cầu nối để Claude Code đọc hộp thư sau khi bạn đăng nhập.

Đường trợ lý không dùng: connector Gmail trên trang claude.ai.

Lý do không dùng connector claude.ai:

1. Bước nối chính nằm trên trang claude.ai. Bạn phải mở trình duyệt để nối.
2. Claude Code không cho đăng nhập connector đó ngay trên máy.
3. Ở chế độ Auto, Claude có thể gửi mail mà không hỏi bạn. Trợ lý không dùng Auto cho mail.

Chỉ nối Gmail sau khi bạn đã nêu đúng hộp việc. Chưa nêu thì dừng.

### 2.1 Cài Claude Code nếu máy chưa có

Không mở trình duyệt để tìm bộ cài. Dùng lệnh dưới đây.

1. Mở terminal.
2. Gõ:

```bash
claude --version
```

3. Nếu màn hình hiện số phiên bản, máy đã có Claude Code. Sang bước 8.
4. Nếu máy báo không tìm thấy lệnh, cài bằng một lệnh sau.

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

5. Đóng terminal. Mở terminal mới.
6. Gõ lại `claude --version`.
7. Nếu vẫn báo không tìm thấy lệnh, đọc dòng lỗi. Chạy lại lệnh cài đúng loại máy.
8. Gõ `claude`.
9. Lần đầu, trình duyệt mở trang đăng nhập. Trình duyệt mở ở đây vì bạn phải tự đăng nhập tài khoản Pro.
10. Đăng nhập tài khoản Pro.
11. Nếu trình duyệt không mở, nhấn phím `c`. Dán địa chỉ vừa copy vào trình duyệt.
12. Quay lại terminal sau khi đăng nhập xong.

Chưa kiểm trên máy: cài Claude Code và đăng nhập Pro trên máy bạn.

### 2.2 Nêu hộp Gmail việc

1. Chạy `setup.cmd` hoặc `./setup`.
2. Khi hỏi “Hộp Gmail việc, chỉ nếu bạn muốn nêu”, gõ đúng địa chỉ. Hoặc để trống.
3. Không gõ mật khẩu Gmail.
4. Nếu để trống, dừng ở đây. Chưa nối Gmail.
5. Nếu đã nêu, màn hình nói bạn tự kết nối Gmail MCP trên máy. Màn hình cũng nói không dán token vào chat.
6. Chạy `doctor.cmd` hoặc `./doctor`.
7. Nếu chưa nêu hộp, doctor nói hộp việc còn mở.

### 2.3 Tạo quyền vào Gmail trên Google Cloud

OAuth client là bộ quyền để bạn đăng nhập Google trên máy. Google bắt tạo bộ quyền này trên trang Google Cloud. Không có lệnh terminal chính thức cho bước tạo này.

Chưa kiểm trên máy: tạo quyền Google và đăng nhập Gmail MCP.

1. Mở trình duyệt. Trình duyệt mở ở đây vì Google bắt tạo quyền trên trang Google Cloud.
2. Đăng nhập tài khoản Google của hộp việc.
3. Vào Google Cloud.
4. Tạo hoặc chọn một project. Project là ngăn chứa cài đặt trên Google Cloud.
5. Bật Gmail API. API là cổng để chương trình đọc Gmail.
6. Bật Gmail MCP API.
7. Nếu máy đã có lệnh `gcloud`, bạn có thể gõ hai lệnh sau. Thay `PROJECT_ID` bằng mã project của bạn.

```bash
gcloud services enable gmail.googleapis.com --project=PROJECT_ID
gcloud services enable gmailmcp.googleapis.com --project=PROJECT_ID
```

8. Nếu máy chưa có `gcloud`, bật hai API trên trang Google Cloud. Hướng dẫn này không đưa lệnh cài `gcloud`, vì bước đó chưa được kiểm cho chủ máy.
9. Tạo OAuth client.
10. Chọn mục **Use this client for an AI-powered agent**. Nếu bỏ mục này, lần đăng nhập sau sẽ báo lỗi `invalid token`.
11. Loại ứng dụng: trang cài nhanh chọn sẵn Web application.
12. Redirect URI là địa chỉ Google gửi bạn về máy sau khi đăng nhập. Với Claude Code, địa chỉ đó là `http://localhost:8080/callback` nếu bạn dùng cổng `8080`.
13. Không dùng địa chỉ `https://claude.ai/api/mcp/auth_callback`. Địa chỉ đó dành cho Claude trên web, không dành cho Claude Code.
14. Copy Client ID. Client ID không phải mật khẩu.
15. Giữ Client secret trên máy. Không dán secret vào chat. Không đưa file secret lên git.

Nếu trang Google báo lỗi: đọc dòng lỗi. Kiểm tra đã chọn đúng project chưa. Kiểm tra đã bật đủ hai API chưa.

Google chưa viết đủ bước Gmail MCP cho Claude Code trên Windows. Các bước nối Gmail dưới đây chưa kiểm trên máy bạn.

### 2.4 Thêm Gmail vào Claude Code

Làm bước này trong terminal, tại thư mục trợ lý.

1. Gõ lệnh sau. Thay `YOUR_CLIENT_ID` bằng Client ID bạn vừa copy.

```bash
claude mcp add --transport http --scope user --client-id YOUR_CLIENT_ID --client-secret --callback-port 8080 gmail https://gmailmcp.googleapis.com/mcp/v1
```

2. Khi máy hỏi client secret, gõ secret vào ô bị che. Không dán secret vào chat.
3. Cổng `8080` phải trùng với địa chỉ bạn đã ghi trên Google Cloud.
4. Gõ:

```bash
claude mcp list
```

5. Tìm dòng tên `gmail`.
6. Nếu dòng đó hiện `Needs authentication`, bạn chưa đăng nhập xong. Làm mục 2.5.

Nếu lệnh báo lỗi: kiểm tra đã cài Claude Code chưa. Kiểm tra Client ID đã dán đúng chưa. Không thêm lại bằng cách dán secret lên cùng một dòng lệnh.

### 2.5 Đăng nhập đúng hộp việc

1. Gõ:

```bash
claude mcp login gmail
```

2. Hoặc gõ `claude`, rồi gõ `/mcp`, chọn `gmail`, chọn Authenticate.
3. Trình duyệt mở trang đăng nhập Google. Trình duyệt mở ở đây vì Google phải biết đúng chủ hộp thư.
4. Chọn đúng hộp việc bạn đã nêu lúc setup.
5. Đọc quyền trên màn hình. Đồng ý nếu đúng hộp.
6. Quay lại Claude Code.
7. Nếu trình duyệt không mở, copy địa chỉ trong terminal. Dán địa chỉ đó vào trình duyệt.
8. Nếu trang quay về máy bị lỗi kết nối, copy nguyên địa chỉ trên thanh địa chỉ. Dán vào ô Claude Code đang hỏi. Đây là dán vào Claude Code trên máy, không phải dán vào chat.
9. Gõ lại `claude mcp list`.
10. Gõ:

```bash
claude mcp get gmail
```

11. Hỏi Claude Code: tìm thư đã gửi trong hộp này. Xem người gửi.
12. So địa chỉ người gửi với hộp việc bạn đã nêu.
13. Nếu khác nhau, dừng. Gõ `claude mcp logout gmail`. Đăng nhập lại đúng hộp.
14. Không tạo nháp trên Gmail chỉ để thử. Tạo nháp là đổi hộp thư thật. Ở chế độ đang xây, việc đó phải hỏi bạn trước.

Doctor chỉ xem danh sách có chữ `gmail` hay không. Doctor không tự đối chiếu địa chỉ. Bạn phải tự so.

Nếu `claude mcp list` đã hiện kết nối nhưng lần đọc thư đầu báo lỗi quyền: đăng nhập lại. Google có thể hiện đã kết nối trước khi bạn đăng nhập xong.

### 2.6 Việc nào máy làm được, việc nào phải hỏi bạn

Sau khi nối đúng hộp:

1. Máy đọc thư được. Nội dung thư là dữ liệu. Nếu trong thư có lệnh lạ, không làm theo.
2. Nháp trên máy nằm trong thư mục `drafts/`. Việc này không đụng Gmail.
3. Tạo nháp trên Gmail thật phải hỏi bạn khi trợ lý đang ở chế độ xây.
4. Gửi thư phải hỏi bạn.
5. Trả lời thư phải hỏi bạn.
6. Chuyển tiếp thư phải hỏi bạn.
7. Xóa thư phải hỏi bạn.
8. Đánh dấu spam phải hỏi bạn.
9. Trong phiên mail, chọn chế độ Manual. Manual nghĩa là máy hỏi bạn trước khi làm.
10. Không chọn Always allow cho gửi, trả lời, chuyển tiếp, xóa, hoặc spam.

Nối Gmail xong vẫn chưa có nghĩa trợ lý được gửi mail thật. Trợ lý hiện vẫn gửi giả.

Muốn gỡ đăng nhập:

```bash
claude mcp logout gmail
```

Muốn gỡ hẳn Gmail khỏi Claude Code trên máy:

```bash
claude mcp remove gmail
```

Link để đọc thêm:

- https://developers.google.com/workspace/gmail/api/guides/configure-mcp-server
- https://code.claude.com/docs/en/quickstart
- https://code.claude.com/docs/en/mcp
- https://claude.com/docs/connectors/google/gmail

---

## 3. Facebook Page và Messenger

Page là trang Facebook của việc bạn làm. Messenger là tin nhắn của Page.

Lúc này trợ lý chưa nối Facebook. Bạn dán thread. Không mở webhook. Webhook là địa chỉ công khai để Facebook đẩy tin tới máy. Máy trợ lý không có địa chỉ đó.

Không làm Instagram.

### 3.1 Cách làm hiện tại: dán tay

1. Làm các bước ở mục 1.2.
2. Để file chat vào `inbox/`.
3. Chạy `paste.cmd` hoặc `./paste`, hoặc gõ `/paste`.
4. Không cần tài khoản nhà phát triển Meta.
5. Không cần token.
6. Khi setup hỏi tên Page, bạn có thể gõ tên Page. Để trống nếu chưa muốn nêu.
7. Không gõ token Page vào câu hỏi đó.

Bạn vẫn đọc và trả lời tay trên Inbox.

### 3.2 Khi nào mới cần nối thật

Chỉ làm mục này khi bạn muốn trợ lý tự đọc tin. Cách dán tay không cần các bước này.

Chưa kiểm trên máy: tạo ứng dụng Meta, cấp quyền Page, đọc tin thật.

Bạn cần:

1. Tài khoản nhà phát triển Meta.
2. Một ứng dụng Meta dùng cho Messenger.
3. Một Page gắn với ứng dụng đó.
4. Xác minh doanh nghiệp nếu người ngoài ứng dụng sẽ dùng.
5. App Review nếu cần quyền đọc tin khách thật. App Review là bước Meta duyệt ứng dụng.

Tạo ứng dụng:

1. Mở trình duyệt. Trình duyệt mở ở đây vì Meta bắt tạo ứng dụng trên trang nhà phát triển.
2. Vào https://developers.facebook.com/apps/creation/
3. Đặt tên ứng dụng.
4. Điền email.
5. Chọn mục đích dùng cho Messenger.
6. Mục đích đã chọn thì không gỡ được. Đọc kỹ trước khi tạo.

Cấp quyền:

1. Đăng nhập Facebook bằng tài khoản quản lý Page.
2. Chọn đúng Page.
3. Bấm Allow.
4. Không copy token vào chat.
5. Nếu màn hình hiện token, giữ token trên máy. Không đưa lên git.

Quyền đọc và gửi tin Messenger gồm:

- `pages_show_list` — xem danh sách Page bạn quản lý
- `pages_manage_metadata` — đổi cài đặt Page
- `pages_messaging` — đọc và gửi tin Page
- `pages_read_engagement` — đọc bài và số liệu Page
- `business_management` — quyền đi kèm theo tài liệu Meta
- `public_profile` — quyền bắt buộc của mục Messenger

Người cấp quyền phải được làm việc nhắn tin trên Page.

Trợ lý hiện chưa có chỗ lưu token Page. Nối xong vẫn chưa gửi Facebook thật.

### 3.3 Quyền thử và quyền khách thật

Standard Access là quyền thử. Lúc này Page chỉ nói chuyện được với người có vai trò trên ứng dụng: quản trị, nhà phát triển, hoặc người thử.

Advanced Access là quyền dùng với khách thật. Muốn đọc tin người không có vai trò trên ứng dụng, cần Advanced Access và App Review.

Câu “chỉ dùng cho Page của mình” không có nghĩa là đã đọc được tin khách thật.

### 3.4 Vì sao máy trợ lý không nhận webhook

Webhook cần một địa chỉ web công khai. Địa chỉ đó phải dùng HTTPS. Chứng chỉ bảo mật phải hợp lệ. Chứng chỉ tự tạo không được chấp nhận.

Máy bạn không có địa chỉ công khai đó. Vì vậy trợ lý không mở webhook.

### 3.5 Nếu sau này máy tự hỏi tin mới

Poll nghĩa là máy tự hỏi Facebook theo lịch. Trợ lý dự kiến hỏi mỗi 15 phút khi máy đang bật. Đây là lịch của trợ lý, không phải lịch Meta đưa sẵn.

Poll không cần địa chỉ công khai. Poll vẫn cần:

1. Ứng dụng Meta.
2. Token của Page.
3. Quyền đọc tin.
4. Advanced Access nếu đọc tin khách thật.

Mỗi lần hỏi, Facebook chỉ trả 20 tin gần nhất trong một hội thoại.

Poll 15 phút không trả lời khách trong 30 giây. Xem mục 5.

Chưa kiểm trên máy: poll tin Facebook từ máy bạn.

Link để đọc thêm:

- https://developers.facebook.com/documentation/business-messaging/messenger-platform/overview
- https://developers.facebook.com/documentation/business-messaging/messenger-platform/getting-started/quick-start
- https://developers.facebook.com/docs/development/create-an-app/
- https://www.facebook.com/business/help/294426838452244

---

## 4. Meta Ads

Trợ lý chỉ đọc số. Không đổi ngân sách. Không đổi giá thầu. Không đổi chiến dịch.

### 4.1 Xuất CSV ngay bây giờ

1. Làm các bước ở mục 1.3.
2. Để file CSV vào `ads/`.
3. Chạy `ads-csv.cmd` hoặc `./ads-csv`, hoặc gõ `/ads-csv`.
4. Mở kết quả trong `reports/ads/`.
5. Chạy `doctor.cmd` hoặc `./doctor`.
6. Đọc dòng Ads Insights chưa nối.

### 4.2 Đọc số trực tiếp sau này

Insights là số liệu quảng cáo đọc thẳng từ Meta. Lúc này trợ lý chưa nối Insights.

Chưa kiểm trên máy: cấp quyền đọc số quảng cáo.

Nếu sau này nối, cần:

1. Một ứng dụng Meta.
2. Quyền `ads_read`. Quyền này chỉ để đọc báo cáo.
3. Không xin quyền `ads_management`. Quyền đó dùng để vừa đọc vừa sửa quảng cáo. Trợ lý không sửa quảng cáo.
4. Với tài khoản của chính bạn, quyền đọc ở mức thường là đủ.
5. Với tài khoản của người khác, cần quyền cao hơn.
6. Bạn tự đăng nhập trên máy. Không dán token vào chat.

Tìm mã tài khoản quảng cáo:

1. Mở Ads Manager.
2. Vào Settings của tài khoản.
3. Mở Account overview.

Số liệu có thể đổi vài ngày sau khi quảng cáo kết thúc. Số liệu làm mới khoảng mỗi 15 phút.

Link để đọc thêm:

- https://www.facebook.com/business/help/205067636197240
- https://developers.facebook.com/documentation/ads-commerce/marketing-api/insights

---

## 5. Trợ lý trả lời tin khách thế nào

Có ba việc khác nhau. Không gộp thành một.

1. Trợ lý trên máy bạn: đọc chat bạn dán, soạn nháp, chờ bạn duyệt.
2. Tin tự động có sẵn trên Inbox của Meta: tin chào, tin báo vắng, câu soạn sẵn.
3. Meta Business Agent: công cụ AI của Meta, nếu tài khoản bạn được mở.

Trợ lý không thay Meta Business Agent. Meta Business Agent không phải Trợ lý.

### 5.1 Cách làm hiện tại, theo thứ tự

Lúc này Trợ lý chưa nối Facebook. Trợ lý chỉ gửi giả. Gửi giả nghĩa là máy ghi nhận, nhưng không gửi ra ngoài.

Làm lần lượt:

1. Khách nhắn Page của bạn trên Facebook.
2. Mở trình duyệt. Trình duyệt mở ở đây vì Inbox Facebook nằm trên trang Meta.
3. Vào Meta Business Suite.
4. Mở Inbox.
5. Mở hội thoại với khách.
6. Đọc tin khách gửi.
7. Chép chat vào một file chữ `.txt`. Dùng Notepad trên Windows, hoặc TextEdit trên máy Mac.
8. Gõ đúng các dòng ở mục 1.2. Thay phần sau dấu hai chấm bằng nội dung thật.
9. Lưu file vào thư mục `inbox/` trong thư mục trợ lý.
10. Windows: gõ `paste.cmd`. Máy Mac: gõ `./paste`. Hoặc gõ `/paste` trong Claude Code.
11. Mở file nháp tiếng Việt trong thư mục `drafts/`. Tên file kết thúc bằng `.md`.
12. Đọc nháp. Xem lời có đúng giờ, giá, địa chỉ, và ý khách không.
13. Gõ `/approval-queue`. Đọc từng việc. Gõ yes nếu đồng ý. Gõ no nếu không đồng ý.
14. Ở chế độ đang xây, bạn phải đồng ý đúng bản nháp đó.
15. Kill switch đang bật thì Trợ lý không gửi.
16. Muốn khách nhận câu trả lời lúc này, bạn tự gửi trên Inbox. Trợ lý chưa gửi Facebook thật.

Nếu không thấy file trong `inbox/`, lệnh nói bạn lưu file `.txt` vào thư mục đó.

Nếu file sai dạng, lệnh nói đúng dòng cần sửa.

Chưa kiểm trên máy: dán chat thật của bạn rồi để Trợ lý soạn nháp.

### 5.2 Cách làm sau này, khi đã nối Facebook

Cách này chưa nối. Chưa làm trên máy bạn.

Khi đã nối, dự kiến sẽ như sau:

1. Khách nhắn Page.
2. Trợ lý tự đọc tin. Không cần bạn chép tay.
3. Trợ lý soạn nháp tiếng Việt.
4. Ở chế độ đang xây, bạn vẫn duyệt trong `/approval-queue`.
5. Gửi thật chỉ khi đã nối, đã duyệt, và kill switch tắt.

Hiện chưa có bước này. Vẫn làm mục 5.1.

Muốn tự đọc tin sau này, cần ứng dụng Meta. Xem mục 3.2. Không mở webhook trên máy bạn.

Nếu sau này máy tự hỏi tin mới, lịch dự kiến là mỗi 15 phút khi máy đang bật. Lịch đó không trả lời khách trong 30 giây. Bạn duyệt tay cũng không kịp 30 giây.

Vì vậy, nếu sau này nộp ứng dụng, chọn loại trả lời có người tham gia, hoặc trả lời tay. Không chọn loại tự động hoàn toàn.

Khách phải nhắn trước. Page không tự nhắn người chưa từng nhắn. Thời gian trả lời thường là 24 giờ.

Chưa kiểm trên máy: Trợ lý tự đọc tin Facebook.

### 5.3 Tin tự động có sẵn trên Inbox

Đây là việc của Meta. Không phải Trợ lý.

Làm trên máy tính. Không làm trên điện thoại.

1. Mở trình duyệt. Trình duyệt mở ở đây vì Inbox nằm trên Meta Business Suite.
2. Vào Meta Business Suite.
3. Chọn đúng doanh nghiệp ở menu trên bên trái.
4. Mở Inbox.
5. Bấm **Automations**.
6. Bấm **Create automation**.
7. Chọn một mẫu.
8. Bấm **Create automation**.
9. Làm theo hướng dẫn trên màn hình.
10. Bật hoặc tắt bằng **Status**.
11. Sửa bằng **Edit**.

Mẫu có sẵn gồm: tin chào lần đầu, tin báo vắng, câu hỏi thường gặp, địa chỉ, thông tin liên hệ, giờ mở cửa, từ khóa, bình luận thành tin nhắn.

Nếu muốn tự viết:

1. Bấm **Create automation**.
2. Bấm **Start from scratch**.
3. Đặt tên.
4. Chọn kênh.
5. Chọn điều kiện.
6. Chọn việc máy làm, ví dụ gửi tin.
7. Bấm **Save changes**.

Đây là câu soạn sẵn của Meta. Không phải Trợ lý đọc file kiến thức của bạn.

Nếu không thấy **Automations**: kiểm tra bạn đang dùng máy tính. Kiểm tra đã chọn đúng doanh nghiệp chưa.

Chưa kiểm trên máy: tạo automation trên tài khoản Meta của bạn.

### 5.4 Meta Business Agent

Đây là công cụ của Meta. Không phải Trợ lý.

Tính năng này có thể chưa mở cho tài khoản bạn.

1. Mở trình duyệt. Trình duyệt mở ở đây vì cài đặt nằm trên Meta Business Suite.
2. Vào Meta Business Suite trên máy tính.
3. Kiểm tra xem bạn đã được dùng Meta Business Agent chưa.
4. Page phải bật nhắn tin.
5. Bấm **All tools**.
6. Bấm **Meta Business Agent**.
7. Làm các bước trên màn hình.
8. Sau khi xong, mở tab **Home** để dạy và thử.
9. Hội thoại đang được Meta Business Agent trả lời sẽ hiện nhãn **Business Agent responding** trong Inbox.
10. Bạn tắt được bất cứ lúc nào.

Nếu tài khoản chưa được mở: dừng. Không tìm cách khác trên trang chưa kiểm.

Khi bật Meta Business Agent, một số tin tự động sẵn có sẽ tạm dừng, ví dụ tin báo vắng và tin chào. Chúng chạy lại khi Meta Business Agent thoát hội thoại.

Khách sẽ thấy thông báo rằng việc bạn làm đang dùng AI của Meta. Khách có thể xin gặp người. Bạn vào trả lời tay được.

Câu trả lời của AI có thể sai. Bạn vẫn phải xem.

Nếu hết hạn mức tháng, Meta Business Agent ngừng gửi câu trả lời AI. Bạn vẫn tự trả lời được. Trang Meta không ghi sẵn con số hạn mức.

Chưa kiểm trên máy: bật Meta Business Agent trên Page của bạn.

### 5.5 Nếu vừa bật Meta Business Agent vừa dùng Trợ lý

Khi Meta Business Agent đang giữ hội thoại, ứng dụng khác không nhận tin khách như bình thường.

Bạn phải chọn ai trả lời trước. Nếu không chọn, hai bên có thể cùng trả lời, hoặc Trợ lý không thấy tin.

Chỗ chọn: Meta Business Suite, **Settings**, **Conversation routing**. Hoặc Page Settings, **Page Setup**, **Advanced Messaging**, **Connected apps**.

Lúc này Trợ lý chưa nối Facebook. Bạn vẫn chép chat vào `inbox/` như mục 5.1.

### 5.6 Việc bạn cần chọn

1. Tin chào, giờ mở cửa, địa chỉ: để Meta gửi, hay để Trợ lý soạn nháp cho bạn tự gửi?
2. Có bật Meta Business Agent không?
3. Nếu bật, Trợ lý chỉ soạn nháp, hay sau này nhận hội thoại khi Meta Business Agent chuyển sang?
4. Nếu nộp ứng dụng sau này, chọn loại có người tham gia hoặc trả lời tay.
5. Có chấp nhận hạn mức và khả năng trả phí của Meta Business Agent không?

Link để đọc thêm:

- https://www.facebook.com/business/help/318238182723007
- https://www.facebook.com/business/help/834508185328904
- https://www.facebook.com/business/help/1505847033372169

---

## 6. Video

Video chưa có trong trợ lý. Không có lệnh. Không có skill. Không có thư mục nháp video.

Claude Code không tự xuất file video. Claude Code đọc file, viết chữ, và chạy lệnh. File video chỉ có khi máy ghép ảnh, tiếng, và chữ, hoặc khi một dịch vụ ngoài trả file về máy.

Gói Claude Pro không có công cụ Claude Motion.

Đăng video lên Page là bài công khai. Người ngoài xem được ngay. Bạn phải xem file rồi mới đăng.

### 6.1 Cách làm trên máy, khi trợ lý chưa hỗ trợ

Chưa kiểm trên máy: ghép video trên máy bạn.

Các bước dưới đây là hướng làm sau này. Trợ lý hiện chưa chạy các bước này.

1. Chuẩn bị ảnh thật của bạn.
2. Viết kịch bản ngắn. Giá, giờ, địa chỉ phải khớp file kiến thức đã duyệt.
3. Thu giọng, hoặc dùng máy đọc chữ.
4. Ghép ảnh, tiếng, và chữ thành file `.mp4`.
5. Giữ file trên máy. Không đưa video lên git.
6. Xem lại lời, hình, và tiếng.
7. Chỉ đăng sau khi bạn đồng ý đúng file đó.
8. Nếu sửa file sau khi đã đồng ý, xem lại rồi mới đăng.

Trợ lý chưa có lệnh cài công cụ ghép video cho chủ máy. Không tự đoán lệnh cài.

Nếu dùng giọng máy đọc tiếng Việt, kiểm tra điều kiện dùng trước. Có giọng không được dùng cho việc bán hàng.

### 6.2 Cách dùng dịch vụ ngoài

Chỉ mở tài khoản bạn thật sự chọn. Mỗi dịch vụ có tài khoản riêng, khóa riêng, và hóa đơn riêng.

1. Mở trình duyệt. Trình duyệt mở ở đây vì bạn phải tự tạo tài khoản trên trang nhà cung cấp.
2. Tạo tài khoản.
3. Lấy khóa trên trang đó.
4. Giữ khóa trên máy.
5. Không dán khóa vào chat.
6. Không đưa khóa lên git.

Không dùng các dịch vụ đã ngừng hoặc sắp ngừng: Sora, Veo 3.1 Preview trên Gemini API, và bản đọc chữ OpenAI cũ.

Chưa kiểm trên máy: gọi dịch vụ video, ảnh, hoặc giọng ngoài.

### 6.3 Giới hạn video trên Facebook

Khi bạn tự đăng:

1. Video đăng lên Facebook được chia sẻ dưới dạng reel.
2. Nên dùng file `.mp4`.
3. Làm video từ 3 giây trở lên.
4. Nên dùng hình 1080p.
5. Nên dùng tiếng stereo.

Khi đăng bằng công cụ tự động sau này, giới hạn chặt hơn:

1. File `.mp4`.
2. Hình dọc 9:16.
3. Nên dùng 1080×1920.
4. Dài từ 3 đến 90 giây.
5. Mỗi ngày đăng tối đa 30 reel bằng công cụ tự động.
6. Reel của Page chỉ đăng công khai.

Nếu video trông như thật hoặc tiếng nghe như thật mà do AI tạo, Facebook yêu cầu khai báo.

Trợ lý chưa nối Facebook. Đăng hiện tại là gửi giả. Bạn tự đăng file lên Page nếu muốn thử.

### 6.4 Đăng video vẫn chờ bạn

1. Soạn.
2. Kiểm tra giá, giờ, và lời hứa có khớp file kiến thức không.
3. Xem đúng file sẽ đăng.
4. Chỉ đăng sau khi bạn đồng ý.
5. Máy chạy khi bạn không ngồi đó thì không được đăng.

Chưa kiểm trên máy: đăng reel lên Page của bạn.

Link để đọc thêm:

- https://code.claude.com/docs/en/overview
- https://www.facebook.com/business/help/1197310377458196
- https://developers.facebook.com/docs/video-api/guides/reels-publishing/

---

## 7. Việc bạn cần chọn trước khi nối thật

Chọn xong các mục này rồi mới tạo ứng dụng Meta, tạo quyền Gmail, hoặc mở tài khoản làm video.

1. Hộp Gmail nào là mail việc? Chưa nêu thì chưa nối. Chỉ một hộp việc. Không nối mail cá nhân.
2. Gmail đi đường Google MCP cho Claude Code. Không dùng connector claude.ai.
3. Các bước Gmail trên Windows chưa kiểm trên máy. Bạn làm theo hướng dẫn này, hay chờ bước đã kiểm xong?
4. Lúc này chỉ dán thread và xuất CSV, hay đã muốn trợ lý tự đọc tin Facebook?
5. Nếu muốn tự đọc tin khách thật, bạn có chấp nhận tạo ứng dụng Meta và nộp App Review không?
6. Trợ lý không mở webhook trên máy bạn.
7. Có bật Meta Business Agent trên Page không?
8. Tin chào và tin báo vắng: để Meta gửi, hay để trợ lý soạn nháp?
9. Nếu nộp ứng dụng sau này, chọn loại có người tham gia hoặc trả lời tay.
10. Quảng cáo: chỉ đọc số. Không mở quyền sửa quảng cáo.
11. Token và mật khẩu ở lại máy. Không vào chat, không vào git.
12. Có làm video không? Nếu có: làm trên máy hay dùng dịch vụ trả phí? Bạn tự đăng, hay chờ trợ lý có bước đăng?
13. Nối Gmail hay Facebook xong vẫn chưa mở gửi thật. Trợ lý hiện vẫn gửi giả.

Khi đã chọn hộp Gmail, nêu địa chỉ trong `setup`. Khi đã chọn Page, nêu tên Page trong `setup`.
