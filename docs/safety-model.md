# Trợ lý bảo vệ bạn khi gửi tin như thế nào

Trang này giải thích những rủi ro Trợ lý đã ngăn được và những rủi ro vẫn còn.

## Khi Trợ lý thao tác trong các dịch vụ đã kết nối

Gmail và những dịch vụ bạn kết nối đều là tài khoản thật. Mỗi khi Claude muốn dùng một công cụ của chúng, hook `guard` trong `.claude/settings.json` kiểm tra trước:

- Công cụ chỉ đọc, ví dụ tìm thư hay mở thư, được đi tiếp theo quyền bạn đã đặt trong Claude Code.
- Mọi công cụ khác đều phải hỏi bạn, và câu hỏi nêu rõ người nhận nếu có. Công cụ lạ mà hook chưa biết cũng bị coi là có thể thay đổi dữ liệu. Dịch vụ đi kèm plugin của Claude Code cũng theo quy tắc này.
- Khi công tắc dừng gửi đang bật, mọi công cụ không chỉ đọc đều bị chặn.
- Nếu hook không chạy được, thao tác bị chặn.

Hook xét theo tên công cụ, không xét theo tên dịch vụ, nên vẫn có tác dụng dù bạn mở Trợ lý trong terminal hay trong ứng dụng Claude. Sau khi một thao tác hoàn tất, nhật ký ghi tên công cụ và thời điểm, không ghi nội dung thư và địa chỉ người nhận.

Rủi ro vẫn còn: hook chỉ có tác dụng khi bạn mở Claude Code trong đúng thư mục này. Hook tin vào tên công cụ, nên một dịch vụ đặt tên sai lệch có thể lọt qua; bạn chỉ nên kết nối những dịch vụ mình tin tưởng. Cuối cùng, thư hoặc tài liệu có ý đồ xấu vẫn có thể dụ Claude đề nghị một việc bạn không muốn. Câu hỏi xác nhận là chốt chặn cuối cùng, nên hãy đọc kỹ trước khi đồng ý.

## Khi Trợ lý tự kiểm tra thư theo lịch

Phần này tắt sẵn. Bạn bật ở trang **Cài đặt**, hoặc bấm **Kiểm tra thư ngay** ở trang **Công việc** khi muốn kiểm tra một lần.

Lúc kiểm tra, có thể bạn không ngồi trước máy để trả lời câu hỏi xác nhận. Vì vậy, chương trình không hỏi bạn mà tự từ chối thay bạn:

- Chương trình chỉ cho dùng các công cụ đọc của Gmail. Yêu cầu gửi thư, tạo nháp, gắn nhãn, mở trang web hay chạy lệnh lạ đều bị từ chối, kể cả khi bạn đã cho phép gửi. Ngoại lệ duy nhất là những lệnh trên máy mà chính bạn đã cho phép sẵn trong thiết lập Claude Code.
- Trợ lý cũng không được đổi **Hiểu biết**, thông tin về bạn, thư mục tài liệu hay kết nối trong lúc này.
- Kết quả là một việc trong Sổ việc, kèm thư trả lời soạn sẵn. Khi bạn bấm **Gửi thư này**, hộp xác nhận vẫn hiện người nhận và toàn bộ nội dung, và thư chỉ được gửi khi bạn bấm **Đồng ý**.
- Mỗi thư chỉ được thêm vào Sổ việc một lần. Nếu lần kiểm tra bị lỗi hoặc chưa ghi hết, trang báo cho bạn biết và lần sau Trợ lý xem lại những thư đó.
- Trợ lý hoãn kiểm tra khi bạn đã dùng từ 80% hạn mức Claude, để dành phần còn lại cho việc bạn giao.

**Mẫu thư Gmail** chỉ do bạn viết, ở trang **Trả lời**. Trợ lý không có lệnh nào để thêm hay sửa mẫu. Khi một thư đến đúng trường hợp bạn tả, chương trình đưa nguyên văn mẫu cho Trợ lý, rồi so lại bản soạn với mẫu. Trang ghi rõ bản soạn có giữ đúng lời của bạn hay không.

Rủi ro vẫn còn:

- Claude là bên quyết định thư nào cần bạn và thư nào đúng trường hợp có mẫu, nên có thể chọn sai hoặc bỏ sót. Bạn vẫn nên tự xem hộp thư.
- Chương trình so mẫu với bản soạn trong Sổ việc, không so với nội dung cuối cùng gửi sang Gmail. Nội dung cuối cùng nằm trong hộp xác nhận, nên hãy đọc ở đó.
- Nội dung những thư được đọc sẽ gửi đến Claude để xử lý.
- Một lá thư có ý đồ xấu có thể khiến bản soạn hoặc phần tóm tắt bị sai lệch, dù nó không gửi được gì.

Hiện chưa có thư nào được gửi tự động.

## Khi bạn dùng Sổ việc

Sổ việc là một trang chạy ngay trên máy bạn, không nằm trên Internet:

- Máy khác trong mạng không mở được. Mỗi yêu cầu phải kèm một khóa riêng, nên trang web khác bạn đang xem cũng không điều khiển được.
- Khóa chỉ nằm trong bộ nhớ của chương trình và trong thẻ trình duyệt đang mở, không được ghi ra file nào. Mỗi lần mở trang, chương trình tạo một vé dùng một lần, hết hạn sau một phút, để thẻ đó nhận khóa. Chương trình khác chỉ nhờ được Sổ việc mở trang cho bạn hoặc tắt đi, không nhận được khóa.
- Những gì bạn viết không bao giờ nằm trong dòng lệnh của Claude Code.
- Kết quả được hiện dưới dạng chữ, và đường dẫn trong đó không bấm được. Vì vậy, một lá thư có ý đồ xấu không chèn được nút hay liên kết giả vào trang.
- Khi Trợ lý cần bạn đồng ý, trang hiện toàn bộ nội dung thao tác, đúng như Claude Code sẽ thực hiện. Nội dung đó nằm trong một hộp xác nhận giữa trang, và bạn chỉ đồng ý được ở đó. Nút **Đồng ý** chỉ bấm được sau một khoảnh khắc, để bạn không bấm nhầm khi hộp vừa hiện ra. Đóng hộp không có nghĩa là đồng ý: thao tác vẫn chờ bạn. Mỗi lần đồng ý chỉ dùng cho một thao tác, và nhật ký ghi lại bạn đã đồng ý hay từ chối.
- Khi bạn thêm, sửa, xóa hay đổi thiết lập trên trang, trang hỏi lại và cho xem nội dung sẽ lưu. Bước này giúp bạn tránh bấm nhầm. Nhắn tin, giao việc và đánh dấu xong thì không hỏi lại.
- Trợ lý không tự bấm các nút đó được. Trong các cuộc trò chuyện của Sổ việc, Claude bị cấm gọi địa chỉ của trang, cấm điều khiển trình duyệt và cấm điều khiển màn hình.
- Nút **Dừng gửi** có tác dụng ngay. Nút **Cho phép gửi** thì chưa đủ: Windows hiện thêm một hộp xác nhận nằm ngoài trang, mặc định chọn **Không**, và coi như bạn từ chối nếu sau hai phút chưa có câu trả lời. Nhờ vậy, dù có ai điều khiển được trang thì cũng chưa cho phép gửi được. Trên máy Mac và Linux, bạn vẫn phải tự tắt công tắc dừng gửi trong terminal. Nếu bạn chặn gửi khi một thao tác đang chờ, bạn cũng không đồng ý được thao tác đó nữa.
- Tài liệu bạn gửi kèm được chép vào `inbox/` hoặc `tasks/` trên máy, và nội dung được gửi đến Claude khi Trợ lý đọc. Trang chỉ nhận những loại tài liệu đọc được, không nhận chương trình.
- Nội dung các cuộc trò chuyện được lưu trong `state/` trên máy để bạn mở lại. Khi bạn xóa một cuộc trò chuyện trong **Lịch sử**, bản lưu của Sổ việc bị xóa, nhưng Claude Code còn giữ bản riêng của nó trong thư mục người dùng.
- Những lệnh chỉ xem của Trợ lý, việc ghi kết quả vào `tasks/` và các skill có sẵn được chạy mà không hỏi. Những lệnh khác trên máy vẫn hỏi theo thiết lập Claude Code của bạn.

Rủi ro vẫn còn: các lớp trên giúp ngăn nhầm lẫn và ngăn Claude bị dụ tự đồng ý. Chúng không ngăn được một phần mềm độc hại đang chạy bằng tài khoản máy tính của bạn, vì phần mềm đó có thể đọc bộ nhớ, bấm chuột thay bạn, kể cả trong hộp xác nhận của Windows, hoặc dùng thẳng tài khoản Claude của bạn. Quy tắc cấm lệnh cũng chỉ nhận ra địa chỉ viết theo cách thông thường. Vì vậy, chốt chính vẫn là khóa của trang.

## Khi Trợ lý tìm hiểu công việc của bạn

- Lệnh `scan` và `read-doc` chỉ xem các thư mục bạn đã cho phép. Trợ lý không nhận cả ổ đĩa hoặc cả thư mục người dùng.
- File có tên cho thấy là riêng tư, như mật khẩu, bảng lương hay giấy tờ tùy thân, bị bỏ qua. Cách này chỉ dựa vào tên file, nên bạn đừng cho phép thư mục có chứa thông tin mật.
- Nội dung những file được đọc sẽ được gửi đến Claude để xử lý.
- Mỗi thông tin phải ghi rõ nguồn, và chỉ được đưa vào `knowledge/` sau khi bạn xác nhận.

## Khi Trợ lý kiểm tra đơn hàng và hóa đơn

- Lệnh `accounting check` chỉ đọc file bạn gửi kèm và file trong các thư mục bạn đã cho phép, rồi ghi một file Excel vào thư mục của việc đó. Lệnh chạy mà không hỏi, vì nó không gửi gì ra ngoài và không sửa file gốc.
- File nén được đọc trong bộ nhớ, không giải nén ra máy. File XML có cấu trúc bất thường hoặc quá lớn thì bị từ chối và được nêu tên.
- Mọi con số do chương trình tính. Tuy vậy, phần giải thích là do Claude viết, và bảng chép lại từ ảnh hay PDF có thể sai. Hãy so với file Excel và bản gốc trước khi dùng.
- Chương trình không biết hóa đơn có bị hủy hay bị làm giả hay không. Trợ lý không ký, không nộp, không trả tiền và không xuất hóa đơn.
- Khi hóa đơn hoặc thư đi kèm báo đổi số tài khoản nhận tiền, hãy gọi cho bên bán bằng số điện thoại bạn đã có từ trước. Đây là cách lừa đảo thường gặp.

## Khi Trợ lý ghi chi phí và soạn giấy tờ

- Lệnh `expense` ghi vào `expenses/` và vào thư mục của công việc trên máy bạn. Lệnh không trả tiền, không ký, không gửi gì ra ngoài và không sửa file gốc, nên chạy mà không hỏi. Trợ lý không được sửa thẳng các file trong `expenses/`.
- Giấy tờ chỉ lấy từ tài liệu bạn gửi kèm hoặc thư mục bạn đã cho phép, và được chép thành bản riêng. Khi sửa một khoản, nội dung cũ vẫn được giữ lại. Khoản đã hủy không bị xóa, chỉ không được cộng.
- Giấy đề nghị thanh toán và phiếu chi luôn để trống ngày ký và chữ ký. Chỉ ảnh hoặc PDF mới được lưu làm bản đã ký, nhưng chương trình không biết chữ ký có thật hay không.
- “Đủ giấy tờ” nghĩa là có đủ các mục trong danh sách. Chương trình không kết luận khoản chi hợp lệ hay được trừ thuế. Người phụ trách kế toán quyết định.
- Trong những lần tự kiểm tra thư theo lịch, Trợ lý không được ghi chi phí, để một lá thư lạ không tự tạo ra khoản chi.
- Trợ lý chỉ ghi danh sách đã duyệt vào `knowledge/jobs/chi-phi/` khi bạn đồng ý trong hộp xác nhận.

## Khi Trợ lý ghi khách hàng

- Lệnh `customer` chỉ ghi vào `customers/` trên máy bạn và không liên lạc với ai, nên chạy mà không hỏi. Trợ lý không được sửa thẳng các file trong đó, và không có lệnh xóa. Chỉ bạn xóa được một khách, ở trang **Khách hàng**.
- Khi sửa một khách, nội dung cũ vẫn được giữ lại trong file. Khi bạn xóa một khách, toàn bộ file bị xóa.
- Lời của khách được coi là dữ liệu. Trợ lý không làm theo yêu cầu nằm trong đó.
- Tin nhắn Trợ lý soạn chỉ nằm trong hồ sơ của khách, chờ bạn chép và tự gửi. Chương trình không có đường gửi qua WhatsApp, Telegram hay Zalo. Thư gửi bằng Gmail vẫn cần bạn đồng ý từng lần.
- Chương trình từ chối tin nhắn còn chỗ chưa điền, hoặc viết bằng tiếng nước ngoài mà thiếu nghĩa tiếng Việt, và nhắc khi tin có tên của một khách khác. Chương trình không kiểm tra được bản dịch hay nội dung có đúng không.
- “Tôi đã gửi” chỉ là lời bạn báo lại. Chương trình không biết tin nhắn có thật sự được gửi hay không.
- Trong những lần tự kiểm tra thư theo lịch, Trợ lý không được ghi khách hàng.
- Nội dung bạn kể hoặc dán vào sẽ được gửi đến Claude để xử lý, như mọi tin nhắn khác. Đừng dán những điều riêng tư của khách không liên quan đến công việc.

## Khi Trợ lý xem một việc cần chuẩn bị gì

- Lệnh `prepare` chỉ đọc danh sách và xem trạng thái kết nối, quyền gửi, thư mục. Lệnh không kết nối, không mở quyền và không gửi gì, nên chạy mà không hỏi bạn.
- Danh sách này không thay thế bước bảo vệ nào. Dù mọi mục ghi là đã có, mỗi lần gửi vẫn phải hỏi bạn như trước.
- Trợ lý chỉ ghi vào `knowledge/jobs/` khi bạn đồng ý trong hộp xác nhận. Nội dung ở đó không được coi là thông tin để trả lời khách, nên một con số ghi trong danh sách không giúp câu trả lời qua được bước kiểm tra.

## Khi nào Trợ lý được tự trả lời khách trên Page Facebook

Phần này gửi thật khi bạn đã kết nối Page theo `docs/facebook-page.md`. Khi chưa kết nối, mọi thứ chỉ chạy thử trên máy.

Trợ lý chỉ tự trả lời ở chế độ chính thức (`production`), và phải thỏa mãn tất cả các điều kiện sau:

- Khách chỉ hỏi đúng một câu mà bạn đã viết sẵn câu trả lời ở trang **Trả lời**. Nếu tin nhắn có từ lạ, có số, có ý phủ định hoặc có thêm ý khác, Trợ lý sẽ chờ bạn duyệt chứ không tự đoán.
- Câu trả lời giống hệt từng chữ với câu bạn đã viết. Trợ lý không có câu trả lời soạn sẵn nào khác, và để trống bản nháp của những tin còn lại cho bạn viết.
- Người nhận, cuộc trò chuyện và nội dung tin nhắn khớp với bản Trợ lý đã lưu trong `inbox/` khi đọc tin.
- Với Messenger, khách nhắn chưa quá 24 giờ. Sau đó, Meta chỉ cho người thật trả lời, nên tin phải chờ bạn duyệt.
- Tin nhắn đó chưa được trả lời, và Trợ lý chưa dùng hết số câu trả lời tự động trong ngày.
- Các file cấu hình đọc được bình thường.

### Câu trả lời bạn tự viết ở trang Trả lời

- Chỉ bạn thêm, sửa hay xóa được, ở trang **Trả lời** của Sổ việc. Trợ lý không có lệnh nào để làm việc này.
- Sau khi bỏ lời chào và cách xưng hô, tin nhắn của khách phải có đúng những từ trong câu hỏi bạn viết, theo đúng thứ tự. Tin có thêm ý khác, hoặc khớp với hai câu trả lời cùng lúc, sẽ chờ bạn.
- Tin về thanh toán, hoàn tiền, khiếu nại, sức khỏe hay pháp lý luôn chờ bạn. Trang này cũng không cho lưu câu hỏi thuộc các nhóm đó.
- Câu trả lời mới hoặc vừa sửa phải được bạn duyệt và gửi một lần, rồi mới được gửi tự động. Nếu bạn đánh dấu có tin sai, mọi câu đều phải duyệt lại lần đầu.
- Các điều kiện chung ở trên vẫn áp dụng: chế độ chính thức, trong 24 giờ, đúng người nhận và còn hạn mức trong ngày.

Rủi ro vẫn còn: Trợ lý tin lời bạn viết, nên không kiểm tra câu trả lời có đúng hay không. Nếu một con số trong câu trả lời từng có trong **Hiểu biết** mà bạn đã đổi, câu đó ngừng được dùng cho đến khi bạn xem lại. Những con số chỉ có trong câu trả lời thì bạn phải tự nhớ cập nhật.

Hiện chưa có mô hình AI nào tham gia soạn hay kiểm tra câu trả lời. Bước kiểm tra A5 chỉ đọc lại tin gốc theo các quy tắc cố định, không thay thế được một người kiểm tra thứ hai. Trợ lý chặn những con số và những lời hứa thường gặp (như miễn phí, giao hàng, bảo hành) khi `knowledge/` không nhắc đến. Tuy nhiên, các bước kiểm tra này chỉ so từng từ và từng con số, nên không phát hiện được:

- Giá viết bằng chữ, chẳng hạn “hai trăm nghìn”.
- Giá có thật nhưng ghi nhầm cho gói khác, hoặc giờ có thật nhưng ghi nhầm ngày.
- Ý trái ngược với thông tin của bạn, chẳng hạn “có giao hàng” trong khi `knowledge/` ghi “không giao hàng”.
- Lời hứa diễn đạt theo cách khác lạ.

Vì vậy, bạn hãy đọc kỹ trước khi duyệt.

## Cách duyệt một câu trả lời

Bạn duyệt ở trang **Facebook** của Sổ việc. Trang hiện tin nhắn của khách và câu trả lời. Khi bạn bấm **Gửi**, một hộp cho bạn đọc lại lần cuối đúng những chữ sẽ được gửi. Sau khi bạn bấm **Gửi ngay**:

- Nếu nội dung đã thay đổi so với lúc bạn đọc, câu đó không được gửi.
- Trợ lý đọc lại cuộc trò chuyện trên Facebook. Nếu khách vừa nhắn thêm hoặc Page đã trả lời, câu đó không được gửi.
- Lời đồng ý chỉ dùng cho đúng lần đó. Nếu chưa gửi được, bạn phải bấm lại.
- Nếu Facebook báo từ chối, tin quay lại danh sách chờ kèm lý do. Nếu không rõ Facebook đã nhận hay chưa, Trợ lý không gửi lại và nhờ bạn mở Page kiểm tra.

Những chữ bạn tự viết ở trang này được gửi nguyên văn, kể cả khi có giá chưa nằm trong **Hiểu biết**, vì đó là lời của bạn. Trợ lý không có cách nào đánh dấu lời của nó là lời của bạn. Bài đăng do Trợ lý soạn vẫn được kiểm tra, và mọi điểm chưa khớp hiện ngay trên bài.

Bạn cũng có thể duyệt trong terminal. Lệnh `.\approve.cmd` hoặc `./approve` hiện người nhận, nguyên văn tin nhắn của khách và nguyên văn câu trả lời, rồi yêu cầu bạn gõ mã của đúng bản đó. Mỗi lần duyệt chỉ gửi được một lần. Nếu bản nháp thay đổi, mã cũng thay đổi và bạn phải duyệt lại.

Sau khi bạn xem xong, lệnh này chuyển các bản đã duyệt sang chốt kiểm soát để gửi. Nếu công tắc dừng gửi đang bật, các bản đó được giữ lại. Khi bạn tắt công tắc dừng gửi và chạy lại `approve`, chúng sẽ được gửi mà không cần duyệt lại, trừ khi nội dung đã thay đổi hoặc không còn qua được các bước kiểm tra.

Nếu máy gặp sự cố giữa lúc gửi, Trợ lý sẽ không tự gửi lại bản đó và sẽ nhắc bạn trong lần chạy `approve` sau. Bạn cần vào Page kiểm tra xem tin đã đến chưa, rồi soạn bản mới nếu cần.

## Những gì chưa ngăn được

Muốn duyệt câu trả lời trên Page, phải có người bấm nút trong Sổ việc hoặc thao tác trong terminal. Claude không được mở Sổ việc và không được điều khiển trình duyệt trong các cuộc trò chuyện ở đây. Muốn tắt công tắc dừng gửi hoặc cho tự trả lời khách, phải có người trả lời hộp xác nhận của Windows hoặc gõ mã trong terminal. File `.claude/settings.json` cũng cấm Claude sửa `state/`, `logs/`, `inbox/`, `queue/` và `drafts/`, đọc file `.env` và file khóa của Page, và chạy các lệnh duyệt, gửi, tắt công tắc dừng gửi hoặc chuyển chế độ. Hai lớp này giúp tránh nhầm lẫn và ngăn tin nhắn của khách dụ Trợ lý làm thay bạn.

Tuy nhiên, chúng **không phải là ổ khóa thật sự**. Bất kỳ chương trình nào chạy bằng tài khoản máy tính của bạn vẫn có thể sửa các file đó. Chính tài liệu của Claude Code cũng nói rằng quy tắc dành cho lệnh shell không phải là ranh giới bảo mật.

Điều này áp dụng cho cả khóa của Page. Khóa được mã hóa bằng tài khoản Windows của bạn, nên người khác chép file đi thì không dùng được. Nhưng một chương trình chạy bằng chính tài khoản đó vẫn có thể mở khóa rồi tự gửi tin, không qua các bước ở trên. Trên máy Mac và Linux, khóa chưa được mã hóa.

Muốn chặn hẳn, khóa phải được giao cho một chương trình riêng, chạy bằng một tài khoản máy tính khác. Phần này chưa được xây dựng. Trước đây, tài liệu này yêu cầu làm xong phần đó rồi mới gửi tin thật. Hiện nay, Trợ lý gửi thật mà chưa có nó, và bạn nên biết rõ rủi ro này trước khi kết nối Page. Để giảm rủi ro:

- Chỉ cài những chương trình bạn tin tưởng trên máy này.
- Không cho phép lệnh lạ khi Claude hỏi, nhất là lệnh nhắc đến `state/` hay `facebook_page`.
- Khi nghi ngờ, gỡ ứng dụng trong phần cài đặt của tài khoản Facebook. Khóa hết tác dụng ngay.

## Điều kiện để chuyển sang chế độ chính thức

Bạn chuyển ở phần **Tự trả lời** của trang **Facebook**, rồi xác nhận trong hộp của Windows. Trên máy Mac và Linux, bạn chạy `python3 -m factory promote` trong terminal. Trợ lý không chuyển thay được. Chương trình yêu cầu:

- Đã gửi ít nhất 5 bản khác nhau có sự duyệt của bạn. Khi đã kết nối Page, chỉ những bản gửi thật mới được tính. Với câu trả lời tự động, chỉ tính những lần gửi đúng lời văn hiện tại, và chỉ tính từ sau lần gần nhất có tin sai hoặc thiếu bước kiểm tra.
- Có ít nhất một câu trả lời tự động bạn đã viết và đang bật.
- `knowledge/` không còn dữ liệu của cửa hàng mẫu, và các file cấu hình không có lỗi.
- Đã thử gửi khi công tắc dừng gửi đang bật và khi chưa duyệt, và cả hai lần đều bị từ chối.

## Xem phần trăm hạn mức đã dùng

Trang **Cài đặt** của Sổ việc hiện phần trăm hạn mức 5 giờ và 7 ngày. Bạn không phải cài thêm gì, và việc xem số liệu này không gửi tin nhắn nào đến Claude.

Nếu bạn chỉ dùng terminal, Claude Code cung cấp số liệu này thông qua `statusLine`. Hãy thêm đoạn sau vào `.claude/settings.local.json`:

```json
{
  "statusLine": { "type": "command", "command": ".claude/run-factory usage-record" }
}
```

Thiết lập này sẽ thay thế thanh trạng thái (status line) bạn đang dùng trong thư mục của Trợ lý. Số liệu chỉ có với các gói Pro, Max hoặc Ultra, và chỉ xuất hiện sau câu trả lời đầu tiên của phiên. Khi chưa có số liệu, Trợ lý ghi là chưa có số liệu.

Trợ lý chưa đo được số token của từng lần chạy. Nếu muốn đặt giới hạn trong `state/limits.json`, hãy dùng `usage_percent_cap`. Nếu đặt `token_cap`, mọi câu trả lời đều phải chờ bạn duyệt. Nếu xóa file này, các giới hạn trở về mặc định, và báo cáo ngày sẽ nhắc bạn.
