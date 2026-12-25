# inbox — bài học chưa rõ miền

Chờ lượt dọn xếp về đúng miền.

### Script đo gọi model chạy trên GPU rất chậm và ăn gần hết bộ nhớ máy, trông như script giữ quá nhiều dữ liệu
`2026-12` · vấp 1 · đã đo · đúng với `onnxruntime-gpu` (provider CUDA), model có lớp cần khối nhớ gần nghìn MB
**Thấy:** một lượt đo ảnh mất hơn hai phút, chiếm tới 18 GB; nghi cache ảnh của script. Đo theo từng chặng thì bộ nhớ riêng của tiến trình nhảy từ 1,6 lên 14,6 GB ngay ở lần gọi model đầu tiên, trên card 12 GB. **Vì:** vùng nhớ CUDA của `onnxruntime` mặc định không có trần và nở gấp đôi mỗi lần thiếu, vượt VRAM thì chiếm bộ nhớ của máy.
**Làm:** đo bộ nhớ và thời gian theo chặng (nạp model, lần gọi đầu, phần tính của script) trước khi nghi cache. Vùng nhớ nở quá card thì đặt `gpu_mem_limit` cho phiên: thử vài trần, lấy mức trên trần thấp nhất còn chạy, so đầu ra từng pixel với bản khác trần. Script đo tự dừng khi bộ nhớ còn trống của máy xuống dưới vài GB; không đo lại cấu hình không trần, không chuyển sang CPU để so (cùng model chiếm hơn 17 GB). Phần tính còn lại đo theo hàm: hay gặp là tính cả bộ số trên cả ảnh rồi chỉ dùng một số.

### Bản ghi mang giá trị hay nguyên nhân không nguồn nào cho biết, việc sau đọc như đã đo
`2026-12` · vấp 1 · đã đo · đúng với script tự ghi bản ghi làm bằng chứng cho việc sau: nhật ký, số đo, kết quả nhập liệu
**Thấy:** bản ghi mới tự lấy số phiên bản của bản ghi trước, nên phép so hai lần đo báo "cùng phiên bản" khi chưa ai xác nhận; một số đo tụt được ghi luôn là "do máy khác", trong khi dữ liệu chỉ cho thấy nó tụt. Mọi phép kiểm xanh vì chúng canh đúng cách điền ấy. **Vì:** ô trống trông như thiếu sót, giá trị gần nhất trông như mặc định hợp lý; ghi xong thì không còn dấu nào phân biệt đo được với điền hộ.
**Làm:** không nguồn nào cho biết thì để trống; giá trị đã biết gần nhất chỉ hiện cạnh câu hỏi kèm nơi lấy, không ghi vào bản ghi. Phép so có một bên trống trả "chưa rõ", không trả đúng hay sai. Chữ kết luận nói điều đã đọc được; nguyên nhân là câu hỏi. Miền: `data-integrity`, memory đó sát trần nên chờ ở đây.

### Test xanh mà tính năng hỏng trên dữ liệu thật: dữ liệu thử viết tay lệch dạng bên ghi tạo ra
`2026-12` · vấp 1 · đã đo · đúng với dữ liệu đi qua ranh giới hai ngôn ngữ hay hai tiến trình (giao diện C# ghi JSON, script Python đọc), nơi không trình biên dịch nào so hai đầu
**Thấy:** giao diện ghi ghi chú là một chuỗi, test của bên đọc dựng tay ô đó thành danh sách; bên đọc lặp qua chuỗi nên mỗi ký tự thành một nguồn riêng, không lỗi nào báo, test vẫn xanh. **Vì:** người viết test dựng dữ liệu theo điều bên đọc mong, nên test chỉ chứng minh bên đọc khớp với chính nó; ngôn ngữ kiểu động lặp chuỗi và danh sách như nhau.
**Làm:** dữ liệu thử của bên đọc lấy từ đầu ra thật của bên ghi, hoặc mở khai báo kiểu ở bên ghi đối chiếu từng ô (chuỗi hay danh sách, trống là `""`, `[]` hay thiếu ô). Thấy một ô lệch thì grep tên ô đó ở mọi test khác của cùng dữ liệu. Phép kiểm so trọn giá trị nhận được, không chỉ có hay không. Miền: `workflow` › Nghiệm thu, memory đó sát trần nên chờ ở đây.

### Developer hỏi "sao lâu vậy", câu trả lời nêu một nguyên nhân chỉ đo ở một quãng
`2026-12` · vấp 1 · đã đo · đúng với việc chậm kéo qua nhiều lượt, nhiều lệnh
**Thấy:** một lượt test mọi khi hai, ba phút chạy 36 phút, agent chờ im tới khi developer hỏi, rồi đáp "máy hết RAM" theo số đo lấy sau quãng chậm nhất. Xếp giờ cả task mới thấy hơn nửa là chờ developer trả lời, và quãng chậm nhất nằm trước số đo ấy. **Vì:** con số bất thường đầu tiên được gọi là nguyên nhân mà không xếp giờ của nó cạnh giờ của quãng chậm; lệnh dài không có mốc so nên không ai thấy nó đã quá lâu.
**Làm:** xếp giờ trước bằng `context_audit.py timeline`; nguyên nhân phải phủ đúng quãng chậm, phần không phủ ghi "chưa rõ". Lệnh chạy quá ba lần lượt trước thì báo developer ngay, kèm đã chạy bao lâu và đang đứng ở đâu. Miền: `workflow`, memory đó sát trần nên chờ ở đây.
