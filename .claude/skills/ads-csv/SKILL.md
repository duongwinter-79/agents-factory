---
name: ads-csv
description: Đọc file CSV Ads Manager chủ đã để trong ads/, viết kết quả tiếng Việt vào reports/ads/. Không đổi ngân sách, bid, hay chiến dịch. Không dùng token live. Chủ chỉ gõ /ads-csv.
when_to_use: Khi chủ muốn phân tích quảng cáo từ file CSV, đưa file Ads Manager, hoặc hỏi số ads.
user-invocable: true
disable-model-invocation: true
argument-hint: "[tên-file.csv]"
allowed-tools: Bash(./ads-csv) Bash(./ads-csv *) Bash(ads-csv.cmd) Bash(ads-csv.cmd *) Bash(.claude/run-factory ads-csv) Bash(.claude/run-factory ads-csv *) Bash(.claude/run-factory.cmd ads-csv) Bash(.claude/run-factory.cmd ads-csv *) Read
---

# Ads CSV

Mục đích: đọc file CSV Ads Manager chủ đã lưu, viết kết quả tiếng Việt chủ mở được. Nói tiếng Việt. Chủ chỉ gõ `/ads-csv`. Không bảo chủ gõ lệnh máy. Không bảo chủ chạy Python.

## Chủ làm gì

1. Xuất CSV từ Ads Manager.
2. Để file vào thư mục `ads/`.
3. Gõ `/ads-csv`.
4. Nếu có nhiều file, chủ nêu tên file. Skill gọi lệnh phân tích với tên đó.

Windows, nếu chủ muốn dùng terminal:

```bash
ads-csv.cmd
```

Máy Mac hoặc máy khác:

```bash
./ads-csv
```

## Skill nói lại

- Đã đọc file nào
- Kết quả tiếng Việt nằm ở `reports/ads/`
- Spend, impressions, clicks, CTR, CPC nếu đọc được
- Không bịa số. Không đọc được thì nói rõ
- Nhà máy không đổi ngân sách, giá thầu, hay chiến dịch
- Không dùng token quảng cáo live
- Chủ tự sửa trên trang quảng cáo nếu cần

Nếu thiếu file hoặc sai dạng, nói bằng tiếng Việt việc chủ cần sửa. Bảo xuất lại CSV, không bảo xuất Excel.

File thật nằm trong `ads/`. Không đưa lên git. Mẫu ở `samples/ads/`.

## Cấm

- Không bảo chủ gõ lệnh máy.
- Không bảo chủ chạy Python.
- Không đổi ngân sách, bid, hay trạng thái chiến dịch.
- Không xin token ads. Không nối Insights live.
- Không bịa số.
- Không lưu CSV thật vào `samples/`.
- Không in secret.
