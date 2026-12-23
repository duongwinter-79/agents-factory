# Mẫu dùng chung

Các file trong `samples/` là mẫu generic, được giữ trong git.

File theo từng chủ máy **không** nằm trong git. Chủ gõ `/setup` trong Claude Code để tạo bản local từ các mẫu này:

- `knowledge/`
- `language/style.json`
- `language/corrections.jsonl`
- `state/`
- `connectors/*.json`
- `queue/`, `drafts/`, `logs/`, `reports/`
- `inbox/` — file chat Facebook, chỉ dùng khi chưa nối webhook
- `ads/` — file CSV Ads Manager của chủ

Không ghi danh tính người thử máy vào mẫu.
