---
name: daily-report
description: Tạo hoặc mở báo cáo ngày bằng tiếng Việt, tổng hợp từ hàng chờ, nhật ký, số liệu quảng cáo và mức sử dụng. Không gửi báo cáo qua mail. Chủ chỉ cần gõ /daily-report.
when_to_use: Khi chủ hỏi báo cáo ngày, daily report, hôm nay thế nào, hoặc muốn mở file trong reports/daily.
user-invocable: true
argument-hint: "[mẫu]"
allowed-tools: Bash(.claude/run-factory report) Bash(.claude/run-factory report *) Bash(.claude/run-factory review-sample *) Bash(.claude/run-factory.cmd report) Bash(.claude/run-factory.cmd report *) Bash(.claude/run-factory.cmd review-sample *) Read
---

# Báo cáo ngày

Mục đích: tạo hoặc mở báo cáo ngày bằng tiếng Việt, rồi tóm tắt cho chủ. Chủ chỉ cần gõ `/daily-report`; đừng yêu cầu chủ tự gõ lệnh. Báo cáo chỉ lưu trên máy, không gửi qua mail.

## Các file được tạo

- `reports/daily/YYYY-MM-DD.md`: báo cáo chính
- `reports/daily/YYYY-MM-DD-usage.md`: thông báo về mức sử dụng Claude Code
- `reports/daily/YYYY-MM-DD-sample.json`: tối đa 5 tin đã gửi tự động, để chủ đọc lại

## Nội dung cần tóm tắt cho chủ

- Chế độ hiện tại và trạng thái kill switch.
- Những việc đang chờ chủ, trong đó nêu rõ tin nào đã chờ quá 4 giờ.
- Số câu trả lời tự động trong ngày, so với hạn mức 30 câu.
- Mức sử dụng trong 5 giờ và trong tuần, nếu đọc được.
- Tình trạng Gmail. Nếu chủ chưa cho biết hộp thư công việc, hãy ghi “chưa xác nhận hộp thư công việc”.
- Số liệu quảng cáo từ file CSV, hoặc `not read` nếu chưa có.
- Các lỗi ở bước kiểm tra trước khi gửi, nếu có.
- 5 tin mẫu chủ cần đọc lại.

## Sau khi chủ đọc tin mẫu

Hiện nguyên văn câu hỏi và câu trả lời của từng tin mẫu, rồi hỏi chủ tin đó đúng hay sai. Chỉ ghi nhận theo câu trả lời của chủ:

- Nếu đúng: `review-sample ID --ok`
- Nếu sai sự thật hoặc gửi sai người: `review-sample ID --wrong`. Khi đó, Trợ lý lập tức quay về chế độ thử nghiệm (`development`).

## Những điều không được làm

- Không yêu cầu chủ tự gõ lệnh.
- Không bịa số liệu. Nguồn nào không đọc được thì ghi `not read` hoặc `usage not read`.
- Không gửi báo cáo qua mail.
- Không tự đoán địa chỉ Gmail.
- Không hiển thị thông tin bí mật.
