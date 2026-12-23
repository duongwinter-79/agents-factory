---
name: language
description: Học cách nói tiếng Việt từ chủ hiện tại trong phiên Claude Code. Hỏi ngành, đối tượng, giọng, và cách nói. Không sửa giá hay dữ kiện trong knowledge. Không bịa ngành. Không bảo chủ gõ lệnh máy.
when_to_use: Khi chủ sửa nháp, chỉnh giọng, thêm từ cấm, nêu ngành hoặc đối tượng, hoặc muốn nháp sau dùng cách nói chủ hiện tại đã duyệt.
user-invocable: true
disable-model-invocation: true
argument-hint: "[show|correct|industry]"
allowed-tools: Bash(.claude/run-factory language) Bash(.claude/run-factory language-set *) Bash(.claude/run-factory language-add *) Bash(.claude/run-factory language-correct *) Bash(.claude/run-factory init *) Bash(.claude/run-factory.cmd language) Bash(.claude/run-factory.cmd language-set *) Bash(.claude/run-factory.cmd language-add *) Bash(.claude/run-factory.cmd language-correct *) Bash(.claude/run-factory.cmd init *) Read
---

# Language

Mục đích: học cách nói tiếng Việt từ **chủ đang dùng máy này**. Chủ chỉ gõ `/language` và trả lời câu hỏi. Nháp gửi khách vẫn tiếng Việt. Development vẫn cần chủ approve trước khi gửi.

Người thử máy không phải chủ production. Không ghi tên, ngành, giọng, hay cách xưng hô của người thử vào skill hoặc file giọng.

## File local

`/setup` tạo file local từ mẫu. Các file này không đưa lên git.

- Giọng local: `language/style.json`
- Lịch sử chủ sửa nháp: `language/corrections.jsonl`
- Mẫu generic trong git: `samples/language/style.json`, `samples/knowledge/`
- `knowledge/voice.md` local được copy từ mẫu, không phải giọng production.
- Dữ kiện giá, giờ, địa chỉ, chính sách: `knowledge/` local — chỉ chủ sửa các file đó

Nếu chưa có file local, bảo chủ gõ `/setup` trước.

## Hỏi chủ hiện tại

Không giả định ngành, đối tượng, giọng, hay cách xưng hô. Nếu còn trống, hỏi trong phiên:

1. Ngành nào?
2. Phục vụ ai?
3. Giọng thế nào?
4. Cách nói nào được dùng?

Không bịa loại hình kinh doanh. Không lấy câu trả lời từ lần thử trước, từ `knowledge/voice.md`, hay từ người khác. Chỉ ghi những gì chủ hiện tại vừa nêu.

Khi chủ sửa một nháp, skill ghi nhận để nháp sau dùng lại. Nháp Facebook sau đó áp dụng bản sửa nếu không đổi dữ kiện.

## Dữ kiện và giọng

- Style được đổi: xưng hô, độ dài, từ cấm, thuật ngữ — theo chủ hiện tại.
- Dữ kiện không đổi thầm: giá, giờ, địa chỉ, chính sách.
- Nếu chủ sửa giá, bảo chủ sửa file giá local. Skill không ghi đè knowledge.
- Chỉ chủ được ghi giọng và correction.

## Cấm

- Không bảo chủ gõ lệnh máy.
- Không bịa ngành, đối tượng, giọng, hay cách nói.
- Không hardcode người thử máy hay sở thích ngôn ngữ của họ.
- Không sửa `knowledge/` trừ khi chủ tự sửa file dữ kiện.
- Không gửi khi chưa approve ở development.
- Không in secret, token, hay `.env`.
