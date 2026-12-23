---
name: language
description: Học cách nói tiếng Việt từ chủ hiện tại và từ ngành chủ đó nêu. Hỏi ngành, đối tượng, giọng, và cách nói. Lưu vào file local. Không sửa giá hay dữ kiện trong knowledge. Không bịa ngành. Không dùng giọng của người thử máy.
when_to_use: Khi chủ sửa nháp, chỉnh giọng, thêm từ cấm, nêu ngành hoặc đối tượng, hoặc muốn nháp sau dùng cách nói chủ hiện tại đã duyệt.
user-invocable: true
disable-model-invocation: true
argument-hint: "[show|correct|industry]"
allowed-tools: Bash(python3 -m factory language) Bash(python3 -m factory language-set *) Bash(python3 -m factory language-add *) Bash(python3 -m factory language-correct *) Bash(python3 -m factory init *) Bash(python -m factory language) Read
---

# Language

Mục đích: học cách nói tiếng Việt từ **chủ đang dùng máy này**. Hỏi chủ đó ngành, đối tượng, giọng, và cách nói. Nháp gửi khách vẫn tiếng Việt. Development vẫn cần chủ approve trước khi gửi.

Người thử máy không phải chủ production. Không ghi tên, ngành, giọng, hay cách xưng hô của người thử vào skill hoặc file giọng.

## File local

Init tạo file local từ mẫu. Các file này không đưa lên git.

- Giọng local: `language/style.json` — tạo bởi `python3 -m factory init`
- Lịch sử chủ sửa nháp: `language/corrections.jsonl`
- Mẫu generic trong git: `samples/language/style.json`, `samples/knowledge/`
- `knowledge/voice.md` local được copy từ mẫu, không phải giọng production.
- Dữ kiện giá, giờ, địa chỉ, chính sách: `knowledge/` local — chỉ chủ sửa các file đó

Nếu chưa có file local, chạy init trước:

```bash
python3 -m factory init
python3 -m factory language
```

## Hỏi chủ hiện tại

Không giả định ngành, đối tượng, giọng, hay cách xưng hô. Nếu còn trống:

1. Hỏi chủ hiện tại: ngành nào, phục vụ ai, giọng thế nào, cách nói nào được dùng?
2. Không bịa loại hình kinh doanh.
3. Không lấy câu trả lời từ lần thử trước, từ `knowledge/voice.md`, hay từ người khác.
4. Chỉ ghi những gì chủ hiện tại vừa nêu:

```bash
python3 -m factory language-set --industry "NGÀNH_CHỦ_NÊU" --audience "ĐỐI_TƯỢNG_CHỦ_NÊU" --tone "GIỌNG_CHỦ_NÊU" --actor owner
python3 -m factory language-add --field approved_phrasing --value "CÁCH_NÓI_CHỦ_DUYỆT" --actor owner
python3 -m factory language-add --field forbidden_words --value "TỪ_CẤM" --actor owner
python3 -m factory language-add --field industry_terms --value "THUẬT_NGỮ" --actor owner
```

## Học từ chủ sửa nháp

Khi chủ hiện tại sửa một nháp, ghi nhận để nháp sau dùng lại:

```bash
python3 -m factory language-correct --before "BẢN_CŨ" --after "BẢN_CHỦ_SỬA" --draft-id ID --actor owner
```

Nháp Facebook sau đó áp dụng bản sửa nếu không đổi dữ kiện.

## Dữ kiện và giọng

- Style được đổi: xưng hô, độ dài, từ cấm, thuật ngữ — theo chủ hiện tại.
- Dữ kiện không đổi thầm: giá, giờ, địa chỉ, chính sách.
- Nếu chủ sửa giá, bảo chủ sửa `knowledge/prices.md`. Skill không ghi đè knowledge.
- Chỉ chủ ghi file giọng và correction. Agent không `--actor agent`.

## Cấm

- Không bịa ngành, đối tượng, giọng, hay cách nói.
- Không hardcode người thử máy hay sở thích ngôn ngữ của họ.
- Không sửa `knowledge/` trừ khi chủ tự sửa file dữ kiện.
- Không gửi khi chưa approve ở development.
- Không in secret, token, hay `.env`.
