---
name: ads-csv
description: Phân tích file CSV xuất từ Ads Manager mà chủ đã để trong ads/, rồi ghi kết quả tiếng Việt vào reports/ads/. Chỉ đọc số liệu, không thay đổi ngân sách, giá thầu hay chiến dịch, và không dùng token. Chủ chỉ cần gõ /ads-csv.
when_to_use: Khi chủ muốn phân tích quảng cáo từ file CSV, đưa file Ads Manager, hoặc hỏi về số liệu quảng cáo.
user-invocable: true
disable-model-invocation: true
argument-hint: "[tên-file.csv]"
allowed-tools: Bash(./ads-csv) Bash(./ads-csv *) Bash(ads-csv.cmd) Bash(ads-csv.cmd *) Bash(.claude/run-factory ads-csv) Bash(.claude/run-factory ads-csv *) Bash(.claude/run-factory.cmd ads-csv) Bash(.claude/run-factory.cmd ads-csv *) Read
---

# Phân tích quảng cáo từ file CSV

Mục đích: đọc file CSV mà chủ xuất từ Ads Manager và viết kết quả tiếng Việt để chủ mở xem. Hãy trả lời bằng tiếng Việt. Chủ chỉ cần gõ `/ads-csv`; đừng yêu cầu chủ tự gõ lệnh hay chạy Python.

## Việc của chủ

1. Xuất file CSV từ Ads Manager.
2. Lưu file vào thư mục `ads/`.
3. Gõ `/ads-csv`.
4. Nếu trong thư mục có nhiều file, cho biết tên file cần phân tích. Skill sẽ chạy lệnh với đúng tên đó.

Nếu chủ thích dùng terminal thì có thể chạy trực tiếp.

Windows:

```powershell
.\ads-csv.cmd
```

macOS hoặc Linux:

```bash
./ads-csv
```

## Nội dung cần báo lại cho chủ

- Đã đọc file nào, và kết quả nằm ở đâu trong `reports/ads/`.
- Chi tiêu (spend), lượt hiển thị (impressions), lượt nhấp (clicks), CTR và CPC, nếu đọc được. Số nào không đọc được thì nói rõ là không đọc được.
- Trợ lý không thay đổi ngân sách, giá thầu hay chiến dịch, và không dùng token quảng cáo. Nếu cần điều chỉnh, chủ tự làm trên trang quảng cáo.

Nếu thiếu file hoặc file sai định dạng, hãy giải thích bằng tiếng Việt chủ cần sửa gì. Đề nghị chủ xuất lại dạng CSV, không phải Excel.

File thật của chủ nằm trong `ads/` và không được đưa lên git. File ví dụ nằm trong `samples/ads/`.

## Những điều không được làm

- Không yêu cầu chủ tự gõ lệnh hay chạy Python.
- Không thay đổi ngân sách, giá thầu hay trạng thái chiến dịch.
- Không xin token quảng cáo và không kết nối Ads Insights.
- Không bịa số liệu.
- Không lưu file CSV thật vào `samples/`.
- Không hiển thị thông tin bí mật.
