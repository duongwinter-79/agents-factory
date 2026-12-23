---
name: daily-report
description: Tạo hoặc mở báo cáo ngày tiếng Việt của nhà máy agent local. Đọc queue, audit, ads, usage. Không gửi mail.
when_to_use: Khi chủ hỏi báo cáo ngày, daily report, hôm nay thế nào, hoặc muốn mở file reports/daily.
user-invocable: true
argument-hint: "[--from-samples]"
allowed-tools: Bash(python3 -m factory report) Bash(python3 -m factory report *) Bash(python -m factory report) Bash(python -m factory report *) Read
---

# Daily report

Mục đích: tạo hoặc mở báo cáo ngày tiếng Việt. Chủ tự mở file. Không gửi mail.

## Tạo báo cáo

Từ thư mục repo:

```bash
python3 -m factory report
```

Nếu chưa có dữ liệu thật, dùng file mẫu:

```bash
python3 -m factory report --from-samples
```

Lệnh in đường dẫn `reports/daily/YYYY-MM-DD.md`. Mở file đó và tóm tắt cho chủ bằng tiếng Việt.

Cùng ngày còn có:

- `reports/daily/YYYY-MM-DD-usage.md` — thông báo usage
- `reports/daily/YYYY-MM-DD-sample.json` — mẫu tối đa 5 tin auto-send

## Nội dung cần nói với chủ

- Mode và kill switch
- Việc chờ chủ, tin quá hạn hơn 4 giờ
- Auto hôm nay, hạn mức 30 reply
- Usage, cửa sổ 5 giờ / tuần nếu đọc được
- Gmail: ghi “chưa xác nhận hộp việc” nếu còn mở
- Ads: snapshot CSV hoặc `not read`
- Lỗi cổng nếu có
- Mẫu 5 tin cần đọc

## Cấm

- Không bịa số. Nguồn không đọc được thì nói `not read` hoặc `usage not read`.
- Không gửi báo cáo qua mail.
- Không bịa địa chỉ Gmail.
- Không in secret.
