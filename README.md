# agents-factory

Trợ lý agent local. Chủ chạy lệnh terminal hoặc skill Claude Code. Không cần học Python. Không cần mở trình duyệt tìm bộ cài.

Gmail đọc được thư và soạn nháp sau khi chủ nối (`gmail-connect.cmd` hoặc `./gmail-connect`), chưa gửi thật. Chưa nối Facebook live hay ads Insights. Hộp Gmail việc vẫn chưa xác nhận. Không có token trong repo.

File theo chủ máy (`knowledge/`, `language/style.json`, `state/`, queue, drafts, logs, reports, `ads/`) nằm local và bị gitignore. Mẫu generic ở `samples/`.

## Mặc định an toàn

- Mode: `development` (`state/mode`). Thiếu file thì coi như development.
- Kill switch: `on` (`state/kill_switch`). Thiếu file thì coi như bật.
- Hạn mức reply auto: 30 / ngày.
- Cap token/usage: không đặt.
- Factory không tự promote.
- File cấu hình hỏng thì lane auto dừng.

Mọi gửi đi qua send gate. Hiện chỉ gửi giả. Gửi giả khi chưa có approve của chủ bị từ chối. Mỗi approve gửi được một lần, đúng bản chủ đã xem. Gửi khi kill switch bật bị từ chối. Không đổi ngân sách ads.

## Chủ chạy lệnh

Windows, trong terminal tại thư mục trợ lý:

```bash
setup.cmd
doctor.cmd
ads-csv.cmd
approve.cmd
kill-switch.cmd
```

macOS hoặc máy khác:

```bash
./setup
./doctor
./ads-csv
./approve
./kill-switch
```

`setup` hỏi ngành, đối tượng, giọng, Gmail nếu chủ nêu, Page nếu chủ nêu. Skill `/setup` gọi cùng lệnh.

`approve` hiện từng nháp và hỏi mã để duyệt. `kill-switch --off` tắt kill switch. Hai việc này chỉ làm được trong terminal của chủ, không làm qua Trợ lý. Giới hạn của lớp bảo vệ: `docs/safety-model.md`.

Giá, giờ và địa chỉ chỉ sửa trong `knowledge/prices.md`, `hours.md`, `address.md`. Template chỉ giữ câu chữ, và có `{{prices}}`, `{{hours}}`, `{{address}}` để Trợ lý điền số mới nhất.

Facebook live chưa nối. Kế hoạch là hỏi Meta mỗi 15 phút khi máy bật, không mở webhook. Bước này chưa làm. Trợ lý chưa nhận tin khách và chưa trả lời khách cho đến khi nối xong.

Để file CSV Ads Manager vào `ads/`, rồi chạy `ads-csv.cmd` hoặc `./ads-csv`. Skill `/ads-csv` gọi cùng lệnh. Kết quả tiếng Việt ghi vào `reports/ads/`. Không đổi ngân sách, giá thầu, hay chiến dịch. Không cần token.

Nếu máy thiếu bộ chạy nội bộ, chạy một lệnh:

- Windows: `winget install --id Python.Python.3.12 -e`
- macOS: `brew install python`
- Máy Linux: `sudo apt-get install -y python3`

Rồi chạy lại setup.

## Skill Claude Code

- `/setup` — gọi lệnh setup, hỏi chủ bằng tiếng Việt
- `/doctor` — gọi lệnh doctor; không in secret
- `/language` — hỏi và học cách nói tiếng Việt của chủ hiện tại
- `/ads-csv` — đọc CSV trong `ads/`, viết kết quả tiếng Việt vào `reports/ads/`
- `/daily-report` — tạo hoặc mở báo cáo ngày tiếng Việt
- `/approval-queue` — xem hàng chờ, từ chối một việc; duyệt bằng lệnh `approve`
- `/kill-switch` — xem trạng thái; chỉ chủ tắt
- `/usage` — cửa sổ 5 giờ / tuần và đề xuất cap

Báo cáo ngày ghi vào `reports/daily/YYYY-MM-DD.md`, kèm mẫu 5 tin và thông báo usage.

Hướng dẫn cài và nối Trợ lý: `docs/external-service-setup.md`. Mục tiêu là nhận tin khách trên Page sau khi nối Meta.

Kế hoạch: `plans/agents-factory.plan.md`.
