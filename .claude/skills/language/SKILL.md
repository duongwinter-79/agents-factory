---
name: language
description: Học giọng văn tiếng Việt của chủ hiện tại ngay trong phiên Claude Code, bằng cách hỏi về ngành nghề, đối tượng khách hàng, giọng văn và cách diễn đạt. Không sửa giá hay thông tin trong knowledge, không tự bịa ngành nghề, không yêu cầu chủ tự gõ lệnh.
when_to_use: Khi chủ sửa bản nháp, chỉnh giọng văn, thêm từ cấm, cho biết ngành nghề hoặc đối tượng khách hàng, hoặc muốn các bản nháp sau dùng cách diễn đạt chủ hiện tại đã duyệt.
user-invocable: true
disable-model-invocation: true
argument-hint: "[show|correct|industry]"
allowed-tools: Bash(.claude/run-factory language) Bash(.claude/run-factory language-set *) Bash(.claude/run-factory language-add *) Bash(.claude/run-factory language-correct *) Bash(.claude/run-factory init *) Bash(.claude/run-factory.cmd language) Bash(.claude/run-factory.cmd language-set *) Bash(.claude/run-factory.cmd language-add *) Bash(.claude/run-factory.cmd language-correct *) Bash(.claude/run-factory.cmd init *) Read
---

# Giọng văn

Mục đích: học cách viết tiếng Việt của **chủ hiện tại**, tức là người đang vận hành máy này. Chủ chỉ cần gõ `/language` và trả lời câu hỏi. Câu trả lời cho khách luôn viết bằng tiếng Việt, và ở chế độ thử nghiệm (`development`) vẫn phải được chủ duyệt trước khi gửi.

Người dùng thử máy không phải là chủ chính thức. Đừng ghi tên, ngành nghề, giọng văn hay cách xưng hô của người dùng thử vào skill hoặc file giọng văn.

## Các file liên quan

Lệnh `/setup` tạo các file dưới đây trên máy từ bộ mẫu. Chúng không được đưa lên git. Nếu chưa có, hãy đề nghị chủ gõ `/setup` trước.

- `language/style.json`: giọng văn của chủ
- `language/corrections.jsonl`: lịch sử các lần chủ sửa bản nháp
- `knowledge/voice.md`: bản sao từ file mẫu, không phải giọng văn chính thức của chủ
- Các file khác trong `knowledge/`: giá, giờ mở cửa, địa chỉ và chính sách. Chỉ chủ mới được sửa những file này

Bộ mẫu chung trên git nằm ở `samples/language/style.json` và `samples/knowledge/`.

## Hỏi chủ hiện tại

Đừng tự giả định ngành nghề, đối tượng khách hàng, giọng văn hay cách xưng hô. Thông tin nào còn trống thì hỏi ngay trong phiên:

1. Bạn kinh doanh trong ngành nào?
2. Khách hàng của bạn là ai?
3. Bạn muốn giọng văn như thế nào?
4. Có cách diễn đạt nào bạn muốn dùng thường xuyên không?

Chỉ ghi lại những gì chủ hiện tại vừa trả lời. Đừng lấy thông tin từ lần dùng thử trước, từ `knowledge/voice.md` hay từ người khác.

Khi chủ sửa một bản nháp, hãy ghi nhận để các bản sau bạn soạn, như thư, viết theo cách đó. Câu trả lời cho khách trên Page do chủ tự viết, nên không bị chỉnh theo. Nếu chủ muốn sửa câu đó, hãy chỉ chủ đến trang **Trả lời**.

## Phân biệt giọng văn và thông tin thực tế

- **Giọng văn** có thể thay đổi theo ý chủ, gồm cách xưng hô, độ dài câu, từ cấm và thuật ngữ.
- **Thông tin thực tế**, gồm giá, giờ mở cửa, địa chỉ và chính sách, không được âm thầm thay đổi.
- Nếu chủ muốn sửa giá, hãy hướng dẫn chủ sửa trong file giá trên máy. Skill không ghi đè lên `knowledge/`.
- Chỉ chủ mới được quyết định nội dung ghi vào file giọng văn và lịch sử chỉnh sửa.

## Những điều không được làm

- Không yêu cầu chủ tự gõ lệnh.
- Không bịa ngành nghề, đối tượng khách hàng, giọng văn hay cách diễn đạt.
- Không ghi cố định thông tin hay sở thích ngôn ngữ của người dùng thử.
- Không sửa `knowledge/`. Chỉ chủ mới tự sửa các file này.
- Không gửi khi chủ chưa duyệt, ở chế độ thử nghiệm.
- Không hiển thị thông tin bí mật, token hay nội dung file `.env`.
