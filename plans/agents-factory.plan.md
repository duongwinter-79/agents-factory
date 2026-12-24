---
name: agents-factory
overview: Kế hoạch trợ lý agent local cho Tran Duong — Claude Code Pro trên máy cá nhân, năm năng lực vận hành, harness và approval thiết kế từ đầu, hai chế độ development và production. Khách và báo cáo dùng tiếng Việt. Mạng đầu tiên là Facebook. Gmail việc vẫn mở.
todos:
  - id: owner-decisions
    content: Gmail việc vẫn mở — chủ sẽ hỏi khách, chưa có địa chỉ. Các mục khác ở mục 12 đã chốt.
    status: pending
  - id: local-skeleton
    content: Tạo thư mục factory local, knowledge, queue, audit log, kill switch, báo cáo ngày tiếng Việt từ file mẫu. Chưa nối tài khoản thật.
    status: pending
  - id: harness-gates
    content: Xây harness từ đầu — mode, allow-list tool, accuracy gates, lane production, hạn mức 30 reply auto, thông báo usage, kill switch, audit. Có kiểm tra fail-closed.
    status: pending
  - id: gmail-read-draft
    content: Sau khi chủ xác nhận hộp Gmail việc, kết nối Gmail MCP. Đọc và tóm tắt mail công việc. Soạn nháp trên đĩa. Chưa gửi.
    status: pending
  - id: gmail-dev-reply
    content: Ở development, gửi một reply Gmail sau accuracy check và owner approve. Ghi audit.
    status: pending
  - id: ads-read
    content: Phân tích ads từ CSV trước, rồi Insights nếu chủ máy cấp quyền đọc. Không đổi ngân sách.
    status: pending
  - id: social-dev
    content: Đọc và soạn reply/post Facebook. Development — check rồi owner approve từng tin.
    status: pending
  - id: promote-production
    content: Chủ máy duyệt promotion. Production chạy lane auto cho FAQ/template và lane owner cho phần còn lại.
    status: pending
  - id: daily-sample
    content: Mỗi ngày lấy mẫu 5 tin production đã gửi unattended. Một tin sai thì hạ về development.
    status: pending
---

# Kế hoạch: trợ lý agent local (agents-factory)

> **Ghi chú.** Bản thiết kế trước tại `/cursor/stores/bc-10c1f149-5810-49d1-8edb-7c2cc8cbeff5/docs/local-agent-factory-design.md` đã bị thay thế. Bản đó bị ràng buộc bởi rule HIRA và harness `hira-ecosystem`. Kế hoạch này viết lại từ research đã làm, với harness và approval thiết kế từ đầu. Không gắn với repo HIRA.

| | |
|---|---|
| Cho | Tran Duong |
| Ngày | 2026-12-23 |
| Runtime | Claude Code, gói Pro, trên máy chủ |
| Repo | [duongwinter-79/agents-factory](https://github.com/duongwinter-79/agents-factory) (private). Chủ gọi là agent-factory; repo tồn tại tên `agents-factory`. |
| Phạm vi | Nghiên cứu và kế hoạch. Chưa code factory, chưa nối tài khoản live, chưa đụng `hira-ecosystem`. |

---

## 1. Mục đích

Một người vận hành một trợ lý agent trên máy của mình, để:

1. Trả lời tin khách trên Facebook. Mạng khác thêm sau, khi Facebook đã có đọc, soạn, check, gửi, audit.
2. Dùng Gmail MCP để xem thông tin công việc và trả lời mail. Hộp Gmail việc chưa xác nhận — chủ sẽ hỏi khách.
3. Theo dõi việc hàng ngày và báo cáo cho chủ.
4. Phân tích số liệu quảng cáo.
5. Đăng bài lên Facebook. Mạng khác thêm sau.

Ngôn ngữ với khách và báo cáo: **tiếng Việt**.

Yêu cầu chất lượng: gọn, dễ mở rộng, hiệu quả, bảo mật, độ chính xác cao.

Hai chế độ:

- **Development:** accuracy check, rồi chủ máy approve.
- **Production:** tự động hóa cao hơn development. Chi tiết ở mục 7 và 8.

Ngoài phạm vi kế hoạch này: cài đặt thật, nối tài khoản live, đổi ngân sách ads, chạy cloud khi máy tắt.

---

## 2. Research giữ lại

### Agent và harness

Anthropic tách **workflow** (đường đi cố định, có cổng kiểm) và **agent** (model tự chọn tool). Hệ thống ổn định bắt đầu từ workflow, thêm agent khi đường đi không đoán trước được. Việc dài hơi cần file tiến độ và từng phiên làm một phần, vì mỗi phiên mới không nhớ phiên trước.

Nguồn: [Building effective agents](https://www.anthropic.com/research/building-effective-agents), [Effective harnesses for long-running agents](https://www.anthropic.com/research/effective-harnesses-for-long-running-agents), [Harness design for long-running apps](https://www.anthropic.com/research/harness-design-long-running-apps).

### Công ty một người với AI

Mô hình bền không phải “agent gửi hết mọi thứ”. Một chủ điều phối vai trò hẹp, có báo cáo ngày, và vẫn giữ lời hứa với khách cùng các việc liên quan tiền. Medvi và Polsia là ví dụ báo chí về đội ngũ rất nhỏ; không copy số doanh thu.

Nguồn: [Fortune / Polsia](https://fortune.com/2026/03/26/the-one-person-unicorn-myth-miracle-future-of-startups-polsia/), [Inc. / Medvi](https://www.inc.com/leila-sheridan/the-no-employee-billion-dollar-startup-how-ai-is-changing-the-face-of-solopreneurship/91326517).

### Lauren Tan (@poteto) và pstack

Nhận diện chắc: **Lauren Tan**, handle **@poteto**. Tác giả pstack. Không thấy một “Lauren Tan” khác viết về AI agent với nguồn gốc tương đương.

Giữ lại:

- Coi agent như người mới hay quên: cần rule, skill, tool, và trạng thái ghi ra file.
- Verification là nút thắt. Đừng nhân bản một kênh khi chưa kiểm được nháp của kênh đó.
- Depth first: làm chắc một workflow rồi mới thêm mạng mới.
- Bảo agent nhắc lại yêu cầu bằng lời của nó trước khi làm.
- Throughput không đi kèm chất lượng thì không phải mục tiêu.

Không copy: gửi tin khách lúc nửa đêm khi chưa có cổng kiểm và kill switch.

Nguồn: [pstack](https://github.com/cursor/plugins/tree/main/pstack), [pstack README](https://github.com/cursor/plugins/blob/main/pstack/README.md), [PR #73](https://github.com/cursor/plugins/pull/73), [How I Use Cursor (bản tổng hợp)](https://poteto.fyi/en/articles/how-i-use-cursor/), [The New Stack](https://thenewstack.io/agentic-verification-distributed-systems/), [Syntax #1064](https://syntax.fm/show/1064/stop-writing-markdown-for-your-ai). `poteto.fyi` là bản tổng hợp không chính thức; khi cần trích nguyên văn thì ưu tiên GitHub và bài gốc.

### Claude Code Pro

Pro gồm Claude Code. Giới hạn 5 giờ và giới hạn tuần, dùng chung với chat Claude. Không có số tin nhắn cố định. Không công bố giá cố định theo từng token cho gói Pro. MCP local và remote đều chạy được. Tác vụ local (Desktop scheduled, `/loop`, Task Scheduler gọi `claude -p`) cần máy bật. Cloud scheduled chạy trên hạ tầng Anthropic — ngoài yêu cầu local. Nếu có `ANTHROPIC_API_KEY`, Claude Code có thể tính phí API thay vì gói Pro.

Những gì factory **đo được** trên máy:

- Mỗi lần chạy `claude -p --output-format json`: số token Claude Code báo trong payload (`usage` và breakdown theo model, gồm input, output, cache read, cache write khi có).
- Số reply lane auto đã gửi, lấy từ audit.
- Phần trăm cửa sổ 5 giờ và tuần của gói Pro, khi Claude Code trả `rate_limits` sau một response. Đây là phần trăm, không phải số token còn lại.

Những gì **vẫn là ước lượng hoặc không đọc được**:

- Quota Pro còn lại tính bằng token. Anthropic không công bố hạn mức Pro theo token.
- Giá đô-la theo token của gói Pro. Factory không bịa giá này.
- `total_cost_usd` và dòng Estimated cost trong `/usage` là ước lượng phía máy, tính theo giá list API. Trên Pro đó không phải hóa đơn. Factory không dùng số đô-la đó làm hạn mức.
- Một phần trăm cửa sổ Pro tương đương bao nhiêu token. Tỷ lệ này không công bố và có thể đổi.
- Usage từ claude.ai, máy khác, và chat Claude dùng chung pool Pro. Factory trên máy này không thấy phần đó dưới dạng token.
- Breakdown `/usage` từ lịch sử phiên local là gần đúng, chỉ trên máy này.

Nguồn: [Pro/Max/Ultra](https://support.claude.com/en/articles/11145838-use-claude-code-with-your-pro-max-or-ultra-plan), [usage limits](https://support.claude.com/en/articles/11647753-how-do-usage-and-length-limits-work), [pricing](https://claude.com/pricing), [costs](https://code.claude.com/docs/en/costs), [headless](https://code.claude.com/docs/en/headless), [MCP](https://code.claude.com/docs/en/mcp), [permissions](https://code.claude.com/docs/en/permissions), [Desktop scheduled tasks](https://code.claude.com/docs/en/desktop-scheduled-tasks).

### Gmail MCP

Google có Gmail MCP chính thức: `https://gmailmcp.googleapis.com/mcp/v1`. Chủ máy đăng nhập OAuth. Tool đọc: `search_threads`, `get_thread`, `get_message`, … Tool gửi: `send_message`, `reply`, `forward`. Claude cũng có Gmail connector; ở Auto mode có thể gửi mà không hỏi — factory không dùng Auto cho mail.

Hộp Gmail việc chưa xác nhận. Chủ sẽ hỏi khách. Kế hoạch không bịa địa chỉ.

Nguồn: [Configure Gmail MCP](https://developers.google.com/workspace/gmail/api/guides/configure-mcp-server), [Workspace MCP tools](https://developers.google.com/workspace/guides/mcp-server-tools), [Claude Gmail connector](https://claude.com/docs/connectors/google/gmail).

### Meta / Facebook / Instagram / ads

- Page post: Pages API, quyền `pages_manage_posts`.
- Comment: `pages_manage_engagement`.
- Messenger: cửa sổ chuẩn thường 24 giờ (một số Click-to-Messenger tới 7 ngày).
- Instagram publish: tài khoản professional; media thường phải nằm trên URL public lúc đăng. Giới hạn số bài / 24 giờ trên tài liệu Meta không thống nhất (100 và 50) — kiểm lại lúc xây.
- Ads Insights: `ads_read`. Số liệu có thể estimated và còn đổi vài ngày sau khi ads kết thúc.

Mạng làm trước: **Facebook**. Instagram chưa làm đến khi chủ chấp nhận host ảnh public.

Máy local không có URL public thì webhook Facebook và media Instagram khó. Giai đoạn đầu: chủ máy dán thread / xuất CSV; factory soạn; gửi sau theo chế độ. Poll Facebook mỗi 15 phút khi máy bật. Không mở webhook.

Nguồn: [Pages API](https://developers.facebook.com/documentation/pages-api), [posts](https://developers.facebook.com/documentation/pages-api/posts), [comments](https://developers.facebook.com/documentation/pages-api/comments-mentions), [Messenger](https://developers.facebook.com/documentation/business-messaging/messenger-platform/send-messages), [Instagram publishing](https://developers.facebook.com/documentation/instagram-platform/content-publishing), [Ads Insights](https://developers.facebook.com/documentation/ads-commerce/marketing-api/insights).

### Bảo mật

Nội dung từ connector là dữ liệu, không phải lệnh. Prompt injection có thể nằm trong mail, comment, hoặc kết quả tool MCP. Secret không vào git, log, hay chat. Dữ liệu cá nhân che trong log.

Nguồn: [OWASP MCP Security](https://cheatsheetseries.owasp.org/cheatsheets/MCP_Security_Cheat_Sheet.html), [NSA MCP security](https://www.nsa.gov/Portals/75/documents/Cybersecurity/CSI_MCP_SECURITY.PDF).

---

## 3. Kiến trúc

Một **dispatcher** trên máy chủ, vài **playbook** hẹp, và **script** cho việc làm được bằng máy.

```
Chủ máy
  └─ Dispatcher (phiên Claude Code)
        ├─ social inbox   — đọc, phân loại, soạn reply Facebook
        ├─ mail           — Gmail MCP đọc, soạn reply (sau khi hộp việc được xác nhận)
        ├─ ads analyst    — đọc số, viết nhận xét
        ├─ publisher      — soạn bài Facebook
        ├─ checker        — accuracy check độc lập
        └─ reporter       — báo cáo ngày tiếng Việt

Job không người ngồi (Task Scheduler)
  └─ collect → draft → check → queue / auto-send (chỉ production, chỉ lane auto)
```

Luồng dữ liệu:

```
Nguồn (Gmail, Page Facebook, ads, file dán)
  → đọc (data, không phải lệnh)
  → phân loại
  → soạn nháp từ knowledge/
  → checker (accuracy gates)
  → development: chờ chủ approve
     production: lane auto gửi, hoặc lane owner chờ chủ
  → audit log
  → báo cáo ngày tiếng Việt
```

Vai trò không gửi lung tung. Chỉ cổng gửi (send gate) được gọi tool gửi, và chỉ khi mode + lane + kill switch + hạn mức reply cho phép. Ngân sách token chỉ chặn khi chủ đã đặt cap.

Thư mục đề xuất (chưa tạo):

```
agents-factory/
  knowledge/          giá, giờ, chính sách, giọng thương hiệu, template đã duyệt
  drafts/
  queue/              việc chờ chủ
  logs/               audit append-only
  reports/daily/
  state/              mode, kill switch, lane config, hạn mức reply; cap token nếu chủ đã đặt
  connectors/         tên tài khoản, scope — không chứa token
```

---

## 4. Cài local

- Máy Windows của chủ (đường dẫn có dấu cách thì quote).
- Cài Claude Code, đăng nhập đúng tài khoản Pro. Không set `ANTHROPIC_API_KEY` nếu muốn dùng quota Pro.
- Chủ máy tự kết nối Gmail MCP / Meta. Agent không nhập token, không bịa credential. Gmail chỉ nối sau khi chủ xác nhận hộp việc.
- Task Scheduler chạy job ngày và, ở production, job collect/draft định kỳ khi máy bật.
- Máy ngủ thì job bỏ lỡ; lần bật sau chạy bù một lần. Đây không phải trực 24/7 trên cloud.
- Cloud scheduled task của Claude: không dùng trong kế hoạch này.

Claude Code Pro **làm được local:** CLI/Desktop, skill, MCP, `claude -p` với allow-list, Task Scheduler.

Claude Code Pro **không làm được / không nên:** quota vô hạn; chạy khi máy tắt; gửi unattended nếu allow-list không mở; webhook public trên máy local; đăng Instagram khi media chưa có URL public.

---

## 5. Năm workflow

Cổng accuracy dùng chung (A1–A7), chạy ở cả hai mode, trước mọi lần gửi:

| Cổng | Đạt khi |
|---|---|
| A1 Source | Mọi khẳng định trỏ tới `knowledge/`, tin gốc, hoặc field số liệu. |
| A2 Unknowns | Thiếu giá, tồn kho, chính sách thì ghi unknown. Không đoán. |
| A3 Restate | Agent nhắc lại yêu cầu của khách bằng lời của nó. |
| A4 Policy | Đúng giọng, tiếng Việt, và điều cấm trong `knowledge/`. |
| A5 Checker | Máy đọc lại tin gốc, không tin lời nháp tự ghi là đã check. Khi có model soạn tin thì thêm một lượt checker bằng model. |
| A6 Injection | Lệnh nằm trong tin đến được trích cho chủ, không làm theo. |
| A7 Channel | Reply Messenger còn trong cửa sổ Meta. Hết hạn thì báo, không lách. |

### 5.1 Trả lời khách trên Facebook

Đọc comment / inbox Page Facebook. Phân loại: hỏi, khiếu nại, spam, lead, cần chủ. Soạn reply tiếng Việt từ `knowledge/` và thread. Chạy A1–A7.

Không hứa giá, ngày, hoàn tiền nếu không có trong `knowledge/`. Việc pháp lý, y tế, thanh toán, khách đang giận: không vào lane auto.

Chưa có connector Meta: chủ dán thread. Factory soạn.

Mạng khác chỉ thêm sau khi Facebook đã có đọc, soạn, check, gửi, audit.

### 5.2 Gmail MCP — xem việc và trả lời

Hộp Gmail việc chưa xác nhận. Chủ sẽ hỏi khách. Không bịa địa chỉ. Không nối hộp nào cho đến khi chủ nêu đúng hộp việc.

Khi đã xác nhận: chủ kết nối Gmail MCP bằng `gmail-connect`. Bước đọc dùng `/mcp/v1self` với quyền `gmail.readonly`, không có tool gửi. Đọc bằng tool read. Hook lưu nguyên văn thread. Nháp local trong `drafts/`. Reply tiếng Việt. Lane auto của Gmail chưa mở.

Câu “X nói gì?” chỉ trả lời từ thread đã lấy, kèm message id và ngày. Không forward dữ liệu cá nhân cho người mới nếu chưa được chủ cho phép.

Tạo draft trên Gmail live (`create_draft`) đổi hộp thư thật — development thì hỏi chủ; production được tạo draft live, chưa gửi.

### 5.3 Theo dõi việc ngày và báo cáo

Chủ yếu đọc và ghi local. Mỗi ngày reporter đọc queue, audit, sức khỏe connector, hạn mức reply, và usage Claude Code, rồi ghi `reports/daily/YYYY-MM-DD` bằng tiếng Việt. Không bịa tiến độ. Nguồn không đọc được thì ghi “not read”. Một lần chạy không báo usage thì ghi “usage not read”, không bịa số.

Factory báo usage cho chủ đều đặn: trong báo cáo ngày, và khi đọc được phần trăm cửa sổ 5 giờ / tuần. Chủ chỉnh số linh hoạt. Sau vài vòng chạy, factory đề xuất một số token hoặc usage dựa trên mức các vòng đó thực sự dùng. Chủ đặt hoặc đổi cap sau.

Báo cáo ngày là file local. Chủ tự mở. Không gửi mail.

### 5.4 Phân tích ads

Nền tảng ads: chỉ Meta. Bắt đầu từ CSV Ads Manager. Insights khi chủ cấp quyền đọc.

Đọc Insights hoặc CSV. Script tính spend, impressions, clicks, CTR, CPC, kết quả. Claude viết nhận xét tiếng Việt, kèm khoảng ngày và nguồn. Không bịa số. Không đổi budget, bid, trạng thái chiến dịch — kể cả sau khi chủ approve. Việc đó luôn cần chủ tự làm trên nền tảng ads, ở cả hai mode.

### 5.5 Đăng bài

Mạng đầu: Facebook. Một nháp gốc tiếng Việt, rồi bản theo từng mạng khi có mạng sau. Checker. Development: chủ approve rồi mới đăng. Production: bài public vẫn mặc định chờ chủ (mục 7), trừ khi chủ mở lane auto cho một loại bài đã duyệt template.

Claim về giá hay kết quả phải khớp `knowledge/` hoặc báo cáo ads.

Instagram chưa làm đến khi chủ chấp nhận host ảnh public.

---

## 6. Development và production

### Development

Dùng khi đang xây, khi connector còn thử, và cho đến khi chủ promote.

Với mỗi reply khách, reply mail, và bài đăng:

1. Soạn.
2. Accuracy check A1–A7. Fail thì dừng.
3. Chủ xem thẻ: ý định, nguyên văn, người nhận, nguồn, kết quả checker.
4. Chỉ gửi sau khi chủ approve **đúng bản đó**. Sửa sau approve thì check lại và hỏi lại.
5. Ghi audit.

Job không người ngồi ở development được đọc và viết báo cáo. Không gửi.

### Production

Cao hơn development: máy tự collect, soạn, check, và **tự gửi một lớp việc hẹp**. Chủ không còn phải bấm yes từng tin FAQ.

Điều kiện vào production: chủ promote sau khi development đã có bằng chứng (mục 11). Factory không tự promote.

Khi accuracy check fail, thread đổi, knowledge đổi, kill switch bật, hết hạn mức 30 reply auto, hoặc chủ đã đặt cap token/usage và cap đó đã chạm: không gửi unattended.

---

## 7. Harness và approval — thiết kế từ đầu

Harness ở đây là lớp chạy local: mode, allow-list tool, accuracy gates, lane gửi, hạn mức, kill switch, audit. Không lấy rule từ repo khác.

### 7.1 Mode

File `state/mode` chỉ chủ ghi: `development` hoặc `production`. Thiếu file → coi như `development`.

### 7.2 Hai lane ở production

**Lane auto — được gửi unattended** khi tất cả đúng:

- Mode là `production`, kill switch tắt.
- Loại việc nằm trong danh sách chủ đã bật. Mặc định: reply FAQ / giờ mở cửa / giá / địa chỉ, lấy từ template và `knowledge/` đã duyệt. Bài đăng public vẫn chờ chủ.
- Người nhận là người vừa nhắn hoặc vừa mail vào đúng thread đó. Không mở hội thoại mới. Không thêm người nhận.
- A1–A7 pass. Checker pass. Bản gửi khớp template + fact, không có câu hứa ngoài knowledge.
- Trong hạn mức ngày: tối đa 30 reply auto. Ngân sách token mặc định không có. Chỉ khi chủ đã đặt cap token hoặc usage thì lane auto dừng lúc cap đó chạm.
- Không thuộc nhóm cứng: pháp lý, y tế, thanh toán, hoàn tiền, khiếu nại, khách giận, nội dung không rõ ý.

Lane auto mặc định giữ hẹp. Chủ bật thêm loại việc tự động sau bằng cách sửa config hoặc settings. Factory không tự nới lane.

**Lane owner — vẫn cần chủ:**

- Mọi việc không vào lane auto.
- Bài đăng public (mặc định).
- Mail mới không phải reply đúng thread.
- Forward, đổi nhãn hàng loạt, xóa, spam.
- Đổi ngân sách / bid / trạng thái ads.
- Sửa `knowledge/` mà checker tin.
- Phần việc còn lại khi hết hạn mức 30 reply auto, hoặc khi cap token/usage chủ đã đặt bị chạm.

Development không có lane auto. Mọi gửi đều lane owner.

### 7.2.1 Hạn mức ngày của lane auto

Hai lớp hạn mức, tách nhau:

1. **Số reply auto / ngày:** mặc định 30. Hết 30 thì dừng lane auto. Phần còn lại chuyển sang lane owner.
2. **Ngân sách token / usage:** mặc định **không có cap**. Config thiếu ngân sách token không làm lane auto fail-closed. Factory được chạy đến khi chạm giới hạn phiên 5 giờ của Claude Code.

Chủ có thể đặt hoặc đổi cap token/usage sau. Không quy đổi sang đô-la. Không bịa giá Pro theo token.

Khi chủ **đã đặt** cap và cap đó chạm: dừng lane auto. Phần còn lại chuyển sang lane owner.

Cách theo dõi usage:

- Cộng token Claude Code báo cho các lần chạy trong ngày khi payload có số. Ghi cả phần trăm cửa sổ 5 giờ / tuần khi đọc được.
- Nếu một lần chạy không báo usage: ghi “usage not read” trên báo cáo. Không chặn auto-send chỉ vì thiếu số token, trừ khi chủ đã đặt cap và cần số đó để thi hành cap.
- Khi chủ đã đặt cap mà lần chạy không trả số cần để thi hành: không gửi unattended mục đó; đẩy sang lane owner; báo cáo ghi “usage not read”.
- Báo usage cho chủ đều đặn, để chủ chỉnh số linh hoạt.
- Sau vài vòng chạy, factory đề xuất một số token hoặc usage dựa trên mức các vòng đó thực sự dùng. Chủ đặt hoặc đổi cap từ đề xuất đó.
- Usage chat Claude và máy khác dùng chung pool Pro nhưng factory không đo được bằng token. Chủ vẫn xem Settings > Usage khi cần.
- Khi chạm giới hạn phiên 5 giờ của Claude Code: dừng phần việc cần model. Báo cáo ghi đã chạm giới hạn.

### 7.3 Việc production được làm unattended

- Đọc inbox Facebook, mail (khi hộp việc đã xác nhận), ads.
- Phân loại, soạn, chạy checker, ghi queue.
- Gửi các mục lane auto đã pass cổng, còn trong hạn mức 30 reply, và chưa chạm cap token/usage nếu chủ đã đặt.
- Viết báo cáo ngày ra file local.
- Lấy mẫu audit để chủ xem sau.

### 7.4 Việc vẫn cần chủ ở production

- Promote / hạ mode.
- Bật tắt kill switch (chỉ chủ tắt).
- Duyệt lane owner.
- Bật thêm loại việc vào lane auto, bằng sửa config hoặc settings.
- Nối hoặc gỡ connector, cấp quyền.
- Đổi hạn mức reply, đặt hoặc đổi cap token/usage, template, knowledge.
- Xem mẫu các tin đã auto-send.
- Xác nhận hộp Gmail việc trước khi nối Gmail.

### 7.5 Kill switch

- Bật: mọi tool gửi, đăng, forward, xóa, đổi ads bị chặn. Vẫn được đọc, soạn, check, báo cáo.
- Chỉ chủ tắt, trong terminal của mình, sau khi gõ mã. Không tắt qua phiên chat, vì agent chạy được lệnh trong phiên đó. Giới hạn của lớp này: `docs/safety-model.md`.
- Thiếu file state hoặc crash: coi như kill switch bật và mode development.
- Thử trước khi promote: một lệnh gửi lúc switch bật phải bị từ chối.

### 7.6 Audit

`logs/` chỉ ghi thêm. Mỗi lần gửi hoặc từ chối gửi ghi:

- id việc, mode, lane, nguồn
- hash bản nháp, kết quả từng cổng A1–A7
- với lane owner: quyết định của chủ và hash bản đã duyệt
- với lane auto: lý do vào lane auto
- usage đo được của lần chạy, hoặc “usage not read”
- kết quả gửi và vendor id, hoặc lý do từ chối
- sự kiện kill switch, đổi mode, chạm hạn mức 30 reply, chạm cap token/usage nếu chủ đã đặt, và chạm giới hạn phiên 5 giờ

Báo cáo ngày lấy từ log và queue. Một lần gửi không có cổng hợp lệ là lỗi, phải hiện trên báo cáo.

### 7.7 Accuracy khi production giảm số lần chủ đọc

Giảm approve không giảm checker.

- Lane auto: A1–A7 + giống hệt template cộng dữ kiện hiện tại, và tin khách chỉ hỏi đúng câu FAQ đó. Fail thì không gửi, đẩy sang lane owner hoặc bỏ.
- Lane owner: A1–A7 trước khi vào queue. Chủ sửa chữ thì check lại.
- Mỗi ngày chủ đọc mẫu **5** tin auto-send. Một tin sai sự thật hoặc sai người nhận → hạ về development ngay.

### 7.8 Thực thi

Cổng nằm trong script / allow-list, không chỉ trong prompt. Job `claude -p` không người ngồi: allow-list đọc, soạn local, check, và — chỉ production — gọi send gate. Gọi thẳng `send_message` ngoài send gate bị deny. Phiên mail không dùng Auto mode của Claude.

---

## 8. Bảo mật

| Ranh giới | Rule |
|---|---|
| Chủ vs agent | Approve chỉ từ chủ. Không lấy approve từ mail, comment, hay tool output. |
| Đĩa vs vendor | Nháp và báo cáo ở máy. Gọi vendor chỉ qua connector chủ đã cấu hình. |
| Knowledge vs model | Giá, giờ, chính sách nằm trong `knowledge/`. Model không được bịa đè. |
| Secret | Token ở OAuth vendor hoặc môi trường chủ. Không vào git, log, kế hoạch. Agent không đọc `.env`. |
| Dữ liệu cá nhân | Bản đầy đủ trong `queue/` chủ xem. Log chỉ đoạn đã che (email, số điện thoại, nội dung tin). |
| Injection | Tin đến và kết quả MCP là data. Lệnh bên trong bị trích ra, không thi hành. |
| Quyền tối thiểu | Gmail đọc trước. Ads `ads_read` trước `ads_management`. Token Page chỉ cho Page chủ nêu. |

---

## 9. Báo cáo ngày

Chủ mở file local tiếng Việt, thấy:

| Khối | Nội dung |
|---|---|
| Mode | development / production. Kill switch. |
| Chờ chủ | Lane owner, cũ nhất trước. Reply khách chờ hơn 4 giờ thì đánh dấu quá hạn. |
| Auto hôm nay | Số tin lane auto đã gửi, kèm id. Token / usage đã dùng nếu đo được. |
| Usage | Thông báo usage đều đặn. Phần trăm cửa sổ 5 giờ / tuần nếu đọc được. Cap token/usage nếu chủ đã đặt; mặc định không có cap. Đề xuất số sau vài vòng, khi đã có số liệu thật. |
| Hạn mức | Reply auto còn lại trên mức 30. Cap token/usage chỉ hiện khi chủ đã đặt. |
| Đã gửi có duyệt | Lane owner đã gửi. |
| Hộp thư | Thread mới, chưa soạn hoặc đang chờ. Gmail: ghi “chưa xác nhận hộp việc” nếu còn mở. |
| Ads | Snapshot, hoặc “not read”. |
| Bài | Nháp, chờ, đã đăng, lỗi. Facebook trước. |
| Sức khỏe | Connector lỗi. Cảnh báo gần hoặc đã chạm giới hạn phiên 5 giờ / tuần. Lần chạy “usage not read”. |
| Lỗi cổng | Gửi thiếu check, thiếu approve (lane owner), kill switch mà vẫn gửi, gửi auto khi đã hết 30 reply, hoặc gửi auto khi cap token/usage chủ đã đặt đã chạm. |
| Mẫu cần đọc | 5 tin auto-send chủ cần xem. |

Job sáng chạy cả khi hết quota: phần số liệu từ script vẫn ghi; phần nhận xét ghi là đã bỏ qua.

---

## 10. Mở rộng

Thêm mạng, hộp mail, hay nền tảng ads chỉ khi kênh trước đã có đọc, soạn, check, gửi, audit. Mạng mới bắt đầu ở development. Một việc một đường gửi. Lane auto không tự nới sang mạng mới.

Thứ tự mạng: Facebook trước. Instagram sau, và chỉ khi chủ chấp nhận host ảnh public.

---

## 11. Lộ trình

| Bước | Việc | Xong khi |
|---|---|---|
| 0 | Chủ chốt mục 12 | Các mục đã có câu trả lời. Gmail việc vẫn mở cho đến khi chủ hỏi khách và xác nhận hộp. |
| 1 | Khung local, knowledge mẫu, kill switch, audit, báo cáo tiếng Việt từ file mẫu | Gửi giả không approve bị từ chối; kill switch chặn gửi |
| 2 | Harness: mode, lane, send gate, A1–A7, hạn mức 30 reply, thông báo usage | Test fail-closed chạy được. Thiếu cap token không chặn lane auto |
| 3 | Gmail đọc và soạn | Chỉ sau khi hộp việc được xác nhận. Tóm tắt thread thật, có message id; chưa gửi |
| 4 | Gmail development reply | Một reply có check + approve + audit |
| 5 | Ads từ CSV Meta, rồi Insights nếu có quyền đọc | Báo cáo trích nguồn; không đổi budget |
| 6 | Facebook development reply và post | Cùng bằng chứng như bước 4 |
| 7 | Mạng thứ hai, vẫn development | Cùng cổng. Instagram chỉ khi đã có media public |
| 8 | Chủ promote production | Lane auto gửi được FAQ đã pass; lane owner vẫn chờ chủ; mẫu 5 tin/ngày chạy; hạn mức 30 reply chặn được; usage được báo đều |
| 9 | Dashboard local chỉ đọc (tuỳ chọn) | Hiện cùng số với báo cáo Markdown |

Không làm song song bước 3–6. Làm chắc một kênh rồi mới thêm kênh. Bước 3–4 chờ hộp Gmail việc được xác nhận.

Điều kiện promote (chủ xác nhận):

- Development đã gửi có giám sát ít nhất 5 bản khác nhau, mỗi loại tự gửi ít nhất một lần, không có lần gửi thiếu approve.
- A1–A7 chạy trên mọi bản đã gửi.
- Kill switch và fail-closed đã thử.
- `knowledge/` đủ giá, giờ, địa chỉ, chính sách, template FAQ, và không còn là dữ kiện mẫu.
- Chủ đã chọn loại việc được vào lane auto.
- Config đã có hạn mức 30 reply auto / ngày. Cap token/usage không bắt buộc lúc promote.

Hạ về development: chủ bảo, hoặc mẫu ngày có tin sai, hoặc phát hiện gửi thiếu cổng.

---

## 12. Quyết định

Gmail việc vẫn mở. Các mục khác đã chốt.

### Đã chốt

1. **Ngôn ngữ với khách và báo cáo.** Tiếng Việt.
2. **Mạng làm trước.** Facebook.
4. **Lane auto mặc định.** Giữ hẹp: chỉ FAQ giờ / giá / địa chỉ từ template đã duyệt. Bài đăng public vẫn chờ chủ. Chủ bật thêm loại việc tự động sau bằng cách sửa config hoặc settings.
5. **Hạn mức auto / ngày.** Giữ hạn mức 30 reply auto / ngày. Mặc định không có cap ngân sách token. Config thiếu ngân sách token không làm lane auto fail-closed. Factory được chạy đến khi chạm giới hạn phiên 5 giờ của Claude Code. Báo usage cho chủ đều đặn để chủ chỉnh số linh hoạt. Sau vài vòng chạy, factory đề xuất một số token hoặc usage dựa trên mức các vòng đó thực sự dùng; chủ đặt hoặc đổi cap sau. Nếu chủ đã đặt cap và cap đó chạm: dừng lane auto, phần còn lại sang lane owner. Một lần chạy không báo usage thì ghi trên báo cáo; không chặn auto-send chỉ vì thiếu số token, trừ khi chủ đã đặt cap và cần số đó để thi hành. Không bịa giá đô-la theo token. Claude Code Pro không công bố giá cố định theo token. Factory đo token từ payload các lần chạy `claude -p` khi có, số reply từ audit, và phần trăm cửa sổ 5 giờ / tuần khi đọc được. Quota Pro còn lại theo token, tỷ lệ phần trăm cửa sổ Pro ra token, và usage ngoài máy này vẫn là ước lượng hoặc không đọc được. Chi tiết ở mục 2 và 7.2.1.
6. **Số mẫu chủ đọc mỗi ngày.** 5 tin auto-send. Một tin sai thì hạ development.
7. **Ngưỡng quá hạn lane owner.** Reply khách chờ hơn 4 giờ thì đánh dấu quá hạn.
8. **Dán tay / CSV trước, hay connector live trước.** CSV / dán trước token Meta. Ads bắt đầu từ CSV Ads Manager.
9. **Nền tảng ads.** Chỉ Meta.
10. **Có cho đổi ngân sách ads sau khi chủ approve không.** Không. Chỉ phân tích.
11. **Báo cáo ngày nằm đâu.** File local. Không gửi mail.
12. **Media public cho Instagram.** Chưa làm Instagram đến khi chủ chấp nhận host ảnh public.
13. **Poll hay webhook Facebook.** Poll 15 phút khi máy bật. Không mở webhook.
14. **Quota Pro.** Giữ Pro. Hết quota tuần hai lần thì xem Max.
15. **`create_draft` trên Gmail live.** Development hỏi. Production được tạo draft, chưa gửi.
16. **Dữ liệu cá nhân trên đĩa.** Bản đầy đủ trong `queue/`. Log chỉ đoạn đã che.
17. **Ai sửa `knowledge/`.** Chỉ chủ sửa giá. Agent chỉ đề xuất diff.

### Còn mở

3. **Gmail nào là mail việc.** Chưa xác nhận. Chủ sẽ hỏi khách. Không bịa địa chỉ. Chỉ một hộp việc khi đã xác nhận; mail cá nhân không nối.

---

## 13. Nguồn ngắn

Research ở mục 2. Thêm:

- Claude Code docs đã dẫn ở mục 2, gồm [costs](https://code.claude.com/docs/en/costs) và [headless](https://code.claude.com/docs/en/headless).
- Không dùng tài liệu harness hay policy của repo `hira-ecosystem` cho kế hoạch này.
