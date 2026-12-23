# Thư mục chat dán tay

Đây là lối tạm khi Facebook chưa nối. Đường chính là webhook HTTPS công khai. Máy nhà chưa có địa chỉ đó.

Khi chưa nối, để file chat Facebook thật vào thư mục này.

Mỗi file là một file chữ `.txt`. Trợ lý đọc các dòng:

```text
Kênh: Facebook Messenger (dán tay, chưa nối connector)
Người gửi: tên-khách
Thread: mã-hội-thoại
Cửa sổ: mở
Nội dung: tin khách gửi
```

File thật ở lại máy bạn. Không đưa lên git.

Mẫu generic nằm trong `samples/inbox/`. Đó không phải chỗ lưu chat thật.

Windows: gõ `paste.cmd`. Máy Mac: gõ `./paste`. Trong Claude Code: gõ `/paste`.
