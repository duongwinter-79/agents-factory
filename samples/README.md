# File mẫu dùng chung

Các file trong `samples/` là mẫu chung cho mọi người và được lưu trên git.

Dữ liệu riêng của từng máy **không** được lưu trên git. Khi bạn gõ `/setup` trong Claude Code, Trợ lý sẽ dựa vào các mẫu này để tạo bản riêng trên máy của bạn:

- `knowledge/`
- `language/style.json`
- `language/corrections.jsonl`
- `state/`
- `connectors/*.json`
- `queue/`, `drafts/`, `logs/`, `reports/`
- `ads/`, nơi bạn để file CSV xuất từ Ads Manager

Khi sửa file mẫu, đừng ghi thông tin cá nhân của người dùng thử vào đó.
