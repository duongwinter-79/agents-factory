# agents-factory

Đây là Trợ lý AI chạy ngay trên máy tính của bạn, bằng Claude Code. Trợ lý không được làm sẵn cho riêng một ngành nào: khi cài đặt, nó tìm hiểu công việc của bạn rồi mới bắt đầu làm. Bạn không cần biết lập trình.

## Bắt đầu

Tải thư mục này về máy rồi chạy một lệnh. Trên Windows:

```powershell
.\setup.cmd
```

Trên macOS hoặc Linux:

```bash
./setup
```

Trợ lý sẽ dẫn bạn đi từng bước:

1. Kiểm tra máy, cài hoặc cập nhật Claude Code nếu bạn đồng ý, và mở trang đăng nhập nếu cần.
2. Hỏi tên và công việc của bạn.
3. Hỏi bạn cho xem những thư mục tài liệu nào. Trợ lý không đọc tài liệu ở ngoài các thư mục này.
4. Hỏi bạn có cho phép gửi thư và thay đổi dữ liệu thật hay không.
5. Hỏi bạn có muốn đặt biểu tượng Trợ lý ngoài màn hình và cho Trợ lý tự mở cùng Windows hay không.
6. Mở Trợ lý để kết nối Gmail và các dịch vụ khác, rồi tìm hiểu công việc của bạn bằng `/learn`.

Ở bước cuối, Trợ lý đọc những tài liệu bạn đồng ý cho đọc, tìm thêm trên Internet khi cần, hỏi bạn phần còn thiếu và làm thử vài việc. Sau đó, nó tóm tắt những gì đã hiểu, cho biết như vậy đã đủ chưa, và chỉ lưu lại khi bạn xác nhận.

Nếu dừng giữa chừng, bạn cứ mở lại Sổ việc và bấm **Mở hướng dẫn** ở trang **Cài đặt**. Trợ lý sẽ làm tiếp từ bước còn thiếu.

## Giao việc và xem kết quả trong Sổ việc

Bấm biểu tượng **Trợ lý** hoặc chạy `.\tro-ly.cmd` để mở **Sổ việc** trong trình duyệt. Đây là nơi bạn làm mọi việc với Trợ lý hằng ngày, không cần đến terminal.

- **Giao việc:** viết việc cần làm như khi nhờ một đồng nghiệp, thêm hạn nếu có, rồi bấm **Giao việc**. Mỗi việc chạy riêng, nên bạn giao được nhiều việc cùng lúc. Bấm **Để sau** nếu bạn chỉ muốn ghi lại.
- **Trò chuyện:** hỏi nhanh, bàn bạc, cài đặt hoặc cho Trợ lý biết thêm về công việc của bạn. Bạn thấy câu trả lời ngay khi Trợ lý đang viết, xem được từng bước nó làm, và bấm **Dừng** lúc nào cũng được. Việc cần kết quả để xem lại thì nên giao ở trang **Công việc**.
- **Cần bạn:** những việc đã có kết quả, có câu hỏi hoặc đang chờ bạn đồng ý sẽ nằm đầu danh sách. Màu đỏ là việc phải có bạn mới chạy tiếp, màu vàng là kết quả hoặc câu hỏi để bạn xem.
- **Xem và sửa:** kết quả hiện ngay trong trang. Nếu cần sửa, bạn nhắn thêm ở cuối trang và Trợ lý làm tiếp việc đó. Khi vừa ý, bấm **Đánh dấu xong**.
- **Kiểm tra thư:** bấm **Kiểm tra thư ngay** để Trợ lý xem thư mới trong Gmail, hoặc chọn lịch ở trang **Cài đặt** để nó tự xem. Thư nào cần bạn sẽ thành một việc có sẵn thư trả lời. Bạn đọc, sửa nếu cần, rồi bấm **Gửi thư này** và xác nhận.
- **Hôm nay:** ngay trên danh sách việc, bạn thấy hôm nay có bao nhiêu thư cần bạn, đã gửi bao nhiêu thư, bạn từ chối bao nhiêu lần và xong bao nhiêu việc.
- **Gửi kèm tài liệu:** bấm hình kẹp giấy, kéo tài liệu vào ô nhắn hoặc dán ảnh vừa chụp. Trợ lý đọc được Word, Excel, PowerPoint, PDF, ảnh, file văn bản và hóa đơn điện tử (XML hoặc ZIP), mỗi file tối đa 30 MB. Nếu tài liệu ở dạng cũ như `.doc` hay `.xls`, bạn hãy lưu lại thành `.docx` hay `.xlsx` trước.
- **Lịch sử:** ở trang **Trò chuyện**, bấm **Lịch sử** để mở lại một cuộc trò chuyện cũ và nhắn tiếp, hoặc để xóa.
- **Hiểu biết:** xem Trợ lý hiểu gì về công việc của bạn, và tự thêm, sửa hay xóa từng điều. Khi Trợ lý tìm hiểu được điều mới, bạn xem trước ở đây rồi mới lưu.
- **Trả lời:** viết sẵn, sửa, tắt hoặc xóa câu trả lời tự động cho những câu khách hay hỏi trên Page. Mỗi câu trả lời gắn với một hoặc nhiều cách hỏi, và bạn thử được một tin nhắn để xem Trợ lý chọn câu nào. Trợ lý gửi đúng từng chữ bạn viết, không tự viết câu nào. Cũng ở trang này, bạn viết **mẫu thư Gmail** cho từng trường hợp cụ thể. Trợ lý dùng nguyên văn mẫu để soạn, và vẫn hỏi bạn trước khi gửi.
- **Facebook:** đọc tin nhắn và bình luận khách gửi đến Page, trả lời, đăng bài và viết sẵn **mẫu bài đăng**. Mỗi lần gửi đều hỏi lại bạn. Khi bạn đã quen và đủ điều kiện, bạn có thể cho Trợ lý tự gửi những câu bạn đã viết ở trang **Trả lời**. Bài đăng thì luôn chờ bạn.
- **Kết nối:** xem những dịch vụ Trợ lý dùng được và kết nối thêm.
- **Nhật ký:** xem Trợ lý đã thay đổi gì trong các dịch vụ thật.
- **Cài đặt:** cho phép hoặc dừng gửi, chọn lịch tự kiểm tra thư, xem đã dùng bao nhiêu hạn mức Claude, chọn mô hình Claude, chọn thư mục tài liệu Trợ lý được đọc, đặt biểu tượng và cho tự mở cùng Windows.

Khi Trợ lý muốn gửi thư hoặc thay đổi dữ liệu, một hộp xác nhận hiện ra giữa trang với đủ người nhận, tiêu đề và toàn bộ nội dung. Hãy đọc kỹ rồi bấm **Đồng ý** hoặc **Từ chối**. Khi từ chối, bạn có thể viết điều cần sửa. Nếu chưa muốn quyết định, bạn bấm **Để sau**: Trợ lý vẫn chờ, và bạn mở lại hộp đó bằng nút **Xem và trả lời**. Mỗi lần đồng ý chỉ có tác dụng cho đúng một thao tác. Hộp này hiện khi bạn đang mở đúng công việc hoặc cuộc trò chuyện đó. Ở những trang khác, bạn thấy con số cạnh **Công việc** hoặc **Trò chuyện**.

Khi chính bạn thêm, sửa, xóa hay đổi thiết lập trong Sổ việc, trang cũng hỏi lại và cho xem nội dung sẽ lưu. Nhắn tin, giao việc và đánh dấu xong thì không cần hỏi lại.

Nếu bạn chưa cho phép gửi khi cài đặt, Trợ lý chỉ đọc và soạn. Muốn cho gửi thật, bạn bấm **Cho phép gửi** ở trang **Cài đặt**, rồi xác nhận lần nữa trong hộp của Windows. Muốn dừng, bạn bấm **Dừng gửi**, và mọi thao tác gửi bị chặn ngay. Trên máy Mac và Linux chưa có hộp xác nhận này, nên bạn cho phép gửi bằng lệnh `./kill-switch --off` trong terminal.

## Mở, dừng và cho tự khởi động

Trợ lý chạy nền trên máy, tách khỏi trang bạn đang xem. Bạn đóng Sổ việc thì việc vẫn chạy tiếp.

| Việc cần làm | Windows | macOS hoặc Linux |
|---|---|---|
| Mở Sổ việc | Bấm biểu tượng **Trợ lý**, hoặc `.\tro-ly.cmd` | `./tro-ly` |
| Mở thẳng trang Trò chuyện | `.\tro-ly.cmd --chat` | `./tro-ly --chat` |
| Xem Trợ lý có đang chạy không | `.\tro-ly.cmd --status` | `./tro-ly --status` |
| Dừng hẳn | `.\tro-ly.cmd --stop` | `./tro-ly --stop` |
| Đặt hoặc gỡ biểu tượng | `.\tro-ly.cmd --icon on` hoặc `off` | chưa có |
| Tự mở khi đăng nhập Windows, hoặc thôi | `.\tro-ly.cmd --startup on` hoặc `off` | chưa có |

- Nếu Trợ lý đang làm dở một việc, nó vẫn làm tiếp sau khi bạn đóng trang. Khi cần bạn đồng ý, nó dừng lại và chờ.
- Khi bạn tắt máy, Trợ lý cũng dừng. Lần sau mở lại, việc đang làm dở nằm trong nhóm **Cần bạn**, và bạn bấm **Làm tiếp**.
- Mỗi lần mở, Sổ việc dùng một khóa mới. Nếu một trang cũ báo **Hãy mở lại trang này bằng biểu tượng Trợ lý**, bạn cứ đóng trang đó và bấm biểu tượng.
- Khi bạn đổi hiểu biết, mô hình hay thư mục tài liệu, Trợ lý áp dụng từ tin nhắn tiếp theo.
- Nếu bạn quen dùng terminal, bạn vẫn có thể chạy `claude` trong thư mục này. Đó là một cuộc trò chuyện riêng, không hiện trong Sổ việc.
- Biểu tượng trỏ đến thư mục này. Nếu bạn chuyển thư mục đi chỗ khác, hãy chạy lại `.\tro-ly.cmd --icon on`, và cả `--startup on` nếu bạn đang dùng.

## Trợ lý đang làm được gì

Có hai nhóm quy trình. Nhóm đầu dùng được ngay khi cài xong và đăng nhập Claude Code. Nhóm sau cần bạn kết nối tài khoản của dịch vụ trước.

### Dùng được ngay, không cần kết nối dịch vụ nào

| Quy trình | Diễn ra thế nào | Phần của bạn |
|---|---|---|
| Cài đặt lần đầu | Trợ lý kiểm tra máy, hỏi vài câu rồi mở Sổ việc | Chạy `.\setup.cmd` hoặc `./setup` và trả lời |
| Tìm hiểu công việc | Trợ lý đọc tài liệu bạn cho phép, hỏi phần còn thiếu, rồi tóm tắt lại | Kiểm tra và xác nhận trước khi lưu |
| Học cách viết của bạn | Trợ lý rút ra giọng văn từ thư và tin nhắn cũ | Kiểm tra và xác nhận trước khi lưu |
| Giao việc | Bạn mô tả việc, kèm tài liệu nếu có. Trợ lý làm rồi đưa kết quả vào nhóm **Cần bạn** | Xem kết quả, nhắn thêm nếu cần sửa, rồi đánh dấu xong |
| Trò chuyện | Hỏi nhanh, gửi kèm tài liệu, mở lại cuộc trò chuyện cũ | Hỏi và đọc câu trả lời |
| Viết sẵn câu trả lời và mẫu | Bạn viết câu trả lời cho Page, mẫu thư Gmail và mẫu bài đăng | Tự viết. Trợ lý không viết thay |
| Phân tích quảng cáo từ file CSV | Trợ lý đọc file xuất từ Ads Manager và viết nhận xét | Để file vào thư mục `ads/` rồi gõ `/ads-csv` |
| Kiểm tra đơn hàng và hóa đơn | Trợ lý làm phần tính toán của kế toán: tính lại từng hóa đơn, so với đơn hàng, cộng tiền và thuế theo tháng, rồi ghi kết quả kèm một file Excel | Gửi hóa đơn (XML hoặc ZIP) và bảng đơn hàng, xem những chỗ cần hỏi lại. Ký, nộp thuế, trả tiền và xuất hóa đơn vẫn do người làm |
| Ghi chi phí và giữ giấy tờ | Trợ lý ghi từng khoản chi, lưu hóa đơn kèm theo, cho biết còn thiếu giấy tờ gì, soạn giấy đề nghị thanh toán và phiếu chi, rồi cộng theo tháng kèm một file Excel | Báo ngay khi vừa chi, gửi hóa đơn, ký giấy tờ và trả tiền |
| Theo dõi khách hàng | Trợ lý ghi khách là ai, thích gì, đã trao đổi gì, đã gửi mẫu nào, và cho biết ai đang chờ bạn | Kể lại hoặc dán đoạn trò chuyện, rồi chọn ngày liên lạc lại |
| Soạn tin nhắn cho khách | Trợ lý viết sẵn tin nhắn bằng ngôn ngữ của khách, kèm nghĩa tiếng Việt, dựa trên những gì đã trao đổi | Đọc, sửa, bấm **Chép** rồi tự gửi qua WhatsApp, Telegram hoặc Zalo. Email gửi được bằng Gmail sau khi bạn đồng ý |
| Báo cáo ngày và nhật ký | Trợ lý tổng hợp việc đã làm, việc đang chờ và mức sử dụng | Gõ `/daily-report`, hoặc mở trang **Nhật ký** |
| Dừng gửi | Mọi thao tác gửi và thay đổi trong các dịch vụ bị chặn ngay | Bấm **Dừng gửi** ở trang **Cài đặt** |

### Trợ lý kế toán làm những gì

Bạn không cần biết nghiệp vụ. Hãy cho biết mã số thuế công ty, rồi gửi kèm hóa đơn và bảng đơn hàng khi giao việc, hoặc cho phép Trợ lý đọc thư mục chứa chúng.

- **Tính lại hóa đơn:** số lượng nhân đơn giá, cộng các dòng, tiền thuế và tổng thanh toán.
- **Tìm điều bất thường:** mã số thuế gõ nhầm, hóa đơn trùng, hóa đơn đã bị thay thế, hóa đơn không phải của công ty, hoặc mua trả tiền mặt nhưng số tiền lớn.
- **So với đơn hàng:** hàng thừa, hàng thiếu, sai giá, đơn chưa có hóa đơn và hóa đơn chưa có đơn.
- **Cộng theo tháng:** tiền bán ra, mua vào, thuế bán ra và thuế mua vào. Đây là số ước tính, không dùng để nộp tờ khai.

Mọi con số do chương trình tính, không phải do AI ước lượng. Trợ lý không biết hóa đơn có bị hủy trên trang của cơ quan thuế hay không, và không quyết định khoản nào được khấu trừ. Phần đó, cùng với việc ký và nộp, cần kế toán chịu trách nhiệm hoặc chính bạn.

### Trợ lý lo giấy tờ chi phí ra sao

Mỗi khi chi tiền cho công ty, bạn chỉ cần nhắn một câu, ví dụ “Hôm nay đổ xăng 1.200.000đ, trả tiền mặt”, kèm hóa đơn nếu có. Trợ lý ghi lại, lưu bản sao của hóa đơn và cho biết còn thiếu gì. Trang **Chi phí** trong Sổ việc cho xem từng tháng: tổng tiền, chi vào việc gì và khoản nào còn thiếu giấy tờ.

- **Các loại có sẵn:** xăng dầu, phí cầu đường (VETC, ePass), sửa xe, thuê xe, văn phòng, tiếp khách, công tác, rút tiền mặt và chi phí khác.
- **Nhắc những điều dễ sai:** khoản tiền lớn trả bằng tiền mặt, hóa đơn không ghi tên công ty, số tiền không khớp, hoặc một hóa đơn dùng cho hai khoản.
- **Duyệt danh sách một lần:** danh sách giấy tờ có sẵn chỉ là gợi ý. Khi người phụ trách kế toán của bạn đã xem và sửa, Trợ lý lưu lại rồi cứ thế làm theo, và chỉ hỏi lại khi quy định thay đổi.
- **Phần của người:** ký, trả tiền, và quyết định khoản nào được tính vào chi phí được trừ. Trợ lý không ghi lùi ngày và không soạn giấy tờ cho khoản chi không có thật.

### Trợ lý theo dõi khách hàng ra sao

Sau khi nói chuyện với khách, bạn chỉ cần kể một câu, ví dụ “Chị Anna bên Đức vừa xin 2 gói mẫu qua WhatsApp”. Bạn cũng có thể dán đoạn trò chuyện hoặc gửi ảnh chụp màn hình.

- **Mỗi khách một trang**, mở từ mục **Khách hàng** trong Sổ việc: cách liên lạc, ngôn ngữ, điều cần nhớ, những lần trao đổi và những mẫu đã gửi.
- **Nhắc đúng lúc:** đến ngày hẹn, khách nhắn mà chưa thấy trả lời, mẫu gửi đã lâu mà chưa có tin, hoặc lâu chưa liên lạc.
- **Phần của bạn:** nhắn cho khách và quyết định có liên lạc hay không. Trợ lý không đọc được WhatsApp, Telegram hay Zalo, nên chỉ biết những gì bạn kể.

### Trợ lý soạn tin nhắn cho khách ra sao

Bạn nhờ khi cần, ví dụ “Soạn tin hỏi chị Anna xem mẫu thế nào”. Tin nhắn hiện ở trang **Khách hàng**, có cả lời gửi khách và nghĩa tiếng Việt.

- **Có gợi ý sẵn cho chín trường hợp:** nhắn lần đầu, trả lời xin mẫu, báo đã gửi mẫu, hỏi ý kiến về mẫu, báo giá, nhắn lại sau thời gian im lặng, báo tình hình đơn hàng, nhắc thanh toán và nhận lỗi. Bạn đổi được theo cách của mình.
- **Không bịa:** giá, ngày giao và cam kết phải do bạn cho biết. Tin nhắn còn chỗ trống sẽ không được đưa ra.
- **Phần của bạn:** đọc lại, tự gửi, rồi bấm **Tôi đã gửi** để lưu vào lịch sử của khách.

### Cần kết nối dịch vụ trước

| Quy trình | Cần kết nối | Phần của bạn |
|---|---|---|
| Tìm, đọc và tóm tắt thư | Gmail | Hỏi ở trang **Trò chuyện** |
| Soạn, gửi, trả lời, chuyển tiếp và sắp xếp thư | Gmail | Duyệt từng lần, trước khi gửi hoặc thay đổi |
| Tự kiểm tra thư mới theo lịch và soạn sẵn thư trả lời | Gmail | Chọn lịch ở trang **Cài đặt**, rồi duyệt từng thư trước khi gửi |
| Đọc tin nhắn và bình luận mới của khách | Page Facebook | Không cần làm gì. Trợ lý tự đọc theo lịch |
| Trả lời tin nhắn và bình luận | Page Facebook | Lúc đầu, bạn duyệt từng câu. Sau khi bạn cho phép tự trả lời, những tin khớp hoàn toàn với câu bạn đã viết sẵn được trả lời ngay, còn lại vẫn chờ bạn |
| Đăng bài lên Page | Page Facebook | Duyệt từng bài |
| Đọc và làm việc với tài liệu trên mạng | Google Drive | Duyệt mỗi khi có thay đổi |
| Xem số liệu quảng cáo trực tiếp | Quảng cáo Meta | Hỏi ở trang **Trò chuyện** |
| Làm việc với dịch vụ khác | Dịch vụ có connector cho Claude | Duyệt mỗi khi có thay đổi |

Trợ lý chỉ gửi được khi bạn đã bấm **Cho phép gửi** ở trang **Cài đặt**.

### Mỗi loại việc cần chuẩn bị gì

Trợ lý không bắt bạn theo một quy trình cố định. Với mỗi loại việc, nó chỉ có một danh sách những thứ cần có, và tự xem còn thiếu gì trước khi làm. Nếu thiếu, nó vẫn làm phần làm được, rồi nói rõ bạn cần bổ sung gì và làm ở đâu.

| Loại việc | Cần có | Có thì tốt |
|---|---|---|
| Thư Gmail | Kết nối Gmail | Cho phép gửi, cách xưng hô, mẫu thư |
| Tin nhắn và bình luận trên Page | Kết nối Page Facebook, cho phép gửi | Câu trả lời bạn viết sẵn, giá và chính sách đúng |
| Bài đăng trên Page | Nội dung, người đọc và mục đích của bài | Kết nối Page Facebook, bài mẫu |
| Số liệu quảng cáo | File CSV từ Ads Manager, hoặc kết nối quảng cáo Meta | Mục tiêu và số tiền dự định chi |
| Đơn hàng và hóa đơn | Mã số thuế công ty, hóa đơn XML hoặc ZIP | Bảng đơn hàng, thư mục hóa đơn, người kế toán chịu trách nhiệm |
| Theo dõi khách hàng | Khách là ai, liên lạc bằng cách nào, nói ngôn ngữ gì | Thói quen của khách, đoạn trò chuyện cũ, kết nối Gmail |
| Tin nhắn cho khách | Gửi cho ai, nói điều gì | Tin gần nhất của khách, giá và điều kiện đã quyết định, kết nối Gmail |
| Chi phí và giấy tờ kèm theo | Ngày, số tiền, nội dung, nơi nhận và cách trả, kèm hóa đơn | Tên, địa chỉ và mã số thuế công ty, người phụ trách kế toán, mẫu giấy tờ đang dùng |

Danh sách đầy đủ nằm trong `jobs/`. Gõ `/prepare` ở trang **Trò chuyện** để hỏi một việc cần chuẩn bị gì. Khi làm việc thật mà thấy còn thiếu một mục, Trợ lý đề nghị bổ sung, và chỉ ghi vào danh sách riêng của bạn (`knowledge/jobs/`) khi bạn đồng ý.

### Cách kết nối từng dịch vụ

| Dịch vụ | Cách kết nối | Hướng dẫn |
|---|---|---|
| Gmail, Google Drive, quảng cáo Meta và dịch vụ khác | Bấm **Kết nối** ở trang **Kết nối** rồi đăng nhập, mất vài phút | Mục 2 của `docs/external-service-setup.md` |
| Page Facebook | Tạo ứng dụng trên trang của Meta, cấp quyền, rồi dán khóa vào trang **Facebook** | `docs/facebook-page.md` |

Page Facebook có tài liệu riêng vì cần nhiều bước hơn. Claude có sẵn connector cho Gmail và các dịch vụ kia, nên bạn chỉ cần đăng nhập. Tin nhắn của Page chưa có connector như vậy, nên bạn phải tự tạo ứng dụng trên trang của Meta.

### Những việc chưa làm được

- Tạo, sửa hay thay đổi ngân sách quảng cáo. Trợ lý chỉ xem và phân tích.
- Tự đăng bài hoặc tự gửi thư mà không cần bạn duyệt.
- Xuất hóa đơn, nộp tờ khai, trả tiền hoặc nhập số liệu vào phần mềm kế toán.
- Đọc hoặc gửi tin trên WhatsApp, Telegram và Zalo. Trợ lý chỉ soạn sẵn để bạn gửi.
- Gửi ảnh hay tệp trong tin nhắn và bài đăng trên Page.
- Làm video.

Phần kiểm tra hóa đơn và phần chi phí mới được thử với hóa đơn tự tạo, chưa thử với hóa đơn thật. Phần khách hàng và tin nhắn mới được thử với khách tưởng tượng, và lời dịch chưa được người bản ngữ kiểm tra. Phần Page Facebook mới được thử với một Facebook giả lập, chưa thử với Page thật. Kết nối quảng cáo Meta cũng chưa được thử với tài khoản thật. Ngoài ra, Meta có thể yêu cầu xét duyệt ứng dụng trước khi bạn trả lời được khách.

### Dữ liệu của bạn nằm ở đâu

Kho mã nguồn này không chứa token. Dữ liệu riêng của bạn, gồm `knowledge/`, `learning/`, `language/style.json`, `state/`, `tasks/`, `expenses/` (chi phí và giấy tờ kèm theo), `customers/` (khách hàng), `inbox/` (tài liệu bạn gửi kèm), `ads/`, hàng chờ, bản nháp, nhật ký và báo cáo, chỉ nằm trên máy và không được đưa lên git. Các file mẫu dùng chung nằm trong `samples/`.

## Thiết lập an toàn mặc định

- **Chế độ:** thử nghiệm (`development`, ghi trong `state/mode`). Nếu thiếu file này, Trợ lý vẫn coi là đang thử nghiệm.
- **Công tắc dừng gửi:** đang bật (`on`, ghi trong `state/kill_switch`). Khi đó, Trợ lý chỉ đọc và soạn nháp, không gửi và không thay đổi gì trong các dịch vụ đã kết nối. Nếu thiếu file này, Trợ lý vẫn coi như công tắc đang bật.
- **Số câu trả lời tự động:** tối đa 30 câu mỗi ngày.
- **Giới hạn mức sử dụng:** mặc định không đặt.
- **Chuyển sang chế độ chính thức (`production`):** chỉ bạn mới làm được, ở phần **Tự trả lời** của trang **Facebook**, khi đã đủ điều kiện.
- **Khi file cấu hình bị lỗi:** Trợ lý ngừng trả lời tự động.

Riêng câu trả lời trên Page Facebook phải qua thêm một chốt kiểm soát trước khi gửi. Chốt này từ chối nếu công tắc dừng gửi đang bật, hoặc nếu bạn chưa duyệt. Mỗi lần duyệt chỉ gửi được một lần và chỉ áp dụng cho đúng bản bạn đã xem. Trợ lý không bao giờ thay đổi ngân sách quảng cáo.

## Các lệnh chính

Hãy chạy các lệnh này trong terminal, tại thư mục của Trợ lý.

Windows (nhớ gõ cả `.\` ở đầu, vì PowerShell cần phần này):

```powershell
.\setup.cmd
.\tro-ly.cmd
.\doctor.cmd
.\ads-csv.cmd
.\approve.cmd
.\kill-switch.cmd
```

macOS hoặc Linux:

```bash
./setup
./tro-ly
./doctor
./ads-csv
./approve
./kill-switch
```

- **`setup`** chuẩn bị máy, hỏi vài câu rồi mở Sổ việc để làm tiếp các bước cài đặt. Bạn chạy lại lúc nào cũng được.
- **`tro-ly`** mở Sổ việc để bạn giao việc và xem kết quả.
- **`doctor`** kiểm tra máy và cho biết còn thiếu gì.
- **`approve`** hiện lần lượt từng bản nháp trả lời trên Page, yêu cầu bạn gõ mã để duyệt, rồi gửi các bản đã duyệt. Bạn cũng làm được việc này ở trang **Facebook**. Nếu công tắc dừng gửi đang bật, các bản đó được giữ lại cho lần chạy sau.
- **`kill-switch --off`** tắt công tắc dừng gửi để cho phép gửi, giống nút **Cho phép gửi** ở trang **Cài đặt**. Sau đó, chạy lại `approve` để gửi các bản đã duyệt.
- **`ads-csv`** đọc file CSV bạn đã để trong `ads/` và ghi kết quả tiếng Việt vào `reports/ads/`. Lệnh này không cần token, cũng không thay đổi ngân sách, giá thầu hay chiến dịch. Lệnh `/ads-csv` ở trang **Trò chuyện** cũng chạy lệnh này.

Riêng việc duyệt câu trả lời trên Page và cho phép gửi, bạn phải tự làm, không thể nhờ Trợ lý làm hộ. Để biết lớp bảo vệ này còn những giới hạn nào, hãy xem `docs/safety-model.md`.

Những gì Trợ lý biết về công việc của bạn nằm trong `knowledge/work/` và `knowledge/guidelines.md`. Khi có thay đổi, hãy sửa ngay ở trang **Hiểu biết** hoặc nói thẳng với Trợ lý.

Trợ lý không có sẵn câu trả lời nào cho khách trên Page. Khi tin nhắn khớp với một câu bạn đã viết ở trang **Trả lời**, bản nháp là đúng câu đó. Với mọi tin khác, bản nháp để trống và chờ bạn viết.

Nếu máy còn thiếu phần mềm nền (Python), hãy chạy lệnh ứng với máy của bạn rồi chạy lại `setup`:

- Windows: `winget install --id Python.Python.3.12 -e`
- macOS: `brew install python`
- Linux: `sudo apt-get install -y python3`

## Các lệnh gõ ở trang Trò chuyện

File `CLAUDE.md` chứa các quy tắc Trợ lý phải tuân theo trong mọi phiên, kể cả khi bạn không gõ lệnh nào.

- `/setup`: dẫn bạn đi từng bước cài đặt và kết nối dịch vụ
- `/learn`: tìm hiểu công việc của bạn, tóm tắt lại và cho biết đã đủ hiểu biết chưa
- `/prepare`: xem một loại việc cần kết nối, công cụ, tài liệu gì và còn thiếu gì
- `/doctor`: kiểm tra máy, không hiển thị thông tin bí mật
- `/gmail`: đọc, soạn, gửi và sắp xếp thư
- `/language`: học cách viết của bạn từ thư và tin nhắn cũ, hoặc từ câu trả lời của bạn. Bạn xem và xác nhận trước khi Trợ lý lưu
- `/ads-csv`: phân tích file CSV trong `ads/`
- `/accountant`: tính lại hóa đơn, so với đơn hàng và cộng tiền theo tháng
- `/daily-report`: tạo hoặc mở báo cáo trong ngày
- `/approval-queue`: xem hàng chờ và từ chối bản nháp không phù hợp; muốn duyệt thì dùng lệnh `approve`
- `/kill-switch`: xem trạng thái hoặc bật công tắc dừng gửi; chỉ bạn mới tắt được
- `/usage`: xem mức sử dụng trong 5 giờ và trong tuần, kèm đề xuất giới hạn

Báo cáo ngày được lưu ở `reports/daily/YYYY-MM-DD.md`, kèm 5 tin mẫu để bạn đọc lại và thông báo về mức sử dụng.

## Sửa giao diện Sổ việc

Phần này dành cho người sửa mã nguồn. Người dùng bình thường không cần Node. Các quy tắc chung và cách thử an toàn nằm trong `docs/development.md`.

Giao diện nằm trong `factory/web/`, còn màu sắc, phông chữ và cách dựng Tailwind nằm trong `design/`. Sau khi sửa `design/style.css`, hoặc thêm lớp Tailwind hay biểu tượng vào `factory/web/app.js`, hãy chạy `npm install` rồi `npm run build` trong `design/`. Lệnh này ghi lại `style.css`, phông chữ và bộ biểu tượng trong `factory/web/`.

Sổ việc dùng phông Be Vietnam Pro (giấy phép OFL) và biểu tượng Lucide (giấy phép ISC); hai giấy phép nằm trong `factory/web/LICENSES.txt`. Tất cả đều nằm sẵn trong máy, trang không tải gì từ Internet.

## Tài liệu khác

- `jobs/README.md`: mẫu để viết danh sách chuẩn bị cho một loại việc
- `docs/external-service-setup.md`: hướng dẫn cài đặt, kết nối Gmail và các dịch vụ khác, và quy định của Meta về tin nhắn
- `docs/facebook-page.md`: từng bước kết nối Page Facebook, thử và cho tự trả lời
- `docs/safety-model.md`: Trợ lý chặn được gì và chưa chặn được gì
- `docs/development.md`: hướng dẫn cho người sửa mã nguồn
- `plans/agents-factory.plan.md`: kế hoạch của dự án
