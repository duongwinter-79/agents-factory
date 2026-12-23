# agents-factory

Nhà máy agent local. Lát cắt hiện tại: khung thư mục, knowledge mẫu, queue, audit, kill switch, báo cáo ngày tiếng Việt, và harness gửi.

Chưa nối Gmail, Facebook, hay ads. Hộp Gmail việc vẫn chưa xác nhận. Không có token trong repo.

## Mặc định an toàn

- Mode: `development` (`state/mode`). Thiếu file thì coi như development.
- Kill switch: `on` (`state/kill_switch`). Thiếu file thì coi như bật.
- Hạn mức reply auto: 30 / ngày.
- Cap token/usage: không đặt.

Mọi gửi đi qua send gate. Lát cắt này chỉ gửi giả (`fake_send`). Gửi giả khi chưa có approve của chủ bị từ chối. Gửi khi kill switch bật bị từ chối.

## Chạy

```bash
python3 -m factory status
python3 -m factory check samples/drafts/faq-hours.json
python3 -m factory send samples/drafts/faq-hours.json
python3 -m factory report --from-samples
python3 -m unittest discover -s tests -v
```

Báo cáo ngày ghi vào `reports/daily/YYYY-MM-DD.md`.

Kế hoạch: `plans/agents-factory.plan.md`.
