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

### Mục vừa tạo đã mang lịch sử, trạng thái của một mục cũ đã xoá
`2026-12` · vấp 1 · đã đo · đúng với tên hay id do code sinh, vừa đặt tên thư mục, file vừa làm khoá trong sổ ghi nối, save hay hệ ngoài
**Thấy:** việc mới nhận lại tên của một việc đã xong mà thư mục đã xoá; bước sau tra tên trong sổ ra "đã xong", lấy danh sách chưa ai duyệt của chính việc mới làm kết quả cũ; không lỗi nào báo. Đo trên 96 mục thật: 64 mục sẽ nhận lại tên cũ. **Vì:** hàm đặt tên chỉ tránh thứ đang có; thư mục xoá được, dòng sổ thì ở lại.
**Làm:** tên mới tránh cả mọi tên sổ còn giữ; bên đọc sổ soát dấu hoàn tất trên chính mục đó, không tin riêng chuyện trùng tên. Ca kiểm: tạo, xong, xoá, tạo lại. Miền: `data-integrity`, memory đó sát trần nên chờ ở đây.

### Đổi chỗ chứa hay format của dữ liệu, bên đọc sót vẫn chạy xanh và trả danh sách rỗng
`2026-12` · vấp 1 · đã đo · đúng với kho file nhiều công cụ cùng đọc, bên đọc coi file thiếu là "chưa có dòng nào"
**Thấy:** đổi tên một sổ rồi chạy mọi bên đọc trên kho thật: 0 trong 3.322 lượt đọc báo lỗi, 1.500 lượt trả kết quả khác (đếm ra 0, mảng rỗng). **Vì:** file chưa có là trạng thái hợp lệ của mục mới, nên bên đọc không phân biệt được với file đã dời.
**Làm:** trước khi sửa nơi đầu, chụp đầu ra của mọi bên đọc trên kho thật; đổi tên chỗ chứa cũ rồi chụp lại, bên nào đổi kết quả là bên phải sửa, bù cho danh sách grep. Sửa xong thì so bản chụp cũ với mới bằng `docs/Editor/RunDiff.md` › `tree`, giải thích được từng nhóm khác. Miền: `data-integrity`, memory đó sát trần nên chờ ở đây.

### Trạng thái hook đặt trước lệnh nằm lại, không hook nào nhận
`2026-12` · vấp 1 · đã đo · đúng với Claude Code 2.1.358, dự án chỉ đăng ký `PreToolUse` và `PostToolUse`
**Thấy:** hook trước lệnh shell ghi một mốc theo id lời gọi để hook sau lệnh nhận rồi xoá; sau 53 phút chạy thật còn 4 mốc không ai nhận, cả 4 là của lệnh thoát mã lỗi (đối chiếu transcript), không mốc nào của lệnh thành công nằm lại. Phép kiểm chỉ nằm ở hook sau lệnh cũng không chạy cho 4 lệnh đó. **Vì:** harness không gọi `PostToolUse` cho lời gọi hỏng; changelog của nó có sự kiện riêng `PostToolUseFailure` *(đọc changelog, chưa thử đăng ký)*.
**Làm:** trạng thái ghép cặp trước–sau có hạn tự dọn, bên đọc chạy được khi thiếu nó. Máy canh ở hook sau lệnh thì tài liệu của nó ghi rõ không thấy lệnh hỏng, hoặc đăng ký thêm sự kiện lệnh hỏng. Ca tái hiện: chạy một lệnh `exit 3` rồi xem trạng thái đặt trước còn không; harness lên bản thì chạy lại. Miền: `lessons`, memory đó sát trần nên chờ ở đây.

### Bản cũ của một script đo ra nhanh hơn bản mới, thật ra nó chết ngay lúc nạp
`2026-12` · vấp 1 · đã đo · đúng với phép bấm giờ một tiến trình con để so hai bản của một script
**Thấy:** bấm giờ hook bản đang sửa với bản HEAD chép lẻ ra thư mục tạm: lượt đầu không ghi mã thoát, bản HEAD ra 137–288 ms, bản sửa 164–502 ms. Lượt sau ghi mã thoát: bản HEAD thoát mã 1 (`FileNotFoundError`, nó nạp file anh em theo đường dẫn của chính mình) mà vẫn ra 224–230 ms cạnh 243–482 ms. Lúc máy bận, trung vị cả hai lên 2.300–2.800 ms, trong khi phần cần đo dưới 1 ms. **Vì:** phép bấm giờ chỉ trả thời gian, và tiến trình chết sớm chạy ngắn hơn tiến trình làm đủ việc.
**Làm:** số đo thời gian của một lệnh con đi kèm mã thoát và dòng cuối stderr, lượt thoát khác mong đợi thì bỏ. Bản cũ lấy cả thư mục công cụ (`git archive`, `git worktree`), không chép lẻ một file. Phần cần đo nhỏ hơn nhiễu khởi động tiến trình thì gọi hàm trong tiến trình, lặp vài trăm lần. Miền: `workflow`, memory đó sát trần nên chờ ở đây.
