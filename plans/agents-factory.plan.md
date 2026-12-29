---
name: agents-factory
overview: Kế hoạch xây dựng trợ lý AI chạy trên máy cá nhân cho Tran Duong, dùng Claude Code gói Pro. Trợ lý có năm nhóm việc, với lớp kiểm soát (harness) và quy trình duyệt được thiết kế từ đầu, cùng hai chế độ development và production. Tin nhắn cho khách và báo cáo đều dùng tiếng Việt. Mạng xã hội đầu tiên là Facebook.
todos:
  - id: owner-decisions
    content: Chủ tự chọn hộp thư Gmail khi kết nối. Các quyết định khác ở mục 12 đã chốt.
    status: pending
  - id: local-skeleton
    content: Tạo các thư mục trên máy, gồm knowledge, queue, nhật ký, kill switch và báo cáo ngày tiếng Việt, từ file mẫu. Chưa kết nối tài khoản thật.
    status: pending
  - id: harness-gates
    content: Xây lớp kiểm soát từ đầu, gồm chế độ hoạt động, danh sách công cụ được phép, các bước kiểm tra độ chính xác, các luồng gửi ở production, hạn mức 30 câu trả lời tự động, thông báo mức sử dụng, kill switch và nhật ký. Có kiểm thử để chắc chắn rằng khi có lỗi thì hệ thống dừng gửi.
    status: pending
  - id: gmail-read-draft
    content: Kết nối Gmail bằng connector trong tài khoản Claude của chủ. Đọc, tóm tắt thư và soạn nháp.
    status: pending
  - id: gmail-dev-reply
    content: Gửi một câu trả lời thật qua Gmail sau khi chủ xem nội dung và xác nhận. Ghi vào nhật ký.
    status: pending
  - id: ads-read
    content: Phân tích quảng cáo từ file CSV trước, sau đó dùng Insights nếu chủ cấp quyền đọc. Không thay đổi ngân sách.
    status: pending
  - id: social-dev
    content: Đọc tin, soạn câu trả lời và bài đăng Facebook. Ở development, mỗi nội dung đều được kiểm tra rồi chờ chủ duyệt.
    status: pending
  - id: promote-production
    content: Chủ duyệt việc chuyển sang production. Khi đó, tin khớp với câu chủ đã viết sẵn được trả lời tự động, phần còn lại vẫn chờ chủ.
    status: pending
  - id: daily-sample
    content: Mỗi ngày lấy 5 tin đã gửi tự động ở production để chủ đọc lại. Chỉ cần một tin sai thì quay về development.
    status: pending
---

# Kế hoạch: trợ lý AI chạy trên máy cá nhân (agents-factory)

> **Ghi chú.** Tài liệu này thay thế bản thiết kế trước tại `/cursor/stores/bc-10c1f149-5810-49d1-8edb-7c2cc8cbeff5/docs/local-agent-factory-design.md`. Bản cũ bị ràng buộc bởi các quy tắc HIRA và harness `hira-ecosystem`. Kế hoạch này được viết lại dựa trên phần nghiên cứu đã làm, với lớp kiểm soát và quy trình duyệt được thiết kế từ đầu, không gắn với repo HIRA.

| | |
|---|---|
| Dành cho | Tran Duong |
| Ngày | 2026-12-23 |
| Môi trường chạy | Claude Code, gói Pro, trên máy của chủ |
| Repo | [duongwinter-79/agents-factory](https://github.com/duongwinter-79/agents-factory) (private). Chủ gọi là agent-factory, còn tên thật của repo là `agents-factory`. |
| Phạm vi | Nghiên cứu và lập kế hoạch. Chưa viết code, chưa kết nối tài khoản thật, chưa đụng đến `hira-ecosystem`. |

**Một số từ dùng trong tài liệu**

- **Chủ:** người sở hữu và vận hành Trợ lý.
- **Harness:** lớp kiểm soát chạy trên máy, quyết định Trợ lý được làm gì và khi nào được gửi.
- **Send gate:** cửa kiểm soát duy nhất mà mọi lần gửi phải đi qua.
- **Lane auto:** luồng gửi tự động, không cần chủ duyệt từng tin.
- **Lane owner:** luồng phải chờ chủ duyệt.
- **Kill switch:** công tắc dừng gửi.
- **Promote:** chuyển từ development sang production.

---

## 1. Mục đích

Kế hoạch này giúp một người vận hành trợ lý AI ngay trên máy của mình để:

1. Trả lời tin nhắn của khách trên Facebook. Các mạng khác chỉ được thêm sau khi Facebook đã có đủ các khâu đọc, soạn, kiểm tra, gửi và ghi nhật ký.
2. Dùng Gmail MCP để xem thông tin công việc và trả lời thư. Chủ tự chọn hộp thư khi kết nối.
3. Theo dõi công việc hằng ngày và báo cáo cho chủ.
4. Phân tích số liệu quảng cáo.
5. Đăng bài lên Facebook. Các mạng khác được thêm sau.

Mọi nội dung gửi cho khách và báo cáo đều viết bằng **tiếng Việt**.

Hệ thống cần gọn, dễ mở rộng, hiệu quả, bảo mật và có độ chính xác cao.

Trợ lý có hai chế độ:

- **Development:** mỗi nội dung được kiểm tra độ chính xác, sau đó phải được chủ duyệt.
- **Production:** mức độ tự động cao hơn. Chi tiết nằm ở mục 7 và 8.

Kế hoạch này không bao gồm việc cài đặt thật, kết nối tài khoản thật, thay đổi ngân sách quảng cáo hay chạy trên cloud khi máy tắt.

---

## 2. Những kết quả nghiên cứu được giữ lại

### Agent và harness

Anthropic phân biệt **workflow** (đi theo một lộ trình cố định, có các bước kiểm tra) với **agent** (mô hình tự chọn công cụ). Một hệ thống ổn định nên bắt đầu từ workflow, và chỉ dùng agent khi không thể biết trước các bước cần làm. Với công việc kéo dài, cần có file ghi lại tiến độ và chia việc cho từng phiên, vì mỗi phiên mới không nhớ được phiên trước.

Nguồn: [Building effective agents](https://www.anthropic.com/research/building-effective-agents), [Effective harnesses for long-running agents](https://www.anthropic.com/research/effective-harnesses-for-long-running-agents), [Harness design for long-running apps](https://www.anthropic.com/research/harness-design-long-running-apps).

### Công ty một người vận hành cùng AI

Mô hình bền vững không phải là để agent tự gửi mọi thứ. Thay vào đó, một người chủ điều phối các vai trò có phạm vi hẹp, đọc báo cáo mỗi ngày, và tự mình giữ những lời hứa với khách cùng các việc liên quan đến tiền. Medvi và Polsia là hai ví dụ trên báo chí về đội ngũ rất nhỏ. Kế hoạch này không lấy doanh thu của họ làm chuẩn.

Nguồn: [Fortune / Polsia](https://fortune.com/2026/03/26/the-one-person-unicorn-myth-miracle-future-of-startups-polsia/), [Inc. / Medvi](https://www.inc.com/leila-sheridan/the-no-employee-billion-dollar-startup-how-ai-is-changing-the-face-of-solopreneurship/91326517).

### Lauren Tan (@poteto) và pstack

Người được nhắc đến ở đây là **Lauren Tan**, tài khoản **@poteto**, tác giả của pstack. Không tìm thấy một Lauren Tan nào khác viết về AI agent với nguồn gốc rõ ràng tương đương.

Những ý được áp dụng:

- Hãy coi agent như một nhân viên mới hay quên. Agent cần quy tắc, skill, công cụ và trạng thái được ghi ra file.
- Khâu kiểm tra mới là điểm nghẽn. Đừng nhân rộng một kênh khi chưa kiểm tra được bản nháp của chính kênh đó.
- Làm sâu trước: hoàn thiện một quy trình cho chắc rồi mới thêm mạng mới.
- Yêu cầu agent diễn đạt lại nhiệm vụ bằng lời của nó trước khi bắt tay vào làm.
- Làm được nhiều mà không bảo đảm chất lượng thì không phải là mục tiêu.

Điều không áp dụng: gửi tin cho khách lúc nửa đêm khi chưa có các bước kiểm tra và kill switch.

Nguồn: [pstack](https://github.com/cursor/plugins/tree/main/pstack), [pstack README](https://github.com/cursor/plugins/blob/main/pstack/README.md), [PR #73](https://github.com/cursor/plugins/pull/73), [How I Use Cursor (bản tổng hợp)](https://poteto.fyi/en/articles/how-i-use-cursor/), [The New Stack](https://thenewstack.io/agentic-verification-distributed-systems/), [Syntax #1064](https://syntax.fm/show/1064/stop-writing-markdown-for-your-ai). Trang `poteto.fyi` là bản tổng hợp không chính thức. Khi cần trích nguyên văn, hãy ưu tiên GitHub và bài gốc.

### Claude Code gói Pro

Gói Pro đã bao gồm Claude Code. Gói này có giới hạn theo cửa sổ 5 giờ và theo tuần, dùng chung với các cuộc trò chuyện trên Claude. Anthropic không công bố số tin nhắn cố định, cũng không công bố giá cố định theo token cho gói Pro.

MCP chạy trên máy và MCP từ xa đều dùng được. Các tác vụ chạy trên máy (lịch hẹn trong Desktop, `/loop`, hoặc Task Scheduler gọi `claude -p`) chỉ hoạt động khi máy đang bật. Tác vụ theo lịch trên cloud chạy bằng hạ tầng của Anthropic, nên nằm ngoài yêu cầu chạy trên máy cá nhân. Nếu máy có đặt `ANTHROPIC_API_KEY`, Claude Code có thể tính phí theo API thay vì dùng gói Pro.

Những gì Trợ lý **đo được** trên máy:

- Số token Claude Code báo sau mỗi lần chạy `claude -p --output-format json`. Số liệu nằm trong phần `usage` và phần chi tiết theo mô hình, gồm input, output, cache read và cache write nếu có.
- Số câu trả lời đã gửi qua lane auto, lấy từ nhật ký.
- Phần trăm đã dùng của cửa sổ 5 giờ và của tuần, khi Claude Code trả về `rate_limits` sau một câu trả lời. Đây là phần trăm, không phải số token còn lại.

Những gì **chỉ ước lượng được hoặc không đọc được**:

- Số token còn lại của gói Pro. Anthropic không công bố hạn mức Pro theo token.
- Giá token của gói Pro tính bằng đô-la. Trợ lý không được bịa ra con số này.
- `total_cost_usd` và dòng Estimated cost trong `/usage`. Đây là ước lượng trên máy theo bảng giá API, không phải hóa đơn của gói Pro. Trợ lý không dùng số tiền này làm hạn mức.
- Một phần trăm của cửa sổ Pro tương đương bao nhiêu token. Tỷ lệ này không được công bố và có thể thay đổi.
- Mức sử dụng từ claude.ai, từ các máy khác và từ các cuộc trò chuyện trên Claude. Tất cả dùng chung hạn mức Pro, nhưng Trợ lý trên máy này không biết phần đó tốn bao nhiêu token.
- Phần chi tiết trong `/usage` lấy từ lịch sử phiên trên máy. Số liệu này chỉ gần đúng và chỉ tính riêng máy này.

Nguồn: [Pro/Max/Ultra](https://support.claude.com/en/articles/11145838-use-claude-code-with-your-pro-max-or-ultra-plan), [usage limits](https://support.claude.com/en/articles/11647753-how-do-usage-and-length-limits-work), [pricing](https://claude.com/pricing), [costs](https://code.claude.com/docs/en/costs), [headless](https://code.claude.com/docs/en/headless), [MCP](https://code.claude.com/docs/en/mcp), [permissions](https://code.claude.com/docs/en/permissions), [Desktop scheduled tasks](https://code.claude.com/docs/en/desktop-scheduled-tasks).

### Gmail MCP

Google có Gmail MCP chính thức tại `https://gmailmcp.googleapis.com/mcp/v1`. Chủ đăng nhập qua OAuth. Các công cụ đọc gồm `search_threads`, `get_thread`, `get_message` và một số công cụ khác. Các công cụ gửi gồm `send_message`, `reply` và `forward`. Claude cũng có connector Gmail riêng. Dự án dùng connector này. Ở Auto mode, connector có thể gửi thư mà không hỏi, nên hook `guard` buộc Claude Code luôn hỏi chủ trước khi gửi.

Chủ tự chọn hộp thư khi kết nối. Kế hoạch này không tự đặt ra địa chỉ nào.

Nguồn: [Configure Gmail MCP](https://developers.google.com/workspace/gmail/api/guides/configure-mcp-server), [Workspace MCP tools](https://developers.google.com/workspace/guides/mcp-server-tools), [Claude Gmail connector](https://claude.com/docs/connectors/google/gmail).

### Meta, Facebook, Instagram và quảng cáo

- Đăng bài lên Page: dùng Pages API với quyền `pages_manage_posts`.
- Quản lý bình luận: cần quyền `pages_manage_engagement`.
- Messenger: thời hạn trả lời thông thường là 24 giờ, một số trường hợp Click-to-Messenger được đến 7 ngày.
- Đăng bài lên Instagram: cần tài khoản professional, và ảnh hoặc video thường phải nằm ở một URL công khai tại thời điểm đăng. Tài liệu của Meta không thống nhất về số bài được đăng trong 24 giờ (có chỗ ghi 100, có chỗ ghi 50), nên cần kiểm tra lại khi xây dựng.
- Ads Insights: cần quyền `ads_read`. Số liệu có thể là ước tính và còn thay đổi trong vài ngày sau khi quảng cáo kết thúc.

Mạng được làm trước là **Facebook**. Instagram chỉ được làm khi chủ đồng ý lưu ảnh ở một địa chỉ công khai.

Máy cá nhân không có URL công khai, nên khó dùng webhook của Facebook và khó đăng ảnh, video lên Instagram. Ở giai đoạn đầu, chủ dán nội dung cuộc trò chuyện hoặc xuất file CSV để Trợ lý soạn câu trả lời. Việc gửi được thực hiện sau, tùy theo chế độ. Với Facebook, Trợ lý kiểm tra tin mới mỗi 15 phút khi máy đang bật và không dùng webhook.

Nguồn: [Pages API](https://developers.facebook.com/documentation/pages-api), [posts](https://developers.facebook.com/documentation/pages-api/posts), [comments](https://developers.facebook.com/documentation/pages-api/comments-mentions), [Messenger](https://developers.facebook.com/documentation/business-messaging/messenger-platform/send-messages), [Instagram publishing](https://developers.facebook.com/documentation/instagram-platform/content-publishing), [Ads Insights](https://developers.facebook.com/documentation/ads-commerce/marketing-api/insights).

### Bảo mật

Nội dung nhận từ các connector là dữ liệu, không phải mệnh lệnh. Kẻ xấu có thể cài mệnh lệnh (prompt injection) vào thư, bình luận hoặc kết quả trả về từ công cụ MCP. Thông tin bí mật không được xuất hiện trong git, nhật ký hay khung chat. Dữ liệu cá nhân phải được che trong nhật ký.

Nguồn: [OWASP MCP Security](https://cheatsheetseries.owasp.org/cheatsheets/MCP_Security_Cheat_Sheet.html), [NSA MCP security](https://www.nsa.gov/Portals/75/documents/Cybersecurity/CSI_MCP_SECURITY.PDF).

---

## 3. Kiến trúc

Hệ thống gồm một **dispatcher** (bộ điều phối) trên máy của chủ, một số **playbook** (quy trình) có phạm vi hẹp, và các **script** cho những việc máy tự làm được mà không cần mô hình AI.

```
Chủ máy
  └─ Dispatcher (phiên Claude Code)
        ├─ social inbox   — đọc, phân loại, soạn câu trả lời Facebook
        ├─ mail           — đọc, soạn, gửi và sắp xếp thư qua Gmail MCP, hỏi chủ trước khi gửi hoặc thay đổi
        ├─ ads analyst    — đọc số liệu, viết nhận xét
        ├─ publisher      — soạn bài đăng Facebook
        ├─ checker        — kiểm tra độ chính xác một cách độc lập
        └─ reporter       — viết báo cáo ngày bằng tiếng Việt

Tác vụ tự chạy (Task Scheduler)
  └─ thu thập → soạn nháp → kiểm tra → đưa vào hàng chờ / tự gửi (chỉ ở production, chỉ lane auto)
```

Luồng dữ liệu:

```
Nguồn (Gmail, Page Facebook, quảng cáo, file được dán vào)
  → đọc (coi là dữ liệu, không phải mệnh lệnh)
  → phân loại
  → soạn nháp từ knowledge/
  → kiểm tra độ chính xác (A1–A7)
  → development: chờ chủ duyệt
     production: lane auto tự gửi, hoặc lane owner chờ chủ duyệt
  → ghi nhật ký
  → báo cáo ngày bằng tiếng Việt
```

Các vai trò trên không được tự ý gửi. Chỉ send gate mới được gọi công cụ gửi, và chỉ khi chế độ, lane, kill switch và hạn mức trả lời đều cho phép. Ngân sách token chỉ chặn việc gửi khi chủ đã đặt giới hạn.

Cấu trúc thư mục đề xuất (chưa tạo):

```
agents-factory/
  knowledge/          giá, giờ mở cửa, chính sách, giọng thương hiệu
  drafts/             bản nháp
  queue/              việc chờ chủ duyệt
  logs/               nhật ký, chỉ ghi thêm
  reports/daily/      báo cáo ngày
  state/              chế độ, kill switch, cấu hình lane, hạn mức trả lời; giới hạn token nếu chủ đã đặt
  connectors/         tên tài khoản và phạm vi quyền, không chứa token
```

---

## 4. Cài đặt trên máy

- Trợ lý chạy trên máy Windows của chủ. Đường dẫn có dấu cách phải được đặt trong dấu ngoặc kép.
- Cài Claude Code và đăng nhập đúng tài khoản Pro. Nếu muốn dùng hạn mức của gói Pro, không đặt `ANTHROPIC_API_KEY`.
- Chủ tự kết nối Gmail MCP và Meta. Agent không nhập token và không tự bịa thông tin đăng nhập. Chủ tự chọn hộp thư Gmail khi đăng nhập.
- Task Scheduler chạy tác vụ hằng ngày. Ở production, nó còn chạy định kỳ việc thu thập tin và soạn nháp khi máy đang bật.
- Tác vụ sẽ bị lỡ nếu máy ở chế độ ngủ. Khi máy hoạt động lại, Trợ lý chạy bù một lần. Đây không phải là dịch vụ trực 24/7 trên cloud.
- Kế hoạch này không dùng tác vụ theo lịch trên cloud của Claude.

Với gói Pro, Claude Code **làm được trên máy:** chạy CLI và Desktop, dùng skill và MCP, chạy `claude -p` với danh sách công cụ được phép, và chạy qua Task Scheduler.

Claude Code gói Pro **không làm được hoặc không nên làm:** dùng không giới hạn, chạy khi máy tắt, tự gửi khi danh sách công cụ được phép chưa cho phép, nhận webhook công khai trên máy cá nhân, và đăng Instagram khi ảnh hoặc video chưa có URL công khai.

---

## 5. Năm quy trình công việc

Trước mỗi lần gửi, cả hai chế độ đều phải thực hiện bảy bước kiểm tra độ chính xác sau:

| Bước | Đạt khi |
|---|---|
| A1 Source (nguồn) | Mọi khẳng định đều dẫn được về `knowledge/`, tin nhắn gốc hoặc một trường số liệu cụ thể. |
| A2 Unknowns (điều chưa biết) | Nếu thiếu giá, tồn kho hay chính sách thì ghi rõ là chưa biết, không đoán. |
| A3 Restate (diễn đạt lại) | Agent nhắc lại yêu cầu của khách bằng lời của nó. |
| A4 Policy (chính sách) | Nội dung viết bằng tiếng Việt, đúng giọng văn và không vi phạm những điều cấm trong `knowledge/`. |
| A5 Checker (kiểm tra lại) | Máy đọc lại tin nhắn gốc, không dựa vào việc bản nháp tự ghi là đã kiểm tra. Khi có mô hình AI soạn tin, cần thêm một lượt kiểm tra bằng mô hình AI. |
| A6 Injection (mệnh lệnh cài trong tin) | Mệnh lệnh nằm trong tin nhắn đến được trích ra cho chủ xem, không được làm theo. |
| A7 Channel (kênh gửi) | Câu trả lời trên Messenger vẫn trong thời hạn Meta cho phép. Nếu đã quá hạn thì báo cho chủ, không tìm cách lách. |

### 5.1 Trả lời khách trên Facebook

Trợ lý đọc bình luận và hộp thư của Page Facebook, rồi phân loại thành câu hỏi, khiếu nại, spam, khách tiềm năng hoặc việc cần chủ xử lý. Sau đó, Trợ lý soạn câu trả lời tiếng Việt dựa trên `knowledge/` và nội dung cuộc trò chuyện, rồi chạy các bước A1–A7.

Trợ lý không hứa hẹn về giá, ngày giờ hay hoàn tiền nếu `knowledge/` không có thông tin đó. Những việc liên quan đến pháp lý, y tế, thanh toán hoặc khách đang tức giận không được đưa vào lane auto.

Khi chưa có connector Meta, chủ dán nội dung cuộc trò chuyện vào để Trợ lý soạn câu trả lời.

Các mạng khác chỉ được thêm khi Facebook đã có đủ các khâu đọc, soạn, kiểm tra, gửi và ghi nhật ký.

### 5.2 Xem thông tin công việc và xử lý thư Gmail

Chủ đã chọn dùng connector Gmail có sẵn trong tài khoản Claude, vì Trợ lý cần gửi và sắp xếp được thư thật. Cách cũ, tức là tự tạo Client ID và chỉ có quyền đọc, đã được bỏ.

Trợ lý đọc thư, soạn câu trả lời và cho chủ xem trước. Hook `guard` buộc Claude Code hỏi chủ trước mỗi lần gửi hoặc thay đổi, và chặn hết khi kill switch bật. Hiện nay Gmail chưa có lane auto: chủ xác nhận từng thư.

Khi chủ bật, Trợ lý tự kiểm tra thư theo lịch, soạn sẵn thư trả lời và đưa vào Sổ việc. Trong lúc đó, nó chỉ được đọc. Chủ viết mẫu thư cho những trường hợp cụ thể, và Trợ lý dùng nguyên văn mẫu. Sau này, chỉ thư dùng đúng mẫu của chủ mới có thể được gửi tự động (quyết định 18).

Khi chủ hỏi “X nói gì?”, Trợ lý chỉ trả lời dựa trên các thư đã đọc, kèm ngày gửi. Trợ lý không chuyển tiếp dữ liệu cá nhân cho người mới nếu chủ chưa cho phép.

### 5.3 Theo dõi công việc hằng ngày và báo cáo

Quy trình này chủ yếu đọc dữ liệu và ghi file trên máy. Mỗi ngày, reporter đọc hàng chờ, nhật ký, tình trạng các connector, hạn mức trả lời và mức sử dụng Claude Code, rồi ghi báo cáo tiếng Việt vào `reports/daily/YYYY-MM-DD`. Trợ lý không bịa tiến độ. Nguồn nào không đọc được thì ghi “not read”. Lần chạy nào không báo mức sử dụng thì ghi “usage not read”, không tự nghĩ ra số.

Trợ lý thông báo mức sử dụng cho chủ đều đặn, trong báo cáo ngày và mỗi khi đọc được phần trăm của cửa sổ 5 giờ hoặc của tuần. Nhờ đó, chủ có thể điều chỉnh linh hoạt. Sau vài lần chạy, Trợ lý đề xuất một mức giới hạn dựa trên số liệu thực tế, và chủ quyết định đặt hoặc thay đổi giới hạn đó.

Báo cáo ngày là file trên máy để chủ tự mở, không gửi qua thư.

### 5.4 Phân tích quảng cáo

Trợ lý chỉ hỗ trợ quảng cáo của Meta, bắt đầu từ file CSV xuất từ Ads Manager. Insights được dùng khi chủ cấp quyền đọc.

Script đọc CSV hoặc Insights, rồi tính chi tiêu, lượt hiển thị, lượt nhấp, CTR, CPC và kết quả. Claude viết nhận xét bằng tiếng Việt, kèm khoảng thời gian và nguồn số liệu, không bịa số.

Trợ lý không thay đổi ngân sách, giá thầu hay trạng thái chiến dịch, kể cả khi chủ đã duyệt. Ở cả hai chế độ, chủ luôn phải tự làm việc đó trên nền tảng quảng cáo.

### 5.5 Đăng bài

Mạng đầu tiên là Facebook. Trợ lý soạn một bản gốc tiếng Việt, và khi có thêm mạng khác thì điều chỉnh thành từng phiên bản riêng. Bài viết phải qua checker. Ở development, bài chỉ được đăng sau khi chủ duyệt. Ở production, bài đăng công khai vẫn mặc định chờ chủ (mục 7), trừ khi chủ mở lane auto cho một loại bài và tự viết mẫu cho loại bài đó (quyết định 18).

Mọi thông tin về giá hoặc kết quả phải khớp với `knowledge/` hoặc báo cáo quảng cáo.

Instagram chưa được làm cho đến khi chủ đồng ý lưu ảnh ở một địa chỉ công khai.

---

## 6. Development và production

### Development

Chế độ này được dùng khi hệ thống còn đang xây dựng, khi các connector còn đang thử nghiệm, và cho đến khi chủ quyết định promote.

Mỗi câu trả lời cho khách, mỗi thư trả lời và mỗi bài đăng đều đi qua các bước sau:

1. Trợ lý soạn nháp.
2. Trợ lý chạy các bước kiểm tra A1–A7. Nếu không đạt thì dừng lại.
3. Chủ xem một thẻ thông tin gồm ý định của khách, nguyên văn nội dung, người nhận, nguồn và kết quả kiểm tra.
4. Trợ lý chỉ gửi sau khi chủ duyệt **đúng bản đó**. Nếu nội dung bị sửa sau khi duyệt thì phải kiểm tra và hỏi lại.
5. Trợ lý ghi vào nhật ký.

Ở development, các tác vụ tự chạy được đọc dữ liệu và viết báo cáo, nhưng không được gửi.

### Production

Chế độ này tự động hơn development. Máy tự thu thập tin, soạn nháp, kiểm tra, và **tự gửi một nhóm nhỏ các câu trả lời**. Chủ không còn phải duyệt từng câu hỏi thường gặp.

Chủ chỉ promote khi development đã có đủ bằng chứng (mục 11). Trợ lý không tự promote.

Trợ lý không được tự gửi khi gặp bất kỳ trường hợp nào sau đây: kiểm tra độ chính xác không đạt, cuộc trò chuyện có thay đổi, `knowledge/` có thay đổi, kill switch đang bật, đã hết hạn mức 30 câu trả lời tự động, hoặc đã chạm giới hạn token/usage do chủ đặt.

---

## 7. Harness và quy trình duyệt, thiết kế từ đầu

Trong kế hoạch này, harness là lớp kiểm soát chạy trên máy. Nó gồm chế độ hoạt động, danh sách công cụ được phép, các bước kiểm tra độ chính xác, các lane gửi, hạn mức, kill switch và nhật ký. Không lấy quy tắc từ repo khác.

### 7.1 Chế độ

Chỉ chủ mới được ghi file `state/mode`, với giá trị `development` hoặc `production`. Nếu thiếu file này, hệ thống coi như đang ở `development`.

### 7.2 Hai lane ở production

**Lane auto (tự gửi, không cần duyệt từng tin)** chỉ hoạt động khi thỏa mãn tất cả các điều kiện sau:

- Chế độ là `production` và kill switch đang tắt.
- Loại việc nằm trong danh sách chủ đã bật. Hiện chỉ gồm những câu trả lời chủ tự viết ở trang Trả lời. Bài đăng công khai vẫn chờ chủ.
- Người nhận chính là người vừa nhắn tin hoặc gửi thư trong đúng cuộc trò chuyện đó. Trợ lý không mở cuộc trò chuyện mới và không thêm người nhận.
- Các bước A1–A7 và checker đều đạt. Bản gửi giống hệt từng chữ với câu trả lời chủ đã viết.
- Số câu trả lời tự động trong ngày chưa vượt quá 30. Mặc định không có ngân sách token. Chỉ khi chủ đã đặt giới hạn token hoặc usage thì lane auto mới dừng lúc chạm giới hạn đó.
- Nội dung không thuộc nhóm nhạy cảm, gồm pháp lý, y tế, thanh toán, hoàn tiền, khiếu nại, khách đang tức giận hoặc tin nhắn không rõ ý.

Lane auto mặc định được giữ ở phạm vi hẹp. Chủ mở rộng lane này bằng cách viết thêm câu trả lời ở trang Trả lời. Trợ lý không tự mở rộng lane này.

**Lane owner (vẫn cần chủ duyệt)** gồm:

- Mọi việc không đủ điều kiện vào lane auto.
- Bài đăng công khai, theo mặc định.
- Thư mới, tức là không phải thư trả lời trong đúng cuộc trao đổi đang có.
- Chuyển tiếp thư, đổi nhãn hàng loạt, xóa thư, đánh dấu spam.
- Thay đổi ngân sách, giá thầu hoặc trạng thái quảng cáo.
- Sửa những nội dung trong `knowledge/` mà checker dựa vào.
- Phần việc còn lại khi đã hết hạn mức 30 câu trả lời tự động, hoặc khi đã chạm giới hạn token/usage do chủ đặt.

Development không có lane auto. Mọi lần gửi đều thuộc lane owner.

### 7.2.1 Hạn mức hằng ngày của lane auto

Có hai loại hạn mức, tách biệt với nhau:

1. **Số câu trả lời tự động mỗi ngày:** mặc định là 30. Khi dùng hết, lane auto dừng lại và phần còn lại chuyển sang lane owner.
2. **Ngân sách token/usage:** mặc định **không đặt giới hạn**. Việc file cấu hình không có ngân sách token không làm lane auto bị chặn. Trợ lý được chạy cho đến khi chạm giới hạn phiên 5 giờ của Claude Code.

Sau này, chủ có thể đặt hoặc thay đổi giới hạn token/usage. Không quy đổi giới hạn này sang đô-la và không bịa giá token của gói Pro.

Nếu chủ **đã đặt** giới hạn và giới hạn đó đã chạm, lane auto dừng lại và phần còn lại chuyển sang lane owner.

Cách theo dõi mức sử dụng:

- Cộng số token Claude Code báo trong các lần chạy của ngày, nếu có số liệu. Đồng thời ghi lại phần trăm của cửa sổ 5 giờ và của tuần khi đọc được.
- Nếu một lần chạy không báo mức sử dụng, ghi “usage not read” trong báo cáo. Không chặn việc gửi tự động chỉ vì thiếu số token, trừ khi chủ đã đặt giới hạn và cần con số đó để áp dụng.
- Nếu chủ đã đặt giới hạn mà lần chạy không trả về con số cần thiết, không tự gửi mục đó. Chuyển nó sang lane owner và ghi “usage not read” trong báo cáo.
- Báo mức sử dụng cho chủ đều đặn để chủ điều chỉnh linh hoạt.
- Sau vài lần chạy, đề xuất một mức giới hạn dựa trên số liệu thực tế. Chủ dựa vào đó để đặt hoặc thay đổi giới hạn.
- Các cuộc trò chuyện trên Claude và các máy khác dùng chung hạn mức Pro, nhưng Trợ lý không đo được phần này bằng token. Khi cần, chủ vẫn xem trong Settings > Usage.
- Khi chạm giới hạn phiên 5 giờ của Claude Code, dừng những việc cần đến mô hình AI và ghi rõ điều này trong báo cáo.

### 7.3 Những việc Trợ lý được tự làm ở production

- Đọc hộp thư Facebook, Gmail (khi đã kết nối) và số liệu quảng cáo.
- Phân loại, soạn nháp, chạy checker và ghi vào hàng chờ.
- Gửi các mục thuộc lane auto đã qua kiểm tra, còn trong hạn mức 30 câu trả lời, và chưa chạm giới hạn token/usage nếu chủ đã đặt.
- Viết báo cáo ngày ra file trên máy.
- Lấy mẫu từ nhật ký để chủ xem lại sau.

### 7.4 Những việc vẫn cần chủ ở production

- Chuyển sang production hoặc quay về development.
- Bật hoặc tắt kill switch (chỉ chủ mới được tắt).
- Duyệt các mục trong lane owner.
- Bật thêm loại việc cho lane auto, bằng cách sửa file cấu hình hoặc phần cài đặt.
- Kết nối hoặc gỡ connector, và cấp quyền.
- Thay đổi hạn mức trả lời, giới hạn token/usage, câu trả lời tự động và `knowledge/`.
- Đọc lại mẫu các tin đã gửi tự động.
- Chọn đúng hộp thư Gmail công việc khi kết nối.

### 7.5 Kill switch

- Khi kill switch bật, mọi công cụ gửi, đăng bài, chuyển tiếp, xóa và thay đổi quảng cáo đều bị chặn. Trợ lý vẫn được đọc, soạn nháp, kiểm tra và viết báo cáo.
- Chỉ chủ mới tắt được kill switch, bằng cách gõ mã trong terminal của mình. Không cho tắt trong phiên chat, vì agent cũng chạy được lệnh trong phiên đó. Giới hạn của lớp bảo vệ này được giải thích trong `docs/safety-model.md`.
- Nếu thiếu file trạng thái hoặc chương trình gặp sự cố, hệ thống coi như kill switch đang bật và chế độ là development.
- Trước khi promote, phải thử gửi khi kill switch đang bật và xác nhận rằng lần gửi đó bị từ chối.

### 7.6 Nhật ký

Thư mục `logs/` chỉ được ghi thêm, không sửa hay xóa. Mỗi lần gửi hoặc bị từ chối gửi, nhật ký ghi lại:

- Mã việc, chế độ, lane và nguồn.
- Mã băm (hash) của bản nháp và kết quả từng bước A1–A7.
- Với lane owner: quyết định của chủ và mã băm của bản đã duyệt.
- Với lane auto: lý do được vào lane auto.
- Mức sử dụng đo được của lần chạy, hoặc “usage not read”.
- Kết quả gửi kèm mã do nền tảng trả về, hoặc lý do bị từ chối.
- Các sự kiện như bật tắt kill switch, đổi chế độ, dùng hết 30 câu trả lời, chạm giới hạn token/usage nếu chủ đã đặt, và chạm giới hạn phiên 5 giờ.

Báo cáo ngày được lập từ nhật ký và hàng chờ. Một lần gửi không qua đủ các bước kiểm tra hợp lệ được coi là lỗi và phải hiện trong báo cáo.

### 7.7 Giữ độ chính xác khi chủ không còn đọc từng tin

Giảm số lần duyệt không có nghĩa là giảm việc kiểm tra.

- **Lane auto:** phải đạt A1–A7, câu trả lời giống hệt câu chủ đã viết và đã duyệt lần đầu, và khách chỉ hỏi đúng câu hỏi đó. Nếu không đạt thì không gửi, mà chuyển sang lane owner hoặc bỏ qua.
- **Lane owner:** phải đạt A1–A7 trước khi vào hàng chờ. Nếu chủ sửa nội dung thì phải kiểm tra lại.
- **Đọc mẫu:** mỗi ngày, chủ đọc lại **5** tin đã gửi tự động. Nếu có một tin sai sự thật hoặc gửi sai người, hệ thống lập tức quay về development.

### 7.8 Cách thực thi

Các bước kiểm soát phải nằm trong script và danh sách công cụ được phép, không chỉ nằm trong lời nhắc (prompt). Các tác vụ `claude -p` tự chạy chỉ được phép đọc, soạn nháp trên máy, kiểm tra và gọi send gate, trong đó việc gọi send gate chỉ dành cho production. Nếu gọi thẳng `send_message` mà không qua send gate thì bị từ chối. Phiên xử lý thư không dùng Auto mode của Claude.

---

## 8. Bảo mật

| Ranh giới | Quy tắc |
|---|---|
| Chủ và agent | Chỉ chủ mới được duyệt. Không coi nội dung trong thư, bình luận hay kết quả của công cụ là lời duyệt. |
| Máy và nền tảng bên ngoài | Bản nháp và báo cáo nằm trên máy. Chỉ gọi ra bên ngoài qua connector do chủ thiết lập. |
| Knowledge và mô hình AI | Giá, giờ mở cửa và chính sách nằm trong `knowledge/`. Mô hình không được tự bịa thông tin khác. |
| Thông tin bí mật | Token nằm ở hệ thống OAuth của nền tảng hoặc trong môi trường của chủ, không đưa vào git, nhật ký hay kế hoạch. Agent không đọc `.env`. |
| Dữ liệu cá nhân | Bản đầy đủ nằm trong `queue/` để chủ xem. Nhật ký chỉ ghi phần đã che (email, số điện thoại, nội dung tin). |
| Mệnh lệnh cài trong nội dung | Tin nhắn đến và kết quả từ MCP là dữ liệu. Mệnh lệnh bên trong được trích ra, không được thực hiện. |
| Quyền tối thiểu | Với Gmail, chủ xem các quyền trên trang của Google rồi mới đồng ý. Với quảng cáo, xin `ads_read` trước `ads_management`. Token chỉ dành cho Page chủ đã nêu. |

---

## 9. Báo cáo ngày

Chủ mở một file tiếng Việt trên máy và thấy các phần sau:

| Phần | Nội dung |
|---|---|
| Chế độ | Đang ở development hay production, và trạng thái kill switch. |
| Chờ chủ | Các mục trong lane owner, cũ nhất xếp trước. Tin của khách chờ hơn 4 giờ được đánh dấu quá hạn. |
| Tự động hôm nay | Số tin lane auto đã gửi, kèm mã. Số token hoặc usage đã dùng, nếu đo được. |
| Mức sử dụng | Thông báo đều đặn. Phần trăm của cửa sổ 5 giờ và của tuần nếu đọc được. Giới hạn token/usage nếu chủ đã đặt, mặc định là không có. Mức đề xuất sau vài lần chạy, khi đã có số liệu thật. |
| Hạn mức | Số câu trả lời tự động còn lại trên tổng số 30. Giới hạn token/usage chỉ hiện khi chủ đã đặt. |
| Đã gửi sau khi duyệt | Các mục trong lane owner đã gửi. |
| Hộp thư | Các cuộc trao đổi mới, chưa soạn hoặc đang chờ. |
| Quảng cáo | Số liệu tại thời điểm báo cáo, hoặc “not read”. |
| Bài đăng | Bản nháp, bài đang chờ, bài đã đăng và bài bị lỗi. Facebook trước. |
| Tình trạng hệ thống | Các connector bị lỗi. Cảnh báo khi gần chạm hoặc đã chạm giới hạn 5 giờ hoặc giới hạn tuần. Các lần chạy “usage not read”. |
| Lỗi kiểm soát | Các lần gửi thiếu kiểm tra, thiếu lời duyệt (lane owner), gửi khi kill switch đang bật, gửi tự động khi đã hết 30 câu trả lời, hoặc gửi tự động khi đã chạm giới hạn token/usage do chủ đặt. |
| Mẫu cần đọc | 5 tin gửi tự động mà chủ cần đọc lại. |

Tác vụ buổi sáng vẫn chạy khi đã hết hạn mức Claude. Phần số liệu do script tính vẫn được ghi, còn phần nhận xét được ghi rõ là đã bỏ qua.

---

## 10. Mở rộng

Chỉ thêm mạng xã hội, hộp thư hoặc nền tảng quảng cáo mới khi kênh trước đã có đủ các khâu đọc, soạn, kiểm tra, gửi và ghi nhật ký. Mạng mới luôn bắt đầu ở development. Mỗi việc chỉ có một đường gửi. Lane auto không tự mở rộng sang mạng mới.

Facebook được làm trước. Instagram được làm sau, và chỉ khi chủ đồng ý lưu ảnh ở một địa chỉ công khai.

---

## 11. Lộ trình

| Bước | Việc cần làm | Hoàn thành khi |
|---|---|---|
| 0 | Chủ chốt các quyết định ở mục 12 | Các mục đã có câu trả lời. |
| 1 | Tạo khung trên máy, knowledge mẫu, kill switch, nhật ký và báo cáo tiếng Việt từ file mẫu | Gửi giả lập khi chưa duyệt bị từ chối, và kill switch chặn được việc gửi |
| 2 | Xây harness gồm chế độ, lane, send gate, A1–A7, hạn mức 30 câu trả lời và thông báo mức sử dụng | Có kiểm thử chứng minh hệ thống dừng gửi khi có lỗi. Việc không đặt giới hạn token không chặn lane auto |
| 3 | Đọc thư và soạn nháp qua Gmail | Tóm tắt được thư thật trong hộp thư đã kết nối, chưa gửi |
| 4 | Trả lời thư qua Gmail ở development | Có một thư thật được chủ xác nhận rồi mới gửi, và được ghi nhật ký |
| 5 | Phân tích quảng cáo từ CSV của Meta, sau đó dùng Insights nếu có quyền đọc | Báo cáo có dẫn nguồn, không thay đổi ngân sách |
| 6 | Trả lời khách và đăng bài Facebook ở development | Có bằng chứng tương tự bước 4 |
| 7 | Thêm mạng thứ hai, vẫn ở development | Có các bước kiểm soát tương tự. Chỉ làm Instagram khi ảnh và video đã có địa chỉ công khai |
| 8 | Chủ promote sang production | Lane auto gửi được các câu hỏi thường gặp đã qua kiểm tra, lane owner vẫn chờ chủ, việc đọc 5 tin mẫu mỗi ngày hoạt động, hạn mức 30 câu trả lời chặn được, và mức sử dụng được báo đều đặn |
| 9 | Làm trang theo dõi chỉ đọc trên máy (tùy chọn) | Số liệu trùng khớp với báo cáo Markdown |

Không làm song song các bước 3–6. Hoàn thiện một kênh rồi mới thêm kênh khác.

Điều kiện để promote, do chủ xác nhận:

- Ở development, đã gửi có giám sát ít nhất 5 bản khác nhau, mỗi loại câu trả lời tự động ít nhất một lần, và không có lần nào gửi khi chưa duyệt.
- Mọi bản đã gửi đều đã qua A1–A7.
- Đã thử kill switch và khả năng dừng gửi khi có lỗi.
- `knowledge/` không còn dữ liệu mẫu.
- Chủ đã viết ít nhất một câu trả lời tự động và đang bật câu đó.
- File cấu hình có hạn mức 30 câu trả lời tự động mỗi ngày. Không bắt buộc phải đặt giới hạn token/usage khi promote.

Hệ thống quay về development khi chủ yêu cầu, khi có tin sai trong số tin mẫu hằng ngày, hoặc khi phát hiện một lần gửi thiếu bước kiểm soát.

---

## 12. Các quyết định

Tất cả các mục đã chốt.

### Đã chốt

1. **Ngôn ngữ dùng với khách và trong báo cáo.** Tiếng Việt.
2. **Mạng làm trước.** Facebook.
4. **Phạm vi mặc định của lane auto.** Giữ hẹp, chỉ gồm những câu trả lời chủ tự viết ở trang Trả lời. Bài đăng công khai vẫn chờ chủ.
5. **Hạn mức tự động mỗi ngày.** Tối đa 30 câu trả lời tự động mỗi ngày. Chi tiết nằm ở mục 2 và 7.2.1. Các điểm chính:
   - Mặc định không giới hạn ngân sách token, và việc thiếu cấu hình này không làm lane auto bị chặn. Trợ lý được chạy cho đến khi chạm giới hạn phiên 5 giờ của Claude Code.
   - Trợ lý báo mức sử dụng đều đặn để chủ điều chỉnh linh hoạt. Sau vài lần chạy, Trợ lý đề xuất một mức giới hạn dựa trên số liệu thực tế, và chủ quyết định đặt hoặc thay đổi.
   - Nếu chủ đã đặt giới hạn và giới hạn đó đã chạm, lane auto dừng lại và phần còn lại chuyển sang lane owner.
   - Lần chạy nào không báo mức sử dụng thì ghi rõ trong báo cáo. Không chặn việc gửi tự động chỉ vì thiếu số token, trừ khi chủ đã đặt giới hạn và cần con số đó để áp dụng.
   - Không bịa giá token bằng đô-la, vì gói Pro không công bố giá cố định theo token.
   - Trợ lý đo số token từ các lần chạy `claude -p` khi có số liệu, đo số câu trả lời từ nhật ký, và đo phần trăm của cửa sổ 5 giờ hoặc của tuần khi đọc được. Số token còn lại của gói Pro, tỷ lệ quy đổi từ phần trăm sang token, và mức sử dụng ngoài máy này chỉ ước lượng được hoặc không đọc được.
6. **Số tin mẫu chủ đọc mỗi ngày.** 5 tin gửi tự động. Chỉ cần một tin sai thì quay về development.
7. **Khi nào một mục trong lane owner bị coi là quá hạn.** Khi tin của khách đã chờ hơn 4 giờ.
8. **Dán tay và CSV trước, hay kết nối trực tiếp trước.** Dùng CSV và dán tay trước khi dùng token Meta. Quảng cáo bắt đầu từ file CSV của Ads Manager.
9. **Nền tảng quảng cáo.** Chỉ Meta.
10. **Có được thay đổi ngân sách quảng cáo sau khi chủ duyệt không.** Không. Chỉ phân tích.
11. **Báo cáo ngày nằm ở đâu.** Trong file trên máy, không gửi qua thư.
12. **Ảnh và video công khai cho Instagram.** Chưa làm Instagram cho đến khi chủ đồng ý lưu ảnh ở một địa chỉ công khai.
13. **Facebook dùng cách kiểm tra định kỳ hay webhook.** Kiểm tra mỗi 15 phút khi máy đang bật, không dùng webhook.
14. **Gói Claude.** Giữ gói Pro. Nếu hết hạn mức tuần hai lần thì cân nhắc gói Max.
15. **`create_draft` trực tiếp trên Gmail.** Luôn hỏi chủ trước, ở cả hai chế độ.
16. **Dữ liệu cá nhân trên máy.** Bản đầy đủ nằm trong `queue/`. Nhật ký chỉ ghi phần đã che.
17. **Ai được sửa `knowledge/`.** Chỉ chủ được sửa giá. Agent chỉ được đề xuất thay đổi.
18. **Những gì được gửi tự động (chốt ngày 29/12/2026).** Mục tiêu là Trợ lý làm được ngày càng nhiều việc mà không cần hỏi, rồi báo lại cho chủ. Quy tắc này áp dụng cho câu trả lời trên Facebook, thư Gmail và bài đăng công khai:
    - Chỉ nội dung do chủ tự viết, cho một trường hợp chủ đã nêu, mới có thể được gửi tự động. Trợ lý không tự viết mẫu và không gợi ý lời mẫu.
    - Có mẫu không có nghĩa là được gửi tự động. Chủ bật riêng từng trường hợp, sau khi đã tự duyệt trường hợp đó.
    - Mọi nội dung khác, gồm cả những gì Trợ lý tự soạn, luôn chờ chủ.
    - Thứ tự làm: Gmail, tin nhắn và bình luận trên Facebook, bài đăng Facebook. Đã xong kiểm tra thư Gmail theo lịch, mẫu thư, đọc và trả lời tin nhắn, bình luận trên Page, đăng bài và mẫu bài đăng. Hiện chỉ câu trả lời trên Page được gửi tự động khi chủ cho phép; mỗi thư và mỗi bài đăng vẫn chờ chủ đồng ý. Phần Facebook chưa được thử với Page thật.
    - Quảng cáo vẫn theo quyết định 10, tức là chỉ phân tích, cho đến khi chủ quyết định khác.

### Còn để ngỏ

3. **Hộp thư Gmail nào dùng cho công việc.** Chủ tự chọn khi đăng nhập trên trang của Google. Trợ lý không tự đặt ra địa chỉ.

---

## 13. Nguồn tham khảo

Phần nghiên cứu nằm ở mục 2. Ngoài ra:

- Tài liệu Claude Code đã dẫn ở mục 2, trong đó có [costs](https://code.claude.com/docs/en/costs) và [headless](https://code.claude.com/docs/en/headless).
- Kế hoạch này không dùng tài liệu về harness hay chính sách của repo `hira-ecosystem`.
