# demo-compare — kinh nghiệm

### Popup khớp trên điện thoại, tràn hai mép trên tablet
`2026-11` · vấp 1 · chuyển sang, chưa kiểm lại
**Thấy:** Khối toàn màn (popup) khớp demo trên điện thoại, trên tablet tiêu đề và nút tràn hai mép. **Vì:** canvas của nó match khác canvas HUD (popup không match height): khung thấp hơn khối thiết kế.
**Làm:** khối toàn màn thu theo trục chật hơn, `min(1, rộng/thiết kế, cao/thiết kế)`; đọc Match của **đúng canvas chứa khối**, chụp thêm một cỡ tablet.

### Lớp tối, lớp phủ đặt đúng số mà nhạt hơn demo
`2026-11` · vấp 1 · đã đo
**Thấy:** Lớp tối alpha cao mà màn chơi phía sau vẫn rõ hơn demo nhiều; lớp phủ đặt đúng màu và % hoạ sĩ ghi mà nhạt hơn demo. **Vì:** project Linear trộn alpha trước khi đổi về sRGB: alpha 0.88 còn khoảng 38% độ sáng nhìn thấy, không phải 12%; màu + % của hoạ sĩ là phép trộn sRGB.
**Làm:** so độ sáng nền sau lớp tối đo trên cả hai ảnh, không so alpha; lớp phủ thì fit lại trong Linear trên mọi pixel đặc của art bị phủ — chỉ có màu + % hoạ sĩ thì fit cả màu lẫn alpha (`DemoCompare.FitOverlay`), màu phủ đã chốt thì fit alpha (`DemoCompare.FitOverlayAlpha`: alpha sRGB nó trả khớp số hoạ sĩ thì phép đo đúng), kiểm bằng chụp trong Play.

### Hai video demo mang tên của nhau
`2026-11` · vấp 1 · đã đo · đúng với gói demo hoạ sĩ đặt tên tay
**Thấy:** video tên theo vật A quay vật B và ngược lại; đo theo tên là dựng nhịp của hiệu ứng này cho hiệu ứng kia. **Vì:** hoạ sĩ xuất nhiều bản preview rồi đặt tên tay.
**Làm:** `video_demo.py sheet` từng video trước khi đo, gọi video theo nội dung thấy trong lưới; tên lệch thì nói trong báo cáo để developer báo lại hoạ sĩ (`demo-compare` › tra cứu › Demo là video).

### Khoảng cách tới mép màn tưởng là hằng, lệch theo tỉ lệ màn
`2026-11` · vấp 1 · đã đo · đúng với vật world neo mép bằng độ lệch pixel thiết kế, camera đổi trục khớp theo tỉ lệ
**Thấy:** thiết kế chọn một hằng số cho quãng đưa vật ra ngoài mép vì vật "neo theo mép"; đo sáu cỡ màn thì quãng cần bằng nhau ở mọi cỡ rộng hơn tỉ lệ thiết kế, rồi tăng dần ở màn cao hơn. **Vì:** độ lệch pixel thiết kế co giãn theo chiều cao màn, còn camera qua tỉ lệ thiết kế thì giữ bề ngang: lề tính bằng unit lớn dần theo chiều cao. Nhiều cỡ cho cùng một số không chứng minh là hằng khi chúng nằm cùng phía của ngưỡng.
**Làm:** câu "không đổi theo tỉ lệ màn" trong thiết kế là giả định tới khi đo: plan đặt bước đo ở các cỡ nằm hai phía tỉ lệ thiết kế, kèm luật dừng khi lệch quá ngưỡng; hằng số lấy theo cỡ xấu nhất cộng lề, hoặc tính lúc chạy (`workflow` › Nghiệm thu).

### Art mới thay art cũ, chơi thử thấy nhỏ hay to hơn demo cả lần
`2026-11` · vấp 1 · đã đo · đúng với art thay thế có video demo của hoạ sĩ
**Thấy:** skeleton mới đặt scale cho thân rộng bằng sprite cũ nó thay; quay Play so demo thì nhỏ hơn khoảng 1.9 lần, phải dựng lại cỡ
và độ lệch trong prefab. **Vì:** "giữ cỡ vật cũ" trông an toàn nhưng cỡ cũ không phải mốc: hoạ sĩ thiết kế lại cả tỉ lệ với vật kề.
**Làm:** trước khi đặt scale trong prefab, đo trên video demo tỉ số vật mới với một vật world đứng cạnh (thanh, ô, hộp) và lấy
cùng tỉ số trong Editor (`demo-compare` › tra cứu › Demo là video); cỡ vật cũ chỉ dùng khi không có demo, và ghi là nháp chưa đo.

### Cỡ màn đọc trong Editor là cỡ cửa sổ, không phải cỡ máy
`2026-10` · vấp 1 · đã đo
**Thấy:** tính bố cục theo `Handles.GetMainGameViewSize()` ra số của cửa sổ Game view. **Vì:** ở Free Aspect hàm trả cỡ cửa sổ đang mở, không phải độ phân giải máy đang giả lập.
**Làm:** đặt Game view về cỡ máy cần đo trước khi đọc, hoặc đo trong Simulator; đọc cỡ hiện tại trước khi tin số (`demo-compare` › tra cứu › Game view và Simulator).

### Số lệch với ảnh gốc rất nhỏ mà mắt vẫn thấy một vòng mờ trên dải màu
`2026-12` · vấp 1 · đã đo · đúng với gradient vẽ bằng công thức (shader, code) thay cho ảnh nền mềm
**Thấy:** vầng sáng có lõi phẳng rồi giảm đều ra mép lệch ảnh gốc trung bình 2.18 trên 255, gần bằng bản làm trơn (2.10), nhưng nhìn thấy một vòng mờ quanh lõi. **Vì:** mắt bắt chỗ độ dốc màu gãy, không bắt sai màu nhỏ trải đều; mean, p95, max không đo độ gãy.
**Làm:** cho dải chuyển bắt đầu và kết thúc với độ dốc 0 (smoothstep). Nghiệm thu gradient so thêm độ gãy: hiệu bậc hai lớn nhất của màu dọc một tia qua tâm, cùng bước trên hai ảnh — bản có vòng 1.77, bản làm trơn và ảnh gốc 1.0 — rồi nhìn ảnh ghép. Nền phủ kín màn: `DemoCompare.FitCoverGlow` luôn làm trơn (`docs/Editor/UIReskin.md`).

### Phép đếm hình trên ảnh đúng gần hết ở ảnh đã chỉnh, sang bản quay khác thì sót
`2026-12` · vấp 1 · đã đo · đúng với phép đo khớp hình mẫu hay màu trên khung video, ảnh chụp
**Thấy:** chỉnh trên 17 ảnh, đa số loại dấu lệch 0–1; chạy lần đầu trên ảnh chưa từng xem thì một loại đọc 6 trên 11, một loại khác 5 trên 14, dù điểm khớp hình của các dấu bị bỏ vẫn cao: vật nhỏ hơn, nền quanh dấu nhạt hơn mọi ảnh đã chỉnh. **Vì:** ảnh chỉnh chung vài bản quay nên thiếu dạng hiếm; ngưỡng phụ đặt theo dạng đã gặp *(suy luận)*.
**Làm:** trước khi chỉnh, để riêng vài ảnh từ bản quay khác, ghi số đếm bằng mắt rồi mới chạy phép đo một lần, báo số lần chạy đó; ảnh đã dùng để sửa thì không còn là ảnh chưa thấy. Ảnh đáp án: `workflow` › tra cứu › Kiểm trên dữ liệu thật.
