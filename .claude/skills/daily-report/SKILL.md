---
name: daily-report
description: Tạo hoặc mở báo cáo ngày tiếng Việt của trợ lý agent local. Đọc queue, audit, ads, usage. Không gửi mail. Chủ chỉ gõ /daily-report.
when_to_use: Khi chủ hỏi báo cáo ngày, daily report, hôm nay thế nào, hoặc muốn mở file reports/daily.
user-invocable: true
argument-hint: "[mẫu]"
allowed-tools: Bash(.claude/run-factory report) Bash(.claude/run-factory report *) Bash(.claude/run-factory review-sample *) Bash(.claude/run-factory.cmd report) Bash(.claude/run-factory.cmd report *) Bash(.claude/run-factory.cmd review-sample *) Read
---

# Daily report

Mục đích: tạo hoặc mở báo cáo ngày tiếng Việt. Chủ chỉ gõ `/daily-report`. Không bảo chủ gõ lệnh máy. Không gửi mail.

## Chủ làm gì

1. Gõ `/daily-report`.
2. Skill tạo báo cáo, mở file, và tóm tắt bằng tiếng Việt.

File báo cáo: `reports/daily/YYYY-MM-DD.md`.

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

## Sau khi chủ đọc mẫu

Hiện nguyên văn câu hỏi và câu trả lời của từng tin mẫu. Hỏi chủ tin đó đúng hay sai. Chỉ ghi theo lời chủ:

- Đúng: `review-sample ID --ok`
- Sai sự thật hoặc sai người nhận: `review-sample ID --wrong`. Trợ lý hạ về development ngay.

## Cấm

- Không bảo chủ gõ lệnh máy.
- Không bịa số. Nguồn không đọc được thì nói `not read` hoặc `usage not read`.
- Không gửi báo cáo qua mail.
- Không bịa địa chỉ Gmail.
- Không in secret.
