# Hướng dẫn cho người sửa mã nguồn

Trang này dành cho người, hoặc Claude, đang sửa chương trình. Người dùng Trợ lý hằng ngày không cần đọc.

Trợ lý đang làm việc với hộp thư và dữ liệu thật của chủ. Vì vậy, khi sửa mã nguồn, điều quan trọng nhất là không đụng vào dữ liệu đó và không làm yếu các bước hỏi lại.

## Những điều phải giữ

- **Chỉ thử trong thư mục tạm.** Luôn thêm `--root` khi chạy thử. Thiếu `--root`, chương trình dùng ngay dữ liệu thật của chủ.
- **Không làm thay chủ.** Duyệt câu trả lời, tắt công tắc dừng gửi và chuyển sang `production` là việc của chủ. Bạn chỉ được đổi các file trong `state/` ở thư mục tạm.
- **Không đọc và không ghi lại mật khẩu, token hay file `.env`.** Không đưa dữ liệu của chủ hay của khách lên git, kể cả trong kiểm thử, ảnh chụp màn hình và mô tả pull request.
- **Câu trả lời tự động là lời của chủ.** Chương trình chỉ nhận ra câu hỏi rồi gửi nguyên văn. Đừng thêm câu soạn sẵn, và đừng cho Trợ lý lệnh nào để viết hay sửa chúng.
- **Quảng cáo chỉ để đọc.** Không thêm chức năng đổi ngân sách, giá thầu hay chiến dịch.
- **Trợ lý dùng được cho mọi ngành nghề.** Cửa hàng trong `samples/` chỉ là ví dụ, nên đừng đưa thông tin riêng của một ngành vào chương trình.
- **Chủ chỉ thấy tiếng Việt.** Lỗi từ máy, từ Claude Code và từ Meta thường bằng tiếng Anh, nên hãy đưa qua `said()` trong `factory/labels.py` trước khi hiện. Mã lưu trong file, như `development`, được đổi thành lời bằng `label()`.
- **Chỉ dùng thư viện có sẵn của Python.** Chủ chỉ cài Python và Claude Code. Node chỉ cần khi dựng lại giao diện.

Trước khi sửa chốt kiểm soát gửi (`factory/send_gate.py`), phần duyệt, công tắc dừng gửi, hook hoặc quyền trong `.claude/settings.json`, hãy đọc `docs/safety-model.md`. Mỗi thay đổi ở các phần đó cần có kiểm thử đi kèm, và tài liệu ấy phải được sửa theo.

## Phần nào nằm ở đâu

| Phần | File |
|---|---|
| Các lệnh | `factory/cli.py` đọc lệnh, phần lớn được chuyển qua `factory/app.py` |
| Cài đặt lần đầu | `factory/guide.py`, `factory/setup.py`, `factory/init.py`, `factory/doctor.py` |
| Trang Sổ việc | `factory/dashboard.py` là máy chủ, `factory/web/app.js` là giao diện, `factory/dialogs.py` mở hộp thoại của Windows |
| Trò chuyện với Claude Code | `factory/talk.py`, `factory/account.py`, `factory/attachments.py` |
| Công việc chủ giao | `factory/tasks.py` |
| Tự kiểm tra thư và mẫu của chủ cho thư và bài đăng | `factory/mail_watch.py`, `factory/mail_templates.py` |
| Hiểu biết về chủ | `factory/learning.py`, `factory/folders.py`, `factory/documents.py`, `factory/language.py` |
| Thao tác trong dịch vụ thật | `factory/outward.py` là hook hỏi chủ, `factory/connections.py` lo việc kết nối |
| Câu trả lời tự động của chủ | `factory/replies.py`, `factory/reply_edits.py`, `factory/routine.py` |
| Đơn hàng và hóa đơn | `factory/tables.py` đọc và ghi bảng, `factory/invoices.py` đọc và tính lại hóa đơn, `factory/orders.py` đọc đơn và ghép với hóa đơn, `factory/accounting.py` viết kết quả. Mức thuế và ngưỡng tiền mặt nằm ở đầu `factory/invoices.py`, kèm ngày tra |
| Chi phí và giấy tờ kèm theo | `factory/expenses.py` ghi khoản chi, giữ bản sao giấy tờ và cho biết còn thiếu gì; `factory/forms.py` soạn file Word để in ra ký. Giấy tờ của từng loại nằm trong `jobs/chi-phi/`, và bản chủ đã duyệt trong `knowledge/jobs/chi-phi/` được dùng thay |
| Khách hàng | `factory/customers.py` ghi khách, những lần trao đổi, mẫu đã gửi và ngày hẹn, rồi đếm ngày để biết ai cần để ý. Các mốc ngày nằm ở đầu file. Trang **Khách hàng** và trang **Chi phí** nằm trong `factory/web/app.js`. `factory/messages.py` giữ những tin nhắn Trợ lý soạn cho đến khi chủ gửi hoặc bỏ; gợi ý cho từng trường hợp nằm trong `jobs/tin-nhan/` |
| Mỗi loại việc cần chuẩn bị gì | `jobs/` là danh sách dùng chung, theo mẫu trong `jobs/README.md`; `factory/prepare.py` đọc và kiểm tra. Danh sách của chủ nằm trong `knowledge/jobs/`. Chỉ ghi điều cần có, đừng biến thành quy trình bắt buộc |
| Page Facebook | `factory/meta.py` gọi Meta, `factory/page.py` lo kết nối, `factory/vault.py` giữ khóa, `factory/page_inbox.py` đọc tin, `factory/page_desk.py` là phần chủ xem và quyết định, `factory/page_send.py` là nơi duy nhất gửi lên Facebook |
| Tin dán tay để thử (gửi giả lập) | `factory/facebook.py` |
| Kiểm tra, duyệt và gửi | `factory/gates.py`, `factory/approval_queue.py`, `factory/owner_terminal.py`, `factory/send_gate.py`, `factory/promote.py` |
| Biểu tượng và tự mở cùng Windows | `factory/assistant.py`, `factory/shortcut.py` |
| Chỉ dẫn cho Trợ lý | `CLAUDE.md`, `.claude/skills/` và `.claude/settings.json` |

Dữ liệu của chủ nằm trong `state/`, `knowledge/`, `learning/`, `tasks/`, `expenses/`, `customers/`, `inbox/`, `queue/`, `logs/` và `reports/`. Git bỏ qua những dữ liệu này.

## Chạy kiểm thử

```sh
python3 -m unittest
```

Hãy chạy toàn bộ kiểm thử trước mỗi lần commit. Trên Windows, lệnh có thể là `python`.

Không đặt `PYTHONUTF8`. Máy của chủ không có biến này, nên nếu bạn đặt, các lỗi hiển thị tiếng Việt trên Windows sẽ bị che mất.

## Thử Sổ việc mà không dùng Claude thật

`tests/fake_claude.py` đóng vai Claude Code: không tốn hạn mức và không gửi gì ra ngoài. Đoạn dưới đây tạo một thư mục tạm, mở Sổ việc với Claude giả và in địa chỉ trang, thay vì mở trình duyệt của chủ. Hãy chạy cả đoạn trong một lần, từ thư mục gốc của mã nguồn. Trên Windows, dùng Git Bash.

```sh
THU="$(mktemp -d)" && mkdir "$THU/bin"
printf '@python "%%FAKE_CLAUDE%%" %%*\r\n' > "$THU/bin/claude.cmd"
printf '#!/bin/sh\nexec python3 "$FAKE_CLAUDE" "$@"\n' > "$THU/bin/claude" && chmod +x "$THU/bin/claude"
export PATH="$THU/bin:$PATH" FAKE_CLAUDE="$PWD/tests/fake_claude.py"
export BROWSER="python3 -c \"print(__import__('sys').argv[1])\" %s"
command -v claude | grep -q "$THU" || { echo "Chưa dùng Claude giả, đừng chạy tiếp"; return 2>/dev/null || exit 1; }
python3 -m factory --root "$THU/data" init
python3 -m factory --root "$THU/data" assistant
sleep 1; tail -1 "$THU/data/logs/dashboard.log"; echo "$THU"
```

- Địa chỉ in ra chỉ dùng được một lần, trong vòng một phút. Muốn có địa chỉ mới, hãy chạy lại lệnh `assistant` rồi xem dòng cuối của `dashboard.log`.
- Claude giả làm theo chữ viết hoa trong tin nhắn. Chẳng hạn, `GỬI` khiến nó xin gửi một lá thư, còn `HỎI` khiến nó hỏi lại bạn. Các từ còn lại nằm trong `tests/fake_claude.py`.
- Thư mục mới luôn chặn gửi. Muốn thử nút **Đồng ý**, hãy ghi `off` vào `state/kill_switch` của thư mục tạm.
- Tin nhắn bắt đầu bằng `KIỂM TRA THƯ` là lần kiểm tra thư, với hai lá thư giả. Nút **Kiểm tra thư ngay** gửi đúng tin này.
- Luôn kiểm tra rằng Claude giả được tìm thấy trước khi mở trang. Nếu không, trang dùng Claude thật và đọc Gmail thật của chủ. Trong Git Bash, đường dẫn thêm vào `PATH` phải có dạng `/c/…`, không phải `C:/…`.
- Thử xong, hãy chạy `python3 -m factory --root <thư mục tạm>/data assistant --stop`.

### Thử trang Facebook mà không cần Page thật

`tests/fake_facebook.py` đóng vai Facebook. Chạy bốn dòng đầu của đoạn ở trên, kể cả dòng kiểm tra Claude giả, rồi chạy:

```sh
python3 tests/fake_facebook.py "$THU/data"
```

- Chương trình in ra địa chỉ của Sổ việc. Ở trang **Facebook**, dùng khóa `user-key` để kết nối.
- Gõ `Mai: Shop có giao hàng không?` để đóng vai một khách nhắn tin. Thêm `#` ở đầu để đóng vai một khách bình luận.
- Hộp xác nhận của Windows không hiện ra, và luôn được coi là đồng ý. Hộp thật có kiểm thử riêng.
- Chỉ `send_gate.py` được gọi `page_send.publish()`. Đừng gọi Meta để gửi ở bất kỳ nơi nào khác.

Một số nút vẫn tác động lên cả máy, dù bạn đang ở thư mục tạm. Hãy mở hộp xác nhận để xem rồi bấm **Thôi**, trừ khi chủ đã đồng ý cho thử thật:

- Đặt biểu tượng và tự mở cùng Windows, kể cả qua lệnh `--icon` và `--startup`.
- Kết nối dịch vụ.

Nếu thay đổi có liên quan đến cách Claude Code hoạt động, hãy thử thêm một lần với Claude thật, vẫn trong thư mục tạm và với một việc vô hại. Không gửi thư thật khi chủ chưa đồng ý.

## Sửa giao diện

- **Mỗi nút lưu, xóa hay đổi thiết lập phải hỏi lại trước.** Trong `factory/web/app.js`, hãy gọi `sure()` và cho chủ xem nội dung sẽ lưu. Khi sửa một nội dung đã có, cho xem cả bản cũ lẫn bản mới.
- `act()` làm ngay mà không hỏi, nên chỉ dùng để trò chuyện, giao việc, đánh dấu xong và xem. `call()` chỉ dùng để tải dữ liệu và xử lý tài liệu gửi kèm.
- Nếu một thao tác mới thật sự không cần hỏi, hãy hỏi ý chủ rồi mới thêm nó vào danh sách trong `tests/test_dashboard.py`. Đừng nới danh sách chỉ để kiểm thử chạy qua.
- Chủ chỉ đồng ý với yêu cầu của Trợ lý được trong hộp xác nhận. Đóng hộp không bao giờ có nghĩa là đồng ý.
- Nếu có dùng thêm lớp Tailwind hoặc biểu tượng, hãy dựng lại giao diện theo phần **Sửa giao diện Sổ việc** trong `README.md`.
- Xem thử ở cả cỡ màn hình máy tính và điện thoại.

## Cách viết

- Mọi chữ chủ đọc được đều viết bằng tiếng Việt tự nhiên, câu đầy đủ, dễ hiểu với người không biết lập trình. Đừng dịch từng chữ từ tiếng Anh, và đừng viết cụt lủn.
- Gọi chương trình là **Trợ lý** và trang làm việc là **Sổ việc**.
- Thông báo lỗi nói rõ chuyện gì đã xảy ra và chủ cần làm gì tiếp theo.
- Tên hàm, chú thích trong mã nguồn, commit và pull request viết bằng tiếng Anh.
- Khi hướng dẫn gõ lệnh trên Windows, viết đủ `.\` ở đầu, ví dụ `.\setup.cmd`. PowerShell không chạy lệnh nếu thiếu phần này.

## Commit và pull request

1. Tạo nhánh mới từ `main` mới nhất, đặt tên theo loại việc: `feat/`, `fix/` hoặc `docs/`.
2. Sửa tài liệu cùng lúc với chương trình, nếu cách dùng hoặc cách bảo vệ có thay đổi.
3. Chạy toàn bộ kiểm thử, rồi mở pull request vào `main`.
4. Trong pull request, ghi rõ đã thử những gì, trên hệ điều hành nào, và những gì chưa thử.
5. Nếu kiểm thử trên GitHub báo lỗi, hãy mở ra xem lý do. Đôi khi chúng chưa hề chạy.
6. Chỉ merge khi chủ yêu cầu.
