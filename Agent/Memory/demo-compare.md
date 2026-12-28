# demo-compare — kinh nghiệm

### Popup khớp trên điện thoại, tràn hai mép trên tablet
`2026-11` · vấp 1 · chuyển sang, chưa kiểm lại
**Thấy:** khối popup toàn màn khớp điện thoại nhưng tràn ngang trên tablet. **Vì:** canvas chứa popup đặt Match khác canvas HUD nên khung thấp hơn thiết kế.
**Làm:** thu khối toàn màn theo trục chật hơn `min(1, rộng/thiết kế, cao/thiết kế)`, đọc Match của đúng canvas chứa khối và chụp kiểm thêm cỡ tablet.

### Lớp tối, lớp phủ đặt đúng số mà nhạt hơn demo
`2026-11` · vấp 1 · đã đo
**Thấy:** đặt đúng màu và alpha sRGB hoạ sĩ ghi nhưng lớp phủ trong game nhạt hơn hẳn demo. **Vì:** project Linear trộn alpha trong không gian tuyến tính trước khi đổi về sRGB.
**Làm:** so độ sáng thật sau lớp phủ và fit lại màu/alpha trong Linear qua `DemoCompare.FitOverlay` / `FitOverlayAlpha`, kiểm bằng ảnh chụp trong Play.

### Hai video demo mang tên của nhau
`2026-11` · vấp 1 · đã đo · đúng với gói demo hoạ sĩ đặt tên tay
**Thấy:** tên file video A thực tế quay hiệu ứng B và ngược lại. **Vì:** hoạ sĩ xuất nhiều bản preview rồi đặt tên thủ công.
**Làm:** luôn xuất `video_demo.py sheet` xem nội dung lưới trước khi đo và ghi chú tên lệch trong báo cáo (`demo-compare` › tra cứu › Demo là video).

### Cỡ màn đọc trong Editor là cỡ cửa sổ, không phải cỡ máy
`2026-10` · vấp 1 · đã đo
**Thấy:** `Handles.GetMainGameViewSize()` trả kích thước khung cửa sổ thay vì độ phân giải máy. **Vì:** Game view đang để chế độ Free Aspect.
**Làm:** khoá Game view về đúng độ phân giải máy hoặc dùng Simulator, kiểm lại kích thước trước khi đo (`demo-compare` › tra cứu › Game view và Simulator).

### Số lệch với ảnh gốc rất nhỏ mà mắt vẫn thấy một vòng mờ trên dải màu
`2026-12` · vấp 1 · đã đo · đúng với gradient vẽ bằng công thức thay cho ảnh mềm
**Thấy:** sai số màu trung bình chỉ ~2/255 nhưng mắt vẫn thấy vòng gãy quanh lõi sáng. **Vì:** mắt nhạy với điểm gãy đạo hàm màu trong khi mean/max không bắt độ gãy.
**Làm:** làm trơn đạo hàm bằng `smoothstep` (`DemoCompare.FitCoverGlow` — `docs/Editor/UIReskin.md`) và đo thêm hiệu bậc hai lớn nhất dọc tia qua tâm kết hợp nhìn ảnh ghép.

### Phép đếm hình trên ảnh đúng gần hết ở ảnh đã chỉnh, sang bản quay khác thì sót
`2026-12` · vấp 1 · đã đo · đúng với khớp mẫu/màu trên khung video
**Thấy:** phép đếm khớp 17 ảnh dùng lúc tinh chỉnh nhưng rớt quá nửa trên bản quay mới có vật nhỏ/nền nhạt hơn. **Vì:** ngưỡng phụ bị overfit theo tập ảnh đã xem.
**Làm:** tách riêng tập ảnh từ bản quay khác và gán nhãn tay trước khi chỉnh để chấm một lần duy nhất (`workflow` › tra cứu › Kiểm trên dữ liệu thật).

### Giây đọc từ bản quay điện thoại đúng ở đầu và cuối, lệch tới 2 s ở giữa file
`2026-12` · vấp 1 · đã đo · đúng với bản quay máy thật dài nhiều phút có nhịp khung biến thiên (VFR)
**Thấy:** tính giây bằng `số khung / fps trung bình` lệch tới 2 s ở giữa video dài dù hai đầu vẫn khớp. **Vì:** điện thoại ghi VFR và rãnh âm thanh mở muộn/có khoảng trống, trong khi video selftest đều nhịp nên không lộ.
**Làm:** đọc timestamp thực của từng khung qua `CAP_PROP_POS_MSEC` hoặc `ffmpeg -c copy -f framecrc` (`video_demo.py`, giữ cờ timestamp khi cắt — `docs/Editor/VideoDemo.md` › Lệnh) và dùng `UnevenWriter` cho fixture test.

### Ảnh cắt từ bản quay máy thật mang tên người nhắn, mã tài khoản của người quay
`2026-12` · vấp 1 · đã đo · đúng với ảnh/video quay trên máy cá nhân sắp đưa vào git
**Thấy:** khung ảnh trích tự động dính banner thông báo tin nhắn cá nhân và ID tài khoản ở mép màn. **Vì:** chỉ chọn khung theo sự kiện game mà quên soát lớp UI hệ điều hành.
**Làm:** dàn lưới `video_demo.py images` soát mép trên, màn cài đặt/hồ sơ trước khi đưa vào git (dính dữ liệu riêng thì đổi khung hoặc ignore); nhắc bật Không làm phiền trước khi quay.
