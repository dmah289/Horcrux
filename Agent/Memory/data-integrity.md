# data-integrity — kinh nghiệm

### Event bắn lúc boot của lượt cài mới thiếu user id trên bảng phân tích
`2026-12` · vấp 1 · suy luận · đúng với user id lấy từ SDK attribution (Adjust adid) rồi đặt bằng Firebase `SetUserId`
**Thấy:** event đầu tiên (mở app lần đầu, xếp nhóm lúc boot) không có cột `user_id`, event sau thì có. **Vì:** id của SDK attribution chỉ về sau phản hồi phiên đầu từ server (iOS: sau consent), muộn hơn boot.
**Làm:** event cần id giữ trong hàng sau **một cổng** do chính chỗ đặt user id mở (đặt xong hoặc hết hạn); hai bộ đếm riêng thì lệch, event đi trước id · hết hạn không đặt null (`data-integrity` › tra cứu › Tracking), chờ tiếp ở nền · event chỉ một lần mà còn trong hàng thì cờ nợ lưu máy, ghi đĩa ngay để phiên sau gửi bù. Hệ dựng sẵn cơ chế này: `Plans/Horcrux_Analytics_Plan.md` › GĐ3.

### Event mang ngữ cảnh (nơi mở, nguồn) của lần trước hoặc mặc định của màn đích
`2026-12` · vấp 2 · đã đo · đúng với ngữ cảnh event giữ ở biến static do nơi mở màn đặt
**Thấy:** event gửi placement, nguồn mở của lần mở trước; mở cùng màn từ lối mới thì mang giá trị cũ; một property "hiện tại" lọt làm tham số ở event không đặt nó. **Vì:** ngữ cảnh là state sống do *một số* lối vào đặt, không lối nào xoá, event đọc lúc gửi thay vì chụp ở lối vào; màn đích show muộn (chờ anim) mà tự đặt mặc định thì đè giá trị lối mở; snapshot bằng reflection đọc cả property static.
**Làm:** grep mọi lối mở màn (nút, popup, HUD, luồng tự mở): mỗi lối đặt *yêu cầu*, show dùng một lần rồi xoá, mặc định chỉ khi không có yêu cầu; event sau show chụp ngữ cảnh từ show; màn chồng được lên nhau thì "màn đang mở" là danh sách, đóng thì bỏ đúng phần tử của mình, đọc phần tử cuối; snapshot chỉ đọc `Public | Instance`, test kiểm vế *không có khoá*. Trên máy: mở cùng màn từ hai lối liền nhau, so tham số bằng DeviceProbe `timeline`. Đang nâng ① sửa gốc: `Plans/Horcrux_Analytics_Plan.md` › GĐ7 (`OpenContext<T>`); dự án chuyển sang bản gõ xong thì xoá khối.

### Cùng một khoá định danh mang hai giá trị ở hai event
`2026-12` · vấp 1 · đã đo · đúng với khoá có ở nhiều event (product_id, SKU, id level)
**Thấy:** cùng một lần bấm, event này gửi SKU, event kia gửi chuỗi khác; hoặc mọi thẻ hàng dựng từ biến thể prefab gửi cùng tên của thẻ gốc. **Vì:** mỗi event lấy từ một nguồn; ô nhập tay trên prefab trôi khỏi cấu hình gốc, biến thể kế thừa ô của gốc khi không ai ghi đè. **Làm:** khoá định danh lấy từ đúng một nguồn (cấu hình của món hàng), bỏ ô nhập tay song song; kiểm bằng ghép hai event của cùng thao tác theo giờ trong `timeline`.

### Phần UI dùng lại ở nhiều màn gửi cùng một ngữ cảnh ở mọi màn
`2026-12` · vấp 1 · đã đo · đúng với ngữ cảnh (màn, placement) khai thành ô trên prefab lồng hay prefab dùng chung
**Thấy:** nút đóng, nút mở cửa hàng có ở nhiều màn đều gửi placement của màn đầu tiên người ta gắn. **Vì:** ngữ cảnh thuộc màn chứa nhưng khai trên phần dùng chung; prefab lồng mang giá trị đó tới mọi màn.
**Làm:** màn khai ngữ cảnh một lần trên gốc (component qua interface), phần dùng chung tìm lên cha lúc gửi, ô riêng chỉ để ghi đè; màn đổi ngữ cảnh theo trạng thái (tab) thì component đọc trạng thái đó. Gửi trước handler của cú bấm (handler đổi tab, đóng màn). Máy canh: test EditMode duyệt mọi prefab màn bằng đúng hàm tìm runtime dùng, `GetComponentInParent<T>(true)` để soát cả nút ẩn; bỏ component ngữ cảnh thì test phải đỏ.

### Sổ nhận–dùng tài nguyên có số dư nhảy hoặc lượt dùng thiếu ngữ cảnh ván
`2026-12` · vấp 1 · đã đo · đúng với event in/out kèm số dư sau (vật phẩm, tiền tệ)
**Thấy:** event out phát trong hàm trừ kho mang nhãn chung ("use") mà không có level, lần chơi, bước; lượt dùng miễn phí (tut, hồi sinh) đi đường riêng không chạm kho nên có lượt dùng mà sổ không ghi, hoặc `balance_after` của hai event liền nhau không khớp `value`. **Vì:** hàm kho chỉ biết số, không biết ván; lượt miễn phí không qua cửa ghi.
**Làm:** in phát ở cửa ghi kho (mọi nguồn cộng qua đó, `balance_after` đọc sau khi ghi); out phát ở chỗ dùng có ngữ cảnh ván, kho thôi phát chiều trừ để không trùng; lượt miễn phí ghi in quà rồi trừ như lượt thường, kho không đổi mà sổ liền mạch. Khảo sát bằng bảng mọi chỗ số dư đổi (`data-integrity` › tra cứu › Spec tracking), mỗi dòng ghi rõ gửi in, out hay cố ý không gửi.

### Đổi chuỗi gửi tracking theo spec làm lệch event khác hoặc logic của game
`2026-12` · vấp 1 · đã đo · đúng với nhãn (placement, nguồn, tên vật) dựng bằng chuỗi ở call site
**Thấy:** một hằng vừa là placement quảng cáo vừa là placement giao dịch tiền tệ (hai event, hai hợp đồng); ví nhận ra phần thưởng thắng bằng cách so placement với một chuỗi; cùng một vật mà hai event gửi tên khác hoa thường (`ToString()` enum và hàm ánh xạ). **Vì:** chuỗi tracking vừa là nhãn gửi đi vừa là khoá so sánh, rải ở call site; đổi một bên thì compile không bắt, test snapshot của event đang sửa vẫn xanh.
**Làm:** trước khi đổi nhãn, grep mọi chỗ đọc chuỗi đó (so sánh, `switch`, event khác); hai hợp đồng thì tách hằng; logic phải nhận ra nhãn thì bên gửi và bên so dùng chung một hằng có tên; tên vật lấy từ một hàm ánh xạ tracking duy nhất. Spec bỏ, gộp trường hay đổi nhóm: dựng lại cột bộ nhãn (`data-integrity` › tra cứu › Spec tracking).

### Nhóm thử hay tập user lẫn người chơi đang chạy bản mặc định
`2026-11` · vấp 1 · suy luận · đúng với giá trị remote chọn nội dung hay quyết một lần rồi lưu save, Firebase Remote Config và A/B Testing
**Thấy:** remote chọn một nội dung trong build (bộ level, bảng cấu hình) hoặc quyết một thứ lưu vào save ở phiên đầu (tập user mặc định), chạy đúng trong Editor, nhưng số liệu nhóm lẫn người chơi bản mặc định. **Vì:** build cũ thiếu nội dung mới nên rơi về mặc định mà vẫn được tính vào nhóm · phiên đầu fetch trễ thì chạy giá trị asset (`data-integrity` › tra cứu › Tracking): giá trị chỉ chọn nội dung thì áp từ phiên sau, giá trị **quyết một lần rồi lưu** thì khoá user vào bản asset mãi mãi.
**Làm:** giá trị lưới đỡ trong asset khớp console (so bằng tool diff remote config trước build) · thứ quyết một lần mà đọc remote thì nêu ca fetch trễ phiên đầu cho developer chọn: chấp nhận, nới hạn chờ phiên đầu, hay quyết lại khi quyết định cũ đứng trên giá trị asset · experiment lọc theo phiên bản app có nội dung · kiểm nhanh bằng cheat hoặc xoá dữ liệu app (`workflow` › tra cứu › Đối chiếu).

### Cảnh báo "key remote đặt giá trị X thì SDK hỏng" dựa trên giá trị thấy trên console
`2026-12` · vấp 1 · đã đo · đúng với SDK bên thứ ba đọc remote qua cổng provider của chính nó (service locator, adapter)
**Thấy:** đường code hỏng có thật khi key mang giá trị X, giá trị X có trên console, nhưng build hiện tại không chạm được đường đó. **Vì:** SDK chỉ đọc key khi dự án đăng ký provider cho cổng remote của SDK; thiếu thì SDK dùng mặc định, chỉ để lại một dòng log lúc đọc. Giá trị trên console không chứng minh code nào đọc nó.
**Làm:** trước khi lần hậu quả, lần đường đọc: SDK lấy key qua đâu · provider có ai cài và đăng ký không (grep cả `Assets` lẫn package cache) · đọc một lần lúc khởi tạo hay mỗi lần dùng. Kết luận tách hai ý: *đường hỏng có thật* và *bản hiện tại có chạm được không*. Lỗi tiềm ẩn thì đặt `LogError` ở mốc sau khi SDK đã đọc (kiểm lúc dựng service là quá sớm), và ghi vào tài liệu module.

### Bài kiểm giết tiến trình giữa lúc ghi xanh, mà tiến trình con đã chết vì lỗi khác trước khi ghi
`2026-12` · vấp 1 · đã đo · đúng với bài kiểm "ghi trọn hoặc không gì cả" chạy bên ghi ở tiến trình con rồi giết nó
**Thấy:** script con viết trong chuỗi của file test có `\n` chưa thoát, con dừng ở `SyntaxError`; dữ liệu còn nguyên như trước nên phép so "sau khi giết = trước khi ghi" đúng. Chỉ lộ vì một ca khác mở file nhật ký chưa từng được tạo. **Vì:** chưa ghi gì và đã khôi phục đúng để lại cùng một trạng thái.
**Làm:** con tự thoát bằng một mã riêng ngay tại điểm giết (`os._exit(9)`); test đỏ kèm stderr khi mã khác mã đó. Giết ở mọi điểm ghi, và đối chứng bỏ bước khôi phục phải để lại dữ liệu dở. Giả lỗi thì vá hàm của module đang kiểm, không vá hàm hệ thống (`os.write`): bộ chạy có ghi vết cũng gọi nó, ca chạy một mình thì xanh, chạy cả bộ thì chết.

### Script chuyển đổi dữ liệu chạy lại được, sửa thêm một bước rồi chạy lại thì dữ liệu không đổi
`2026-12` · vấp 1 · đã đo · đúng với script chuyển format bỏ qua phần đã chuyển để chạy lại không hỏng
**Thấy:** thêm một bước vào script, chạy lại trên bản chép đã chuyển từ lượt trước: 0 thay đổi, mã 0; đọc như "không ca nào cần bước mới", trong khi 7 dòng cần. **Vì:** điều kiện bỏ qua phần đã chuyển cũng bỏ qua bước mới. **Làm:** mỗi lần sửa script thì trả bản chép về gốc bằng một lệnh rồi chuyển lại từ đầu; lượt chạy thứ hai chỉ để chứng minh 0 thay đổi. Số trình duyệt lấy từ lượt chạy từ gốc.
