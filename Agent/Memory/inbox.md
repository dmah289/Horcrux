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

### Cài package công cụ cho agent xong, Editor báo đang chờ nạp mãi, lệnh nào cũng không tới
`2026-12` · vấp 1 · đã đo · đúng với `unity pipeline install` lấy bản mới nhất; gặp ở `com.unity.pipeline` 1.2.0 trên 6000.3.10f1
**Thấy:** `unity status` đứng ở `STATUS_PIPELINE_LOAD_PENDING`, trông như Editor không focus; `Library/ScriptAssemblies` thiếu `Unity.Pipeline.Editor.dll`. **Vì:** bản mới nhất gọi API mà bản Editor này chưa mở, package không compile nên cả dự án đỏ. **Làm:** đọc lỗi compile trong `Library/Bee/tundra.log.json` trước khi đụng cửa sổ Editor (`Editor.log` dùng chung với Editor khác đang mở, dễ đọc nhầm); hạ về bản đã chạy trên Editor gần nhất (1.0.1), ghim đúng số đó.
