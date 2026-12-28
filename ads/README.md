# Thư mục chứa file quảng cáo

Hãy lưu file CSV xuất từ Ads Manager vào thư mục này. Trợ lý sẽ đọc các cột như `Campaign name`, `Impressions`, `Clicks` và `Amount spent`.

Để phân tích, bạn chạy `.\ads-csv.cmd` trên Windows, `./ads-csv` trên máy Mac, hoặc gõ `/ads-csv` trong Claude Code. Kết quả bằng tiếng Việt nằm trong `reports/ads/`.

Trợ lý chỉ đọc số liệu, không thay đổi ngân sách, giá thầu hay chiến dịch, và không cần token.

File của bạn chỉ nằm trên máy và không được đưa lên git. Thư mục `samples/ads/` có file ví dụ để tham khảo. Đừng lưu số liệu thật vào đó.
