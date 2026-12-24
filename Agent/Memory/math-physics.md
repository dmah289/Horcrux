# math-physics — kinh nghiệm

### Vật vừa chạm đống thì đống phồng dần ra, trông như có lực đẩy
`2026-12` · vấp 1 · đã đo · đúng với mô phỏng hạt hay vật rắn tách chồng lấn bằng dời vị trí, có nhánh cho một nhóm vật bỏ qua va chạm
**Thấy:** developer báo đống mới đổ lúc đầu nhỏ rồi "nở ra", còn như chất lỏng. Đo độ lún của mỗi hạt vào hạt gần nhất (0 là vừa chạm) 1,2 s sau khi đổ: nửa số hạt lún 0,34 bán kính, 5% lún 0,77; bỏ nhánh "hạt đang rơi nhanh không va nhau" và hạ trần tốc độ thì còn 0,06 và 0,39. **Vì:** nhánh đó thêm ở vòng trước cho rẻ; hạt chồng lên nhau ngay trên không, bộ giải nhả chồng lấn dần sau khi chạm đống — năng lượng không có trong mô hình hiện ra thành lực lạ.
**Làm:** hành vi "như có lực đẩy, kéo, đàn hồi" thì đo chồng lấn theo thời gian trước khi đụng núm; liệt kê mọi nhánh tắt một ràng buộc theo trạng thái (đang rơi, đang ngủ, ở xa) và thử bỏ từng nhánh trước khi thêm luật hay núm.

### Hạ độ kỹ của bộ giải cho rẻ mà tổng chi phí không giảm, đống nằm yên khi còn nén
`2026-12` · vấp 1 · đã đo · đúng với mô phỏng có cơ chế cho vật đứng yên ngủ
**Thấy:** 8 nghìn hạt, kịch bản 25 s: số vòng giải mỗi bước 3 → 5 thì chi phí trung bình 1,13 → 0,50 ms, số hạt còn thức sau 3 s 336 → 1. Hạ bước con 3 → 2 thì chi phí 0,56 ms nhưng đống ngủ khi còn lún 0,16 / 0,58 (đủ bước: 0,05 / 0,19). **Vì:** giải kỹ hơn đắt hơn mỗi bước nhưng dập chồng lấn và rung sớm, vật ngủ sớm nên phần lớn thời gian không tính gì; giải thiếu thì vật ngủ khi chưa tách xong.
**Làm:** so cấu hình bộ giải bằng tổng chi phí cả kịch bản, kèm số vật còn thức theo thời gian và chồng lấn lúc nghỉ; không so bằng chi phí một bước.

### Sửa xong lời chê này thì developer chê điều ngược lại
`2026-12` · vấp 1 · đã đo · đúng với chỉnh hành vi mô phỏng qua nhiều vòng chơi thử
**Thấy:** năm vòng liền: đống dốc như vật liệu ướt → sửa thì trơn, nảy, cuộn như nước → sửa thì kẹt ở khe, đống dập dềnh → sửa thì "như có lực đẩy, quá nhiều thông số" → sửa thì phồng ra. Một biến thể thắng ở số đang tối ưu (chi phí lắng) để sót 12–46 hạt không chảy hết, phép đếm thiếu, chỉ lộ ở phép đo khác chạy sau. **Vì:** mỗi vòng chỉ đo điều vừa bị chê, lời chê cũ không thành số canh nên bản sửa sau phá lại; mỗi bản sửa thêm một luật riêng, luật ấy sinh triệu chứng của vòng kế *(suy luận)*.
**Làm:** mỗi lời chê đổi thành một số đo trên trạng thái mô phỏng (độ dốc, chồng lấn, số vật còn thức, số vật bảo toàn), gom vào một lệnh; mỗi biến thể in đủ mọi số đó, kể cả bất biến. Bị chê lần hai thì bỏ luật, bỏ núm về mô hình tối thiểu trước khi thêm. Số canh giữ phần đo được khỏi lùi, không thay chơi thử (`workflow` › Nghiệm thu).

### Đống vật chảy qua khe hẹp thì đứng thành cột, vật trên đỉnh ra trước vật ở lõi
`2026-12` · vấp 1 · đã đo · đúng với mô phỏng hạt hay vật rắn cho vật nằm dưới nhường ít hơn để đống sâu không lún
**Thấy:** dò núm theo số "độ dốc" qua hai lượt, không núm nào gỡ được mà không làm hỏng đống. Developer nhận xét về *thứ tự* (đỉnh ra trước đáy); sơn vật theo ba lớp độ cao rồi đếm lớp nào ra trước thì một lượt quét chỉ thẳng ra chỗ sai: luật "vật dưới nhường ít" nằm cả ở bước giải vận tốc lẫn bước dời vị trí tách chồng lấn, chỉ bước sau gây lỗi. Tách đều hai bên thì đáy ra trước; bù độ lún bằng thêm vòng giải và lượt tách. Khi đống lún chậm đều, một cụm ngủ rồi treo lơ lửng vì ngưỡng đánh thức cao hơn ngưỡng ngủ; số tổng không báo, chỉ ảnh thấy. **Vì:** lần nào tách chồng lấn cũng nâng vật trên lên thay vì đẩy vật dưới ra, nên lõi đứng yên và lớp mặt trượt vòng qua.
**Làm:** lỗi dòng chảy thì đo *ai đi trước* (đánh dấu theo lớp), không chỉ đo hình dạng. Một hệ số dùng ở nhiều bước giải thì thử tách riêng từng bước trước khi kết luận nó là đánh đổi. Ngưỡng đánh thức không cao hơn ngưỡng ngủ. Xem ảnh của biến thể thắng, không chỉ đọc số.

### Dò hằng của bộ giải tốn một lần recompile mỗi giá trị nên thử được ít, chốt sớm rồi bị chê lại
`2026-12` · vấp 1 · đã đo · đúng với tham số nằm trong hằng của job Burst hay nhánh logic, chưa phải config
**Thấy:** công cụ dò sửa hằng, compile, vào lại Play cho từng biến thể; hai lượt không gỡ được một lời chê. Lượt sau đưa tạm các hằng và nhánh nghi ngờ thành field, chạy cả loạt biến thể trong một lượt Play thì tách được bước gây lỗi, và thấy biến thể tốt ở một số lại hỏng số khác. **Vì:** giá mỗi phép thử cao thì chỉ thử vài điểm đơn lẻ, không thấy tác động của từng núm.
**Làm:** field tạm chỉ là đồ thí nghiệm, không phải config: compile một lần, quét, in mọi số canh cạnh nhau. Chốt thì dựng bản cuối từ git với đúng phần được chọn (gỡ tay dễ sót núm thừa), rồi đo lại chính bản cuối, vì số của bản có field tạm không phải bằng chứng cho nó.

### Mở đáy dưới đống sâu thì giữa đống đội lên thành bướu, hai bên chảy vào bên dưới
`2026-12` · vấp 1 · đã đo · đúng với mô phỏng hạt hay vật rắn cho vật nằm dưới nhường ít hơn vật nằm trên
**Thấy:** developer chê lõi đống "nặng nề". Đo tốc độ đi thật của nửa giữa so với hai bên khi mở đáy: giữa 0,76, hai bên 1,30, đỉnh cao lên; các vòng trước chỉ đo khe nhỏ vừa bị chê nên sót. Dò ma sát, trọng lực, số vòng giải, số lượt tách: không số nào gỡ được bướu mà giữ được độ lún và chi phí. **Vì:** luật "vật dưới nhường ít" giả định vật dưới đang được đỡ; vật dưới đang rơi thì luật ấy giữ vật trên lại, cả khối nhận động lượng hướng lên.
**Làm:** luật mượn giả định "có thứ đỡ" thì tắt dần khi vật dưới tự rơi, trừ lúc đang bị va mạnh; tắt cả lúc va thì đống lún (0,9) và không bao giờ ngủ khi đổ mọi khối cùng lúc, dù đổ ít khối vẫn đẹp. Đo mọi nơi vật thoát ra và cả tải lớn nhất, không chỉ chỗ vừa bị chê.

### Đo chi phí mô phỏng gọi nghìn bước trong một khung thì mỗi bước đắt lên vài lần
`2026-12` · vấp 1 · đã đo · đúng với job Burst chạy bằng `Run()` trong Editor Unity 6
**Thấy:** cùng 1 nghìn vật, `ms` mỗi bước tăng dần 1,8 → 4–18 trong một khung; nhường khung sau mỗi hai bước thì đứng ở 1,8. **Vì:** mỗi `Run()` để lại việc tới hết khung mới dọn *(suy luận)*; game thật chỉ gọi vài bước mỗi khung.
**Làm:** script đo nhường khung đều; số từ vòng lặp kín chỉ dùng so hai bản, không dùng làm chi phí thật.

### Thu hẹp vòng cộng dồn cho ít phần tử hơn mà job chậm đi
`2026-12` · vấp 1 · đã đo · đúng với Burst, vòng `a[i] += a[i - 1]` trên `NativeArray`
**Thấy:** đếm và cộng dồn ít ô hơn mà khâu sắp xếp 0,11 → 0,30 ms; đổi sang biến tổng chạy thì 0,08 ms, kết quả trùng từng bit. **Vì:** trình biên dịch thôi giữ `a[i - 1]` trong thanh ghi, mỗi vòng chờ đọc lại ô vừa ghi *(suy luận)*.
**Làm:** cộng dồn bằng biến cục bộ; mỗi tối ưu đo riêng từng cái, ít phép tính hơn chưa chắc nhanh hơn.
