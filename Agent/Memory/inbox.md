# inbox — bài học chưa rõ miền

Chờ lượt dọn xếp về đúng miền.

### Trang lướt ngang dừng lệch vài chục pixel khi kéo quá trang đầu hay cuối rồi nhả
`2026-12` · vấp 1 · đã đo · đúng với `HorizontalScrollSnap` của UIExtensions trên `ScrollRect` Elastic
**Thấy:** lướt giữa các trang đều về đúng chỗ, riêng kéo quá trang đầu rồi nhả thì thẻ đứng lệch ~26 px và không tự về. **Vì:** nhả
ở ngoài biên thì trang không đổi nên snap không chạy, còn quán tính của `ScrollRect` trôi tiếp qua đích rồi dừng ở đó.
**Làm:** đặt `ScrollRect.decelerationRate` = 0, để snap lo hết chuyển động sau khi nhả. Kiểm bằng `PlayProbe.SwipeAsync` ở cả hai
biên, đọc vị trí content bằng `SignalMeter.SettleAsync`; chỉ thử lướt giữa trang thì không thấy lỗi.

### Số trang lướt ngang đổi lúc chạy, còn một trang thì cả dải biến mất
`2026-12` · vấp 1 · đọc tài liệu · đúng với `HorizontalScrollSnap`, `VerticalScrollSnap` của UIExtensions
**Thấy:** ẩn bớt trang cho tới khi còn một thì content không hiện, vị trí là NaN. **Vì:** lúc bật, nó đặt vị trí bằng *trang hiện tại /
(số trang − 1)*, còn một trang là 0/0. **Làm:** để component tắt sẵn trong prefab, chỉ bật khi có từ hai trang; còn một trang thì tự đặt vị trí
content và khoá kéo.

### Tracking ghi nhầm màn sau khi đóng màn mở đè lên
`2026-12` · vấp 1 · suy luận
**Thấy:** màn A bán hàng, từ A mở B cũng bán hàng, đóng B rồi mua ở A thì sự kiện mua thiếu hay mang tên B. **Vì:** "màn đang mở" giữ trong một biến
static: B ghi đè lúc mở, xoá lúc đóng, A không còn được nhớ. **Làm:** màn nào chồng được lên nhau thì giữ danh sách, mở thì thêm, đóng thì
bỏ đúng phần tử của mình, đọc phần tử cuối. Thêm một màn vào hệ có sẵn thì hỏi trước: nó có thể nằm dưới màn khác không?

### Git báo index.lock tồn tại, không thấy lệnh git nào đang chạy
`2026-12` · vấp 2 · đã đo · đúng với Windows
**Thấy:** commit dừng ở *Unable to create index.lock: File exists*, chờ vẫn còn; khoá rỗng hoặc là bản index ghi dở, nhỏ hơn `.git/index`. **Vì:**
thường là một lệnh git nền (app, hook gọi `git status`) bị ngắt giữa chừng để lại khoá; thấy `git.exe` trong danh sách tiến trình chưa nói gì, vì
các lệnh đó đến liên tục, mỗi lần chưa tới một giây. **Làm:** so giờ tạo khoá với giờ khởi động của mọi tiến trình git. Có tiến trình cũ bằng khoá thì
chờ nó; không có, và mở khoá ở chế độ độc quyền được, là khoá mồ côi: dời sang chỗ khác, không xoá, rồi báo developer. Submodule thì khoá nằm ở
`.git/modules/<đường dẫn>/`. `partial_commit.py` gặp khoá này ở bước cuối thì **commit đã thành** mà index còn cũ (`git status` hiện `MM`): xem
`git log` trước, đừng commit lại; dời khoá rồi `git reset -q -- <các path vừa commit>`.

### Script đo gọi model chạy trên GPU rất chậm và ăn gần hết bộ nhớ máy, trông như script giữ quá nhiều dữ liệu
`2026-12` · vấp 1 · đã đo · đúng với `onnxruntime-gpu` (provider CUDA), model có lớp cần khối nhớ gần nghìn MB
**Thấy:** một lượt đo ảnh mất hơn hai phút, chiếm tới 18 GB; nghi cache ảnh của script. Đo theo từng chặng thì bộ nhớ riêng của tiến trình nhảy từ 1,6 lên 14,6 GB ngay ở lần gọi model đầu tiên, trên card 12 GB. **Vì:** vùng nhớ CUDA của `onnxruntime` mặc định không có trần và nở gấp đôi mỗi lần thiếu, vượt VRAM thì chiếm bộ nhớ của máy.
**Làm:** đo bộ nhớ và thời gian theo chặng (nạp model, lần gọi đầu, phần tính của script) trước khi nghi cache. Vùng nhớ nở quá card thì đặt `gpu_mem_limit` cho phiên: thử vài trần, lấy mức trên trần thấp nhất còn chạy, so đầu ra từng pixel với bản khác trần. Script đo tự dừng khi bộ nhớ còn trống của máy xuống dưới vài GB; không đo lại cấu hình không trần, không chuyển sang CPU để so (cùng model chiếm hơn 17 GB). Phần tính còn lại đo theo hàm: hay gặp là tính cả bộ số trên cả ảnh rồi chỉ dùng một số.

### Phép đếm hình trên ảnh đúng gần hết ở ảnh đã chỉnh, sang bản quay khác thì sót
`2026-12` · vấp 1 · đã đo · đúng với phép đo khớp hình mẫu hay màu trên khung video, ảnh chụp
**Thấy:** chỉnh trên 17 ảnh, đa số loại dấu lệch 0–1; chạy lần đầu trên ảnh chưa từng xem thì một loại đọc 6 trên 11, một loại khác 5 trên 14, dù điểm khớp hình của các dấu bị bỏ vẫn cao: vật nhỏ hơn, nền quanh dấu nhạt hơn mọi ảnh đã chỉnh. Lưu lại ảnh bằng JPEG chất lượng 88 cũng làm mất một phần ba hai loại dấu nhỏ. **Vì:** ảnh chỉnh chung vài bản quay nên thiếu dạng hiếm; ngưỡng phụ đặt theo dạng đã gặp *(suy luận)*.
**Làm:** trước khi chỉnh, để riêng vài ảnh từ bản quay khác, ghi số đếm bằng mắt rồi mới chạy phép đo một lần, báo số lần chạy đó; ảnh đã dùng để sửa thì không còn là ảnh chưa thấy. Ảnh đáp án giữ ở dạng không nén mất.

### Bản ghi mang giá trị hay nguyên nhân không nguồn nào cho biết, việc sau đọc như đã đo
`2026-12` · vấp 1 · đã đo · đúng với script tự ghi bản ghi làm bằng chứng cho việc sau: nhật ký, số đo, kết quả nhập liệu
**Thấy:** bản ghi mới tự lấy số phiên bản của bản ghi trước, nên phép so hai lần đo báo "cùng phiên bản" khi chưa ai xác nhận; một số đo tụt được ghi luôn là "do máy khác", trong khi dữ liệu chỉ cho thấy nó tụt. Mọi phép kiểm xanh vì chúng canh đúng cách điền ấy. **Vì:** ô trống trông như thiếu sót, giá trị gần nhất trông như mặc định hợp lý; ghi xong thì không còn dấu nào phân biệt đo được với điền hộ.
**Làm:** không nguồn nào cho biết thì để trống; giá trị đã biết gần nhất chỉ hiện cạnh câu hỏi kèm nơi lấy, không ghi vào bản ghi. Phép so có một bên trống trả "chưa rõ", không trả đúng hay sai. Chữ kết luận nói điều đã đọc được; nguyên nhân là câu hỏi. Miền: `data-integrity`, memory đó sát trần nên chờ ở đây.

### Test xanh mà tính năng hỏng trên dữ liệu thật: dữ liệu thử viết tay lệch dạng bên ghi tạo ra
`2026-12` · vấp 2 · đã đo · đúng với dữ liệu đi qua ranh giới hai ngôn ngữ hay hai tiến trình (giao diện C# ghi JSON, script Python đọc; harness ghi transcript, script đọc), nơi không trình biên dịch nào so hai đầu
**Thấy:** giao diện ghi ghi chú là một chuỗi, test của bên đọc dựng tay ô đó thành danh sách; bên đọc lặp qua chuỗi nên mỗi ký tự thành một nguồn riêng, không lỗi nào báo, test vẫn xanh. Vấp 2: lệnh dò việc làm trong transcript có selftest xanh, 42 ca đột biến đều đỏ, mà trên bốn ca thật không ra ca nào: phiên giả gõ thẳng lệnh và in kết quả, phiên thật chạy qua script và im lặng. **Vì:** người viết test dựng dữ liệu theo điều bên đọc mong, nên test chỉ chứng minh bên đọc khớp với chính nó; ngôn ngữ kiểu động lặp chuỗi và danh sách như nhau.
**Làm:** dữ liệu thử của bên đọc lấy từ đầu ra thật của bên ghi, hoặc mở khai báo kiểu ở bên ghi đối chiếu từng ô (chuỗi hay danh sách, trống là `""`, `[]` hay thiếu ô). Thấy một ô lệch thì grep tên ô đó ở mọi test khác của cùng dữ liệu. Phép kiểm so trọn giá trị nhận được, không chỉ có hay không. Chạy trên vài ca thật đã biết đáp án **trước** khi viết ca đột biến: ca đột biến chứng minh phép kiểm bắt được lỗi, không chứng minh dữ liệu thử giống thật. Miền: `workflow` › Nghiệm thu, memory đó sát trần nên chờ ở đây. Đề xuất nâng ③, vào gạch *Đáp án độc lập* của mục đó: "dữ liệu thử lấy từ đầu ra thật của bên ghi; bên đọc chạy trên ca thật trước khi coi selftest xanh là bằng chứng".

### Cài package công cụ cho agent xong, Editor báo đang chờ nạp mãi, lệnh nào cũng không tới
`2026-12` · vấp 1 · đã đo · đúng với `unity pipeline install` lấy bản mới nhất; gặp ở `com.unity.pipeline` 1.2.0 trên 6000.3.10f1
**Thấy:** `unity status` đứng ở `STATUS_PIPELINE_LOAD_PENDING`, trông như Editor không focus; `Library/ScriptAssemblies` thiếu `Unity.Pipeline.Editor.dll`. **Vì:** bản mới nhất gọi API mà bản Editor này chưa mở, package không compile nên cả dự án đỏ. **Làm:** đọc lỗi compile trong `Library/Bee/tundra.log.json` trước khi đụng cửa sổ Editor (`Editor.log` dùng chung với Editor khác đang mở, dễ đọc nhầm); hạ về bản đã chạy trên Editor gần nhất (1.0.1), ghim đúng số đó.
