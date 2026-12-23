# agents-factory

Nhà máy agent local. Có khung thư mục, knowledge mẫu, queue, audit, kill switch, harness gửi, phân tích ads từ CSV, Facebook dán tay, báo cáo ngày tiếng Việt, và kiểm tra promote.

Chưa nối Gmail, Facebook live, hay ads Insights. Hộp Gmail việc vẫn chưa xác nhận. Không có token trong repo.

## Mặc định an toàn

- Mode: `development` (`state/mode`). Thiếu file thì coi như development.
- Kill switch: `on` (`state/kill_switch`). Thiếu file thì coi như bật.
- Hạn mức reply auto: 30 / ngày.
- Cap token/usage: không đặt.
- Factory không tự promote.

Mọi gửi đi qua send gate. Hiện chỉ gửi giả. Gửi giả khi chưa có approve của chủ bị từ chối. Gửi khi kill switch bật bị từ chối. Không đổi ngân sách ads.

## Chạy

File theo chủ máy (`knowledge/`, `language/style.json`, `state/`, queue, drafts, logs, reports) nằm local và bị gitignore. Mẫu generic ở `samples/`. Tạo khung local bằng init.

```bash
python3 -m factory init
python3 -m factory status
python3 -m factory ads --csv samples/ads/meta-ads-manager.csv
python3 -m factory facebook-draft samples/inbox/facebook-hours.txt
python3 -m factory facebook-reply samples/drafts/faq-hours.json
python3 -m factory facebook-post samples/drafts/facebook-post.json
python3 -m factory report --from-samples
python3 -m factory promote-check
python3 -m unittest discover -s tests -v
```

Báo cáo ngày ghi vào `reports/daily/YYYY-MM-DD.md`, kèm mẫu 5 tin và thông báo usage.

## Skill Claude Code

Trong phiên Claude Code tại repo này:

- `/doctor` — kiểm tra máy, Claude Code, MCP; không in secret
- `/setup` — init khung local, rồi cấu hình Gmail, Facebook, cách chạy; hỏi chủ nêu hộp Gmail
- `/daily-report` — tạo hoặc mở báo cáo ngày tiếng Việt
- `/approval-queue` — hàng chờ và yes/no một việc
- `/kill-switch` — xem trạng thái; chỉ chủ tắt
- `/usage` — cửa sổ 5 giờ / tuần và đề xuất cap
- `/language` — hỏi chủ hiện tại ngành, đối tượng, giọng, cách nói; không sửa giá trong knowledge

Kế hoạch: `plans/agents-factory.plan.md`.
