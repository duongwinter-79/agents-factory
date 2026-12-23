# Mẫu dùng chung

Các file trong `samples/` là mẫu generic, được giữ trong git.

File theo từng chủ máy **không** nằm trong git. Chạy `python3 -m factory init` để tạo bản local từ các mẫu này:

- `knowledge/`
- `language/style.json`
- `language/corrections.jsonl`
- `state/`
- `connectors/*.json`
- `queue/`, `drafts/`, `logs/`, `reports/`

Không ghi danh tính người thử máy vào mẫu.
