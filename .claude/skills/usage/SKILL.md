---
name: usage
description: Cho chủ biết mức sử dụng Claude Code trong 5 giờ và trong tuần, số token đã đo được, và đề xuất giới hạn (cap) sau vài lần chạy. Không bịa giá token của gói Pro. Chủ chỉ cần gõ /usage.
when_to_use: Khi chủ hỏi về usage, quota, cửa sổ 5 giờ, giới hạn tuần, hoặc muốn được đề xuất cap token.
user-invocable: true
allowed-tools: Bash(.claude/run-factory usage) Bash(.claude/run-factory.cmd usage) Read
---

# Mức sử dụng

Mục đích: báo cho chủ bằng tiếng Việt về mức sử dụng trong 5 giờ và trong tuần, số token đã đo được, và đề xuất giới hạn sau vài lần chạy. Chủ chỉ cần gõ `/usage`; đừng yêu cầu chủ tự gõ lệnh.

Skill ghi kết quả vào `reports/daily/YYYY-MM-DD-usage.md` rồi tóm tắt lại cho chủ.

## Nội dung cần báo cho chủ

- Phần trăm hạn mức 5 giờ và hạn mức tuần đã dùng. Nếu không đọc được, ghi `usage not read`.
- Số token đo được trong ngày. Hiện chưa có phần nào tự ghi số này, nên thường là `usage not read`.
- Giới hạn token/usage hiện tại. Mặc định là chưa đặt.
- Đề xuất giới hạn, khi đã có số liệu thật từ vài lần chạy. Chủ là người quyết định đặt hay thay đổi.

Khi cần, hãy giải thích thêm:

- Không đọc được số token còn lại của gói Pro, và Trợ lý không quy đổi mức sử dụng sang đô-la.
- Các cuộc trò chuyện trên Claude và các máy khác dùng chung hạn mức, nhưng Trợ lý không đo được phần đó bằng token.

## Số liệu phần trăm lấy từ đâu

Sổ việc tự ghi phần trăm đã dùng mỗi khi chủ trò chuyện hoặc mở trang **Cài đặt**, và chủ xem được ngay ở trang đó. Nếu chủ chỉ dùng terminal, số liệu cần được bật bằng `statusLine`, theo hướng dẫn trong `docs/safety-model.md`. Khi chưa có số liệu, hãy ghi `usage not read`.

## Những điều không được làm

- Không yêu cầu chủ tự gõ lệnh.
- Không bịa số liệu sử dụng hay giá token của gói Pro.
- Không tự đặt giới hạn thay chủ.
- Không hiển thị thông tin bí mật.
