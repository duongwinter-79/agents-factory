# agents-factory

Đây là Trợ lý AI chạy ngay trên máy tính của bạn, giúp soạn câu trả lời cho khách, theo dõi công việc hằng ngày và phân tích quảng cáo. Bạn điều khiển Trợ lý bằng lệnh trong terminal hoặc bằng skill trong Claude Code. Bạn không cần biết Python, cũng không cần lên mạng tìm bộ cài.

## Trợ lý đang làm được gì

- **Gmail:** đọc thư và soạn câu trả lời nháp, sau khi bạn kết nối bằng `.\gmail-connect.cmd` hoặc `./gmail-connect`. Trợ lý chưa gửi thư thật. Bạn cũng cần cho biết hộp thư công việc là địa chỉ nào.
- **Facebook:** chưa kết nối, nên Trợ lý chưa nhận và chưa trả lời được tin nhắn của khách. Theo kế hoạch, Trợ lý sẽ kiểm tra tin mới từ Meta mỗi 15 phút khi máy đang bật, không dùng webhook.
- **Quảng cáo:** phân tích file CSV xuất từ Ads Manager. Trợ lý chưa đọc số liệu trực tiếp qua Ads Insights.

Kho mã nguồn này không chứa token. Dữ liệu riêng của bạn, gồm `knowledge/`, `language/style.json`, `state/`, `ads/`, thư đã đọc, hàng chờ, bản nháp, nhật ký và báo cáo, chỉ nằm trên máy và không được đưa lên git. Các file mẫu dùng chung nằm trong `samples/`.

## Thiết lập an toàn mặc định

- **Chế độ:** `development`, tức là chế độ thử nghiệm (ghi trong `state/mode`). Nếu thiếu file này, Trợ lý vẫn coi là đang thử nghiệm.
- **Kill switch:** `on`, tức là công tắc dừng gửi đang bật (ghi trong `state/kill_switch`). Nếu thiếu file này, Trợ lý vẫn coi như công tắc đang bật.
- **Số câu trả lời tự động:** tối đa 30 câu mỗi ngày.
- **Giới hạn token/usage:** mặc định không đặt.
- **Chuyển sang chế độ chính thức (`production`):** chỉ bạn mới làm được, Trợ lý không tự chuyển. Hiện chưa có lệnh dành cho bạn để chuyển, nên Trợ lý vẫn ở chế độ thử nghiệm.
- **Khi file cấu hình bị lỗi:** Trợ lý ngừng trả lời tự động.

Mọi câu trả lời đều phải qua một lớp kiểm soát chung gọi là send gate trước khi gửi. Hiện tại, việc gửi mới chỉ là giả lập. Send gate sẽ từ chối nếu kill switch đang bật, hoặc nếu bạn chưa duyệt. Mỗi lần duyệt chỉ gửi được một lần và chỉ áp dụng cho đúng bản bạn đã xem. Trợ lý không bao giờ thay đổi ngân sách quảng cáo.

## Các lệnh chính

Hãy chạy các lệnh này trong terminal, tại thư mục của Trợ lý.

Windows (nhớ gõ cả `.\` ở đầu, vì PowerShell cần phần này):

```powershell
.\setup.cmd
.\doctor.cmd
.\ads-csv.cmd
.\approve.cmd
.\kill-switch.cmd
```

macOS hoặc Linux:

```bash
./setup
./doctor
./ads-csv
./approve
./kill-switch
```

- **`setup`** hỏi về ngành nghề, đối tượng khách hàng, giọng văn, địa chỉ Gmail và tên Page. Câu nào chưa có câu trả lời thì bạn có thể để trống. Skill `/setup` cũng chạy lệnh này.
- **`doctor`** kiểm tra máy và cho biết còn thiếu gì.
- **`approve`** hiện lần lượt từng bản nháp, yêu cầu bạn gõ mã để duyệt, rồi gửi (giả lập) các bản đã duyệt. Nếu kill switch đang bật, các bản đó được giữ lại cho lần chạy sau.
- **`kill-switch --off`** tắt kill switch để cho phép gửi. Sau đó, chạy lại `approve` để gửi các bản đã duyệt.
- **`ads-csv`** đọc file CSV bạn đã để trong `ads/` và ghi kết quả tiếng Việt vào `reports/ads/`. Lệnh này không cần token, cũng không thay đổi ngân sách, giá thầu hay chiến dịch. Skill `/ads-csv` cũng chạy lệnh này.

Riêng việc duyệt và tắt kill switch, bạn phải tự làm trong terminal của mình, không thể nhờ Trợ lý làm hộ. Để biết lớp bảo vệ này còn những giới hạn nào, hãy xem `docs/safety-model.md`.

Sau khi cài đặt, `knowledge/` còn chứa thông tin của một cửa hàng mẫu. Hãy thay bằng thông tin thật của bạn. Khi chưa thay, Trợ lý sẽ không dùng thông tin đó để trả lời khách.

Khi giá, giờ mở cửa hoặc địa chỉ thay đổi, bạn chỉ cần sửa `knowledge/prices.md`, `hours.md` hoặc `address.md`. Các câu trả lời mẫu chỉ chứa phần lời văn, còn `{{prices}}`, `{{hours}}` và `{{address}}` là chỗ để Trợ lý tự điền thông tin mới nhất.

Nếu máy còn thiếu phần mềm nền (Python), hãy chạy lệnh ứng với máy của bạn rồi chạy lại `setup`:

- Windows: `winget install --id Python.Python.3.12 -e`
- macOS: `brew install python`
- Linux: `sudo apt-get install -y python3`

## Các skill trong Claude Code

File `CLAUDE.md` chứa các quy tắc Trợ lý phải tuân theo trong mọi phiên, kể cả khi bạn không gõ skill nào.

- `/setup`: cài đặt và khai báo thông tin ban đầu
- `/doctor`: kiểm tra máy, không hiển thị thông tin bí mật
- `/gmail`: đọc thư mới, tóm tắt và soạn câu trả lời nháp. Trợ lý chỉ tự soạn được câu trả lời về giờ mở cửa, giá và địa chỉ. Với thư khác, bản nháp chỉ báo đã nhận được tin, và bạn có thể sửa bằng `/approval-queue`
- `/language`: học giọng văn tiếng Việt của bạn
- `/ads-csv`: phân tích file CSV trong `ads/`
- `/daily-report`: tạo hoặc mở báo cáo trong ngày
- `/approval-queue`: xem hàng chờ và từ chối bản nháp không phù hợp; muốn duyệt thì dùng lệnh `approve`
- `/kill-switch`: xem trạng thái hoặc bật công tắc dừng gửi; chỉ bạn mới tắt được
- `/usage`: xem mức sử dụng trong 5 giờ và trong tuần, kèm đề xuất giới hạn

Báo cáo ngày được lưu ở `reports/daily/YYYY-MM-DD.md`, kèm 5 tin mẫu để bạn đọc lại và thông báo về mức sử dụng.

## Tài liệu khác

- `docs/external-service-setup.md`: hướng dẫn cài đặt và kết nối Gmail, Facebook
- `docs/safety-model.md`: Trợ lý chặn được gì và chưa chặn được gì
- `plans/agents-factory.plan.md`: kế hoạch của dự án
