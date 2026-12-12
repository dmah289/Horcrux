# inbox — bài học chưa rõ miền

Chờ lượt dọn xếp về đúng miền.

### Câu hỏi có–không gửi model chấm trộn chiều: "có" lúc là lỗi, lúc là tốt
`2026-12` · vấp 1 · đã đo · đúng với một lượt gửi nhiều câu hỏi có–không cho model chấm ảnh hay chữ
**Thấy:** trong 151 ca, model trả "có" (lỗi) cho 5 ảnh tốt ở câu "mọi nút còn đủ viền chưa?", trong khi dòng bằng chứng của chính nó nói viền còn nguyên; viết lại để "có" là lỗi thì còn 0. **Vì:** các câu khác trong lượt đều hỏi "có lỗi không", câu lạc chiều bị đọc theo số đông *(suy luận)*.
**Làm:** mọi câu có–không trong một lượt hỏi cùng chiều, "có" luôn là lỗi và bắt kể tên ("có … nào không? kể tên"); khi chấm, đối chiếu câu trả lời với bằng chứng model đưa, hai bên chọi nhau là dấu hiệu câu hỏi sai chiều.

### File trong git sắp xoá còn sửa chưa commit
`2026-12` · vấp 1 · đã đo · đúng với dọn repo theo luật "xoá trong git thì lịch sử giữ"
**Thấy:** hai file của dự án thử sắp `git rm` mang sửa chưa commit của phiên trước (12 và 39 dòng: quyết định developer, bảng màu đã duyệt); `git rm -f` thì mất hẳn, lịch sử chỉ giữ bản commit cuối. **Vì:** "lịch sử giữ" chỉ đúng với bản đã commit; phần sửa dở nằm ngoài git như mọi dữ liệu máy.
**Làm:** trước khi `git rm`, `git status --short` các đường dẫn sẽ xoá; file `M` thì commit trạng thái hiện tại thành một commit riêng rồi mới xoá ở commit sau, hoặc đưa vào danh sách xoá ngoài git cho developer duyệt.

### Lượt đối chứng bỏ một phép kiểm làm selftest gọi dịch vụ thật
`2026-12` · vấp 1 · đã đo · đúng với selftest chạy chính CLI của nó trong tiến trình con, mà CLI ấy gọi model hay dịch vụ ngoài
**Thấy:** `MutateCheck` bỏ bước kiểm khung ảnh của một script gọi model sinh ảnh; selftest chạy CLI trong tiến trình con, trước đó dừng ở bước kiểm, nay đi tới lệnh gọi model thật trên PATH: hai lượt gọi thật (một ra ảnh), tốn hạn mức gói. **Vì:** đối chứng xoá đúng chặn đứng giữa selftest và provider; tiến trình con thừa kế PATH của máy.
**Làm:** selftest nào chạy CLI có gọi ngoài thì bịt môi trường tiến trình con (PATH chỉ thư mục Python) và tự đỏ khi vẫn thấy provider; trước một lượt đối chứng, soát ca nào xoá chặn đứng trước lệnh gọi ngoài. Chạy cả bộ selftest với PATH bịt thì thêm thư mục `git` (`mutate_check.py run --sealed --allow git`): ca dùng git đỏ vì `FileNotFoundError`, không phải vì code. Bịt theo từng lệnh (`PATH=… python …`), không `export`: các lệnh sau trong cùng shell mất `tail`, `grep`.

### Ghi file trạng thái qua file tạm rồi `os.replace` lỗi `PermissionError` trên Windows
`2026-12` · vấp 1 · đã đo · đúng với Windows, file đích đang được tiến trình khác mở đọc
**Thấy:** `os.replace(tạm, đích)` ném `PermissionError` lúc một tiến trình khác (cửa sổ Editor đọc file bằng `File.ReadAllText`) đang mở `đích`. **Vì:** Windows chỉ cho đổi tên đè lên file đang mở khi người mở cho `FILE_SHARE_DELETE`; .NET và `open()` của Python không cho.
**Làm:** vòng thử lại ngắn (vài chục lần × 50 ms) quanh `os.replace`, hết lượt thì ném lỗi và xoá file tạm; ca kiểm giữ file đích mở trong lúc ghi rồi nhả sau vài trăm ms.

### Khoá giữa các tiến trình còn nguyên sau khi tiến trình giữ nó chết
`2026-12` · vấp 1 · đã đo · đúng với khoá dựng bằng file tạo độc quyền (`O_EXCL`, file ghi pid) cho việc nhiều tiến trình cùng chạy
**Thấy:** bộ chạy bị giết giữa chừng thì file khoá ở lại, mọi lượt sau báo bận tới khi có người xoá tay. **Vì:** file khoá chỉ mất khi chính tiến trình giữ nó dọn. Ghi pid rồi thử pid còn sống không cứu được: pid bị cấp lại, pid của máy khác không thử được, và trên Windows `os.kill(pid, 0)` gửi Ctrl+C (`signal.CTRL_C_EVENT` bằng 0), không phải phép thử.
**Làm:** khoá của hệ điều hành trên một file không bao giờ xoá (`msvcrt.locking` trên Windows, `fcntl.flock` trên POSIX), lấy không chờ, không được thì báo bận; hệ điều hành nhả khi tiến trình chết. `msvcrt.locking` chặn cả đọc vùng bị khoá: khoá một byte ở xa (`1 << 30`) để nội dung file vẫn đọc được. Ca kiểm: tiến trình con giữ khoá rồi bị giết → lượt sau lấy được ngay; còn sống → lượt sau bị chặn.

### Ca kiểm giữ khoá bằng `cm(...).__enter__()` nhả khoá ngay
`2026-12` · vấp 1 · đã đo · đúng với context manager viết bằng `contextlib.contextmanager`, CPython
**Thấy:** tiến trình con giữ khoá job để kiểm "khoá của tiến trình còn sống chặn advance" in "đã giữ", nhưng advance vẫn chạy được. **Vì:** đối tượng trả về không ai giữ tham chiếu, bị thu gom ngay; generator đóng lại, khối `finally` chạy và nhả khoá.
**Làm:** gán vào biến sống tới hết tiến trình (`lock = cm(...); lock.__enter__()`), hoặc dùng `with`; ca kiểm "khoá còn giữ" phải đỏ khi bỏ khoá, để lộ lỗi kiểu này.

### Đổi hàng loạt trong Python xoá một hàm cấp module mà file khác còn gọi `mod.fn`
`2026-12` · vấp 1 · đã đo · đúng với script Python import lẫn nhau qua `sys.path`, không có bước compile
**Thấy:** thay hàm ghi riêng của một module bằng hàm ghi chung rồi xoá hàm cũ; hai script khác gọi `module.hàm_cũ` chỉ đỏ khi chạy tới, và bộ selftest con đã chọn không gồm chúng. **Vì:** Python chỉ tìm thuộc tính lúc chạy; grep tên hàm trong chính file sửa không thấy chỗ gọi qua tên module.
**Làm:** trước khi xoá một hàm cấp module, grep `<module>.<hàm>` và `from <module> import` trên cả cây; sau đợt sửa, quét AST mọi `mod.attr` với mod là file cục bộ, đối chiếu tên cấp đầu của file đó; chạy cả bộ selftest, không chỉ bộ con của file đã sửa. Repo có lệnh chạy cả bộ selftest thì gắn phép quét vào lệnh đó, chạy cả khi chỉ chọn bộ con (máy canh, dưới một giây cho 50 script).

### Selftest chép cả cây cho mỗi ca chạy chậm trên Windows, chuyển ca vào trong tiến trình không nhanh hơn
`2026-12` · vấp 1 · đã đo · đúng với Windows có quét chống virus lúc mở file, selftest dựng bản chép mới cho mỗi ca
**Thấy:** một selftest 24 ca, mỗi ca chép `Agent/` và `docs/` (~110 file) rồi chạy CLI, mất 17 s; chạy ca trong tiến trình thay CLI chỉ bớt dưới 1 s. cProfile: 6,5 s nằm ở `open`, ~1,7 ms mỗi lần, gần hết là lần mở đầu của file vừa chép; cùng file mở lại thì nhanh. **Vì:** file vừa ghi bị quét ở lần mở đầu *(suy luận từ số đo)*; mỗi ca có cây mới nên mọi lần mở đều là lần đầu.
**Làm:** đo bằng profiler trước khi chọn cách tăng tốc; ca chỉ sửa vài file thì dùng chung một bản chép, sửa rồi trả các file đó về bản gốc sau mỗi ca (so cỡ và mtime, xoá file mới), chỉ ca cần cây riêng (git, CLI thật) mới chép lại; đối chứng bỏ bước trả file phải làm selftest đỏ. Một lượt đọc cùng file nhiều lần thì nhớ nội dung trong lượt đó.

### Phép kiểm xanh cả khi bỏ đúng bước nó canh, vì giá trị kiểm là chỗ cách làm sai cũng ra đúng
`2026-12` · vấp 1 · đã đo · đúng với phép kiểm làm tròn, biên, thứ tự, chọn nhánh — nơi cách sai chỉ lệch ở vài đầu vào
**Thấy:** hàm đổi giây ra số nước dùng phân số để 300/1,2 ra 250; phép kiểm 300/1,2 vẫn xanh khi đột biến đổi sang chia số thực, vì số thực ra 250,000…03, làm tròn xuống vẫn 250. Một nhánh nhìn trước cũng sống sót vì không trạng thái kiểm nào cần tới nó. **Vì:** giá trị kiểm chọn theo ví dụ quen, không theo chỗ hai cách tính khác nhau.
**Làm:** mỗi phép kiểm chọn đầu vào mà bản sai ra khác (dò bằng một vòng nhỏ so hai cách tính, như 23,4/1,8 số thực ra 12,99…); chạy bộ đột biến trước khi báo xong, ca sống sót là phép kiểm thiếu, không phải đột biến thừa. Chỗ đúng là `workflow`; file đó sát trần nên tạm ở đây.
