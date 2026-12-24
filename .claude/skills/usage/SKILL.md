---
name: usage
description: Hiện thông báo usage cửa sổ 5 giờ và tuần, token đã đo, và đề xuất cap sau vài vòng chạy. Không bịa giá Pro theo token. Chủ chỉ gõ /usage.
when_to_use: Khi chủ hỏi usage, quota, cửa sổ 5 giờ, giới hạn tuần, hoặc đề xuất cap token.
user-invocable: true
allowed-tools: Bash(.claude/run-factory usage) Bash(.claude/run-factory.cmd usage) Read
---

# Usage

Mục đích: báo usage cho chủ bằng tiếng Việt — cửa sổ 5 giờ, cửa sổ tuần, token đã đo, và đề xuất cap sau vài vòng. Chủ chỉ gõ `/usage`. Không bảo chủ gõ lệnh máy.

Skill ghi `reports/daily/YYYY-MM-DD-usage.md` và nói lại nội dung.

## Nói với chủ

- Phần trăm cửa sổ 5 giờ nếu đọc được; không thì `usage not read`
- Phần trăm cửa sổ tuần nếu đọc được
- Token đã đo trong ngày nếu payload có số
- Cap token/usage: mặc định chưa đặt
- Sau vài vòng có số liệu thật: đề xuất một số cap. Chủ đặt hoặc đổi sau
- Không quy đổi sang đô-la
- Quota Pro còn lại theo token không đọc được
- Usage chat Claude và máy khác dùng chung pool nhưng factory không đo được bằng token

## Lấy phần trăm cửa sổ

Trợ lý chỉ biết phần trăm khi Claude Code gửi cho nó. Chủ bật bằng `statusLine`. Cách làm nằm trong `docs/safety-model.md`. Chưa bật thì nói `usage not read`.

## Cấm

- Không bảo chủ gõ lệnh máy.
- Không bịa số usage.
- Không bịa giá Pro theo token.
- Không tự đặt cap thay chủ.
- Không in secret.
