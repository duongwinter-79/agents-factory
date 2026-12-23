# agents-factory

Nhà máy agent local. Chủ chạy lệnh terminal hoặc skill Claude Code. Không cần học Python. Không cần mở trình duyệt tìm bộ cài.

Chưa nối Gmail, Facebook live, hay ads Insights. Hộp Gmail việc vẫn chưa xác nhận. Không có token trong repo.

File theo chủ máy (`knowledge/`, `language/style.json`, `state/`, queue, drafts, logs, reports, `inbox/`) nằm local và bị gitignore. Mẫu generic ở `samples/`.

## Mặc định an toàn

- Mode: `development` (`state/mode`). Thiếu file thì coi như development.
- Kill switch: `on` (`state/kill_switch`). Thiếu file thì coi như bật.
- Hạn mức reply auto: 30 / ngày.
- Cap token/usage: không đặt.
- Factory không tự promote.

Mọi gửi đi qua send gate. Hiện chỉ gửi giả. Gửi giả khi chưa có approve của chủ bị từ chối. Gửi khi kill switch bật bị từ chối. Không đổi ngân sách ads.

## Chủ chạy lệnh

Windows, trong terminal tại thư mục nhà máy:

```bash
setup.cmd
doctor.cmd
paste.cmd
```

macOS hoặc máy khác:

```bash
./setup
./doctor
./paste
```

`setup` hỏi ngành, đối tượng, giọng, Gmail nếu chủ nêu, Page nếu chủ nêu. Skill `/setup` gọi cùng lệnh.

Để file chat Facebook `.txt` vào `inbox/`, rồi chạy `paste.cmd` hoặc `./paste`. Skill `/paste` gọi cùng lệnh. Nháp tiếng Việt ghi vào `drafts/`. Việc vào hàng chờ. Chưa gửi.

Nếu máy thiếu bộ chạy nội bộ, chạy một lệnh:

- Windows: `winget install --id Python.Python.3.12 -e`
- macOS: `brew install python`
- Máy Linux: `sudo apt-get install -y python3`

Rồi chạy lại setup.

## Skill Claude Code

- `/setup` — gọi lệnh setup, hỏi chủ bằng tiếng Việt
- `/doctor` — gọi lệnh doctor; không in secret
- `/language` — hỏi và học cách nói tiếng Việt của chủ hiện tại
- `/paste` — đọc file chat trong `inbox/`, soạn nháp tiếng Việt, đưa vào hàng chờ
- `/daily-report` — tạo hoặc mở báo cáo ngày tiếng Việt
- `/approval-queue` — hàng chờ và yes/no một việc
- `/kill-switch` — xem trạng thái; chỉ chủ tắt
- `/usage` — cửa sổ 5 giờ / tuần và đề xuất cap

Báo cáo ngày ghi vào `reports/daily/YYYY-MM-DD.md`, kèm mẫu 5 tin và thông báo usage.

Hướng dẫn thử nhà máy và nối Gmail, Facebook, quảng cáo, chatbot, video: `docs/external-service-setup.md`.

Kế hoạch: `plans/agents-factory.plan.md`.
