# data-integrity — kinh nghiệm

### Event bắn lúc boot của lượt cài mới thiếu `user_id` trên bảng phân tích
`2026-12` · vấp 1 · suy luận · đúng với `user_id` lấy từ SDK attribution rồi gắn qua `SetUserId`
**Thấy:** event đầu phiên cài mới thiếu `user_id`. **Vì:** SDK attribution trả id sau phản hồi mạng/consent, trễ hơn boot.
**Làm:** chặn event cần id sau **một cổng duy nhất** do chủ đặt `user_id` mở (có id hoặc hết hạn; hết hạn không gán `null` — `data-integrity` › tra cứu › Tracking); event một-lần đang chờ phải ghi cờ nợ xuống đĩa ngay.

### Event mang ngữ cảnh mở màn của lần trước hoặc bị màn đích ghi đè mặc định
`2026-12` · vấp 2 · đã đo · đúng với placement giữ ở biến static hoặc gán muộn sau anim
**Thấy:** mở màn từ lối mới nhưng gửi placement cũ, hoặc reflection quét lẫn property static. **Vì:** biến static không xoá sau khi tiêu thụ, màn show trễ đè mặc định và thiếu cờ lọc `Instance`.
**Làm:** tiêu thụ một lần rồi xoá ngay, quản màn chồng bằng ngăn xếp và chỉ quét `Public | Instance`.

### Ô định danh hay ngữ cảnh tracking gắn cứng trên prefab con, variant gửi sai giá trị
`2026-12` · vấp 1 · đã đo · đúng với SKU, `product_id` hoặc placement đặt trên prefab lồng/variant
**Thấy:** cùng cú bấm gửi hai SKU lệch nhau hoặc nút dùng chung luôn gửi placement màn đầu. **Vì:** ô nhập tay trên variant trôi khỏi config gốc và ngữ cảnh màn bị gắn cứng vào prefab con.
**Làm:** đọc SKU từ một config gốc duy nhất; đặt ngữ cảnh ở gốc màn cho con tra qua `GetComponentInParent<T>(true)` kèm test EditMode.

### Sổ nhận–dùng tài nguyên nhảy số dư hoặc mất ngữ cảnh màn chơi ở lượt miễn phí
`2026-12` · vấp 1 · đã đo · đúng với cặp event in/out tài nguyên kèm `balance_after`
**Thấy:** event trừ kho thiếu thông tin ván chơi, còn lượt miễn phí đi vòng ngoài kho làm đứt chuỗi `balance_after`. **Vì:** kho không biết ngữ cảnh ván và nhánh miễn phí bỏ qua cửa ghi.
**Làm:** phát `in` tại cửa cộng kho, phát `out` tại điểm tiêu thụ có ngữ cảnh ván; lượt miễn phí ghi đủ cặp `in` quà + `out` tiêu thụ (`data-integrity` › tra cứu › Spec tracking).

### Đổi chuỗi nhãn tracking theo spec làm hỏng logic nhận diện trong gameplay
`2026-12` · vấp 1 · đã đo · đúng với chuỗi placement vừa gửi analytics vừa dùng so sánh trong game
**Thấy:** đổi nhãn placement theo spec làm gameplay không nhận ra thưởng thắng màn. **Vì:** dùng chung một hằng chuỗi cho cả tracking ngoài lẫn điều khiển logic trong.
**Làm:** tách định danh logic gameplay khỏi nhãn tracking và quy tên gửi đi về một hàm ánh xạ duy nhất.

### Tập người chơi A/B lẫn cả bản build cũ và ca fetch trễ bị khoá cứng vào mặc định
`2026-11` · vấp 1 · suy luận · đúng với cờ Remote Config chọn nội dung mới hoặc chốt một lần lúc cài
**Thấy:** số liệu nhóm thử bị pha loãng bởi người chơi chạy mặc định asset. **Vì:** bản cũ thiếu nội dung mới vẫn lọt nhóm chia và ca mạng chậm phiên đầu chốt chết giá trị lưới đỡ vào save.
**Làm:** lọc experiment theo bản app tối thiểu, đối chiếu asset lưới đỡ với console trước build và chốt rõ chiến lược khi cờ một-lần fetch trễ ở phiên đầu.

### Cảnh báo lỗi từ giá trị trên console Remote Config dù code thực tế chưa nối cổng đọc
`2026-12` · vấp 1 · đã đo · đúng với SDK bên thứ ba đọc cấu hình qua provider đăng ký rời
**Thấy:** báo động nhầm vì giá trị trên console trùng nhánh lỗi của SDK trong khi app không hề đọc nó. **Vì:** dự án chưa đăng ký remote provider cho SDK nên luôn chạy mặc định nội bộ.
**Làm:** lần trọn đường đăng ký provider trước khi kết luận; tách bạch *nhánh lỗi có trong code* với *build hiện tại có nối tới không*.

### Script chuyển đổi dữ liệu idempotent bỏ qua luôn bước sửa mới khi chạy lại trên bản đã chuyển
`2026-12` · vấp 1 · đã đo · đúng với script migrate bỏ qua bản ghi đã mang dấu định dạng mới
**Thấy:** thêm logic mới vào script migrate rồi chạy trên bản nháp đã chuyển trước đó thì báo `0 thay đổi`. **Vì:** cờ idempotent chặn luôn phần sửa vừa thêm.
**Làm:** mỗi lần sửa script migrate phải khôi phục dữ liệu thử về bản gốc chưa chuyển rồi chạy lại từ đầu.

### Bản ghi tự điền giá trị gần nhất khi không rõ nguồn, làm việc sau tin như số đã đo
`2026-12` · vấp 1 · đã đo · đúng với script tự ghi nhật ký/biên bản đo
**Thấy:** thiếu phiên bản, script tự chép từ bản ghi kề trước làm bước so sau tin nhầm là cùng phiên bản. **Vì:** điền mặc định xoá mất ranh giới giữa dữ kiện thật và giá trị suy đoán.
**Làm:** thiếu nguồn xác nhận thì ghi `null`; phép so có vế `null` phải trả `"chưa rõ"`.

### Mục mới sinh trùng lại định danh của mục cũ đã xoá nên thừa kế nhầm lịch sử cũ
`2026-12` · vấp 1 · đã đo · đúng với id tự sinh vừa làm tên thư mục vừa làm khoá trong sổ lịch sử
**Thấy:** mục mới nhận lại id của thư mục đã xoá nên bị sổ chung coi là "đã duyệt xong". **Vì:** hàm cấp id chỉ kiểm thư mục trên đĩa mà bỏ qua khoá từng ghi trong sổ.
**Làm:** cấp id mới phải tránh cả mọi khoá trong sổ lịch sử, và bên đọc kiểm dấu hoàn tất ngay trên dữ liệu hiện tại.

### Thêm trường phân chủ vào sổ chung làm mất hàng của bên ghi cũ khi trống nghĩa là "của chung"
`2026-12` · vấp 1 · đã đo · đúng với sổ nhiều nơi ghi coi trường chủ để trống là hàng chung
**Thấy:** sót một bên ghi chưa điền trường chủ làm bên đọc khác gom nhầm và xoá mất hàng. **Vì:** giá trị trống hợp lệ nên không phân biệt được "của chung" với "quên điền".
**Làm:** ép mọi bên ghi khai chủ tường minh (test đỏ khi trống), điền bù dữ liệu trên đĩa và áp đủ commit vá sau mốc mất khi khôi phục từ git.
