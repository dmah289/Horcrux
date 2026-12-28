# math-physics — kinh nghiệm

### Vật vừa chạm đống thì đống phồng dần ra, trông như có lực đẩy
`2026-12` · vấp 1 · đã đo · đúng với mô phỏng hạt/vật rắn tách chồng lấn bằng dời vị trí
**Thấy:** đống mới đổ lúc đầu nhỏ rồi phồng dần ra như có lực đẩy (nửa số hạt lún 0,34 bán kính). **Vì:** nhánh tối ưu bỏ qua va chạm khi hạt đang rơi nhanh làm hạt chồng lấn trên không rồi mới nhả dần khi chạm đống.
**Làm:** gặp lực lạ thì đo độ chồng lấn theo thời gian và thử tắt từng nhánh bỏ qua ràng buộc theo trạng thái trước khi thêm luật hay núm mới.

### Hạ độ kỹ của bộ giải cho rẻ mà tổng chi phí không giảm, đống nằm yên khi còn nén
`2026-12` · vấp 1 · đã đo · đúng với mô phỏng có cơ chế ngủ khi đứng yên
**Thấy:** giảm vòng giải từ 5 xuống 3 làm thời gian trung bình cả kịch bản tăng gấp đôi (0,50 → 1,13 ms) hoặc đống ngủ khi còn lún sâu. **Vì:** giải kỹ dập rung sớm cho vật đi ngủ nên phần lớn thời gian không tốn tính toán.
**Làm:** so cấu hình bộ giải bằng tổng chi phí trọn kịch bản kèm số vật còn thức và độ lún lúc nghỉ, không đo lẻ một bước.

### Sửa xong lời chê này thì developer chê điều ngược lại
`2026-12` · vấp 1 · đã đo · đúng với tinh chỉnh mô phỏng qua nhiều vòng chơi thử
**Thấy:** sửa dốc thì thành trơn cuộn, sửa trơn thì kẹt khe hoặc sót hạt không chảy hết. **Vì:** mỗi vòng chỉ đo điều vừa bị chê mà không khoá lời chê cũ thành số canh, và cứ đắp thêm luật riêng gây triệu chứng mới.
**Làm:** biến mỗi lời chê thành một số canh gom chung một lệnh in đủ mọi bất biến; bị chê lần hai thì rút bớt luật/núm về mô hình tối thiểu trước khi thêm (`workflow` › Nghiệm thu).

### Đống vật chảy qua khe hẹp thì đứng thành cột, vật trên đỉnh ra trước vật ở lõi
`2026-12` · vấp 1 · đã đo · đúng với mô phỏng cho vật dưới nhường ít hơn vật trên
**Thấy:** lõi đứng yên còn lớp đỉnh trượt vòng ra trước, có cụm ngủ treo lơ lửng mà số tổng không báo. **Vì:** luật "vật dưới nhường ít" áp cả vào bước dời vị trí tách chồng lấn làm vật trên luôn bị đẩy lên, và ngưỡng đánh thức đặt cao hơn ngưỡng ngủ.
**Làm:** đánh dấu lớp độ cao để đo *thứ tự thoát*, tách thử hệ số ở bước vận tốc khỏi bước vị trí, giữ ngưỡng đánh thức ≤ ngưỡng ngủ và luôn xem ảnh của biến thể thắng.

### Phép khớp nhận một con số người khai, khai sai vẫn ra kết quả gọn gàng
`2026-12` · vấp 1 · đã đo · đúng với phép khớp hình học nhận tham số khai tay (số ô lưới, thứ tự điểm)
**Thấy:** khai lệch 1 hàng/cột vẫn ra góc sai gọn gàng với phần dư < 1 px. **Vì:** phép khớp loại các điểm lệch như nhiễu (outlier) trong khi chính chúng là bằng chứng khai sai.
**Làm:** thử mọi ca khai sai sát biên (±1, gấp đôi, nới hộp) để từ chối khi còn điểm bất hợp lý, và báo rõ khi dữ liệu không phân biệt được hai cách khai.

### Dò hằng của bộ giải tốn một lần recompile mỗi giá trị nên thử được ít, chốt sớm rồi bị chê lại
`2026-12` · vấp 1 · đã đo · đúng với hằng nằm cứng trong job Burst hoặc nhánh code
**Thấy:** mỗi biến thể tốn một lượt recompile + vào Play nên chỉ thử được vài điểm lẻ và chốt non. **Vì:** chi phí thử cao che mất bức tranh tương tác giữa các núm.
**Làm:** phơi tạm hằng cần dò thành field để quét cả loạt trong một lần Play; khi chốt thì dựng bản sạch từ git và đo lại trên chính bản không còn field tạm.

### Mở đáy dưới đống sâu thì giữa đống đội lên thành bướu, hai bên chảy vào bên dưới
`2026-12` · vấp 1 · đã đo · đúng với mô phỏng cho vật dưới nhường ít hơn vật trên
**Thấy:** khi mở đáy, lõi giữa rơi chậm hơn hai bên (0,76 vs 1,30) làm đỉnh đội lên thành bướu. **Vì:** luật "vật dưới nhường ít" giả định có sàn đỡ; khi đáy mở tự rơi, luật đó hãm vật trên lại sinh phản lực hướng lên.
**Làm:** tắt dần ưu tiên nhường ít khi vật dưới đang rơi tự do (trừ lúc chịu va mạnh), và đo ở mọi cửa thoát cùng mức tải lớn nhất.

### Đo chi phí mô phỏng gọi nghìn bước trong một khung thì mỗi bước đắt lên vài lần
`2026-12` · vấp 1 · đã đo · đúng với job Burst chạy bằng `Run()` trong Editor Unity 6
**Thấy:** gọi dồn nghìn bước `Run()` trong một frame làm ms/bước phình từ 1,8 lên 4–18 ms. **Vì:** việc dọn nội bộ mỗi `Run()` dồn lại tới cuối frame mới xả.
**Làm:** nhường frame đều đặn trong script đo; vòng lặp kín một frame chỉ dùng để so tương đối hai bản.

### Thu hẹp vòng cộng dồn cho ít phần tử hơn mà job chậm đi
`2026-12` · vấp 1 · đã đo · đúng với Burst, vòng `a[i] += a[i - 1]` trên `NativeArray`
**Thấy:** giảm số ô cộng dồn nhưng job Burst lại chậm từ 0,11 lên 0,30 ms (dùng biến tổng chạy thì còn 0,08 ms). **Vì:** đọc lại `a[i - 1]` mỗi vòng làm mất giữ thanh ghi.
**Làm:** giữ tổng chạy trong biến cục bộ và đo riêng từng bước tối ưu.
