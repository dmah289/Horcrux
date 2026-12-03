# data-integrity — kinh nghiệm

### Event bắn lúc boot của lượt cài mới thiếu user id trên bảng phân tích
`2026-12` · vấp 1 · suy luận · đúng với user id lấy từ SDK attribution (Adjust adid) rồi đặt bằng Firebase `SetUserId`
**Thấy:** event đầu tiên (mở app lần đầu, xếp nhóm lúc boot) không có cột `user_id`, event sau thì có. **Vì:** id của SDK attribution chỉ về sau phản hồi phiên đầu từ server (iOS: sau consent), muộn hơn boot; hết hạn chờ mà gọi `SetUserId(null)` thì còn xoá id tới hết phiên.
**Làm:** event cần id giữ trong hàng sau **một cổng** do chính chỗ đặt user id mở (đặt xong hoặc hết hạn); hai bộ đếm riêng thì lệch, event đi trước id · hết hạn không đặt null, chờ tiếp ở nền · bản ghi chụp giá trị lúc xảy ra, không đọc lúc gửi · event chỉ một lần mà còn trong hàng thì cờ nợ lưu máy, ghi đĩa ngay để phiên sau gửi bù. Hệ dựng sẵn cơ chế này: `Plans/Horcrux_Analytics_Plan.md` › GĐ3.

### Spec đòi trường `user_id` trên event Firebase
`2026-12` · vấp 1 · đọc tài liệu · đúng với Firebase Analytics
**Thấy:** spec tracking hay team data đòi "user_id" như tham số hay user property. **Vì:** `user_id` là tên user property Firebase giữ riêng, `SetUserProperty("user_id", …)` bị bỏ im lặng; user id đặt bằng `SetUserId`, ra BigQuery là cột `user_id` của mọi event sau lúc đặt, không phải tham số.
**Làm:** đặt bằng `SetUserId`; ghi `Giả định (cần xác nhận)` rằng cột đó là thứ team data cần; muốn thêm tham số trùng tên vào event thì hỏi trước.

### Event mang ngữ cảnh (nơi mở, nguồn) của lần trước hoặc mặc định của màn đích
`2026-12` · vấp 2 · đã đo · đúng với ngữ cảnh event giữ ở biến static do nơi mở màn đặt
**Thấy:** event gửi placement, nguồn mở của lần mở trước; mở cùng màn từ một lối mới thì mang giá trị cũ; một property "hiện tại" xuất hiện như tham số ở event không đặt nó. **Vì:** ngữ cảnh là state sống do *một số* lối vào đặt, không lối nào xoá khi rời màn, và event đọc nó lúc gửi thay vì chụp ở lối vào (`data-integrity` › Cách đạt); màn đích gửi show muộn hơn lối mở (chờ anim, trễ) mà tự đặt mặc định thì đè giá trị lối mở vừa đặt; snapshot event bằng reflection đọc cả property static nên state chung lọt vào mọi event cùng type.
**Làm:** grep mọi lối mở màn (nút, popup, HUD, luồng tự mở) — mỗi lối đặt *yêu cầu*, show của màn dùng một lần rồi xoá, mặc định chỉ khi không có yêu cầu; event sau show (bấm, kết quả mua về muộn) chụp ngữ cảnh từ show, không đọc static; snapshot chỉ đọc property `Public | Instance`, test snapshot kiểm vế *không có khoá* cho property static. Trên máy: mở cùng màn từ hai lối liền nhau, so tham số bằng DeviceProbe `timeline`. Đang nâng ① sửa gốc: `Plans/Horcrux_Analytics_Plan.md` › GĐ7 (`OpenContext<T>`); dự án chuyển sang bản gõ xong thì xoá khối.

### Event kết thúc không gửi dù event bắt đầu có
`2026-12` · vấp 1 · đã đo · đúng với Unity, event kết thúc gửi từ `OnDisable`
**Thấy:** có `start`, `show` khi mở màn, đóng màn không có `end`. **Vì:** `OnDisable` do `SetActive(false)` chạy khi `activeSelf` đã là false, nên guard `if (gameObject.activeSelf)` trong đó không bao giờ đúng.
**Làm:** không guard bằng `activeSelf`, `activeInHierarchy` trong `OnDisable`; cần biết màn đã mở thật chưa thì dùng cờ riêng bật lúc gửi event bắt đầu.

### Cùng một khoá định danh mang hai giá trị ở hai event
`2026-12` · vấp 1 · đã đo · đúng với khoá có ở nhiều event (product_id, SKU, id level)
**Thấy:** cùng một lần bấm, event này gửi SKU, event kia gửi chuỗi khác; hoặc mọi thẻ hàng dựng từ biến thể prefab gửi cùng tên của thẻ gốc. **Vì:** mỗi event lấy từ một nguồn; ô nhập tay trên prefab trôi khỏi cấu hình gốc, biến thể kế thừa ô của gốc khi không ai ghi đè. **Làm:** khoá định danh lấy từ đúng một nguồn (cấu hình của món hàng), bỏ ô nhập tay song song; kiểm bằng ghép hai event của cùng thao tác theo giờ trong `timeline`.

### Phần UI dùng lại ở nhiều màn gửi cùng một ngữ cảnh ở mọi màn
`2026-12` · vấp 1 · đã đo · đúng với ngữ cảnh (màn, placement) khai thành ô trên prefab lồng hay prefab dùng chung
**Thấy:** nút đóng, nút mở cửa hàng có ở nhiều màn đều gửi placement của màn đầu tiên người ta gắn. **Vì:** ngữ cảnh là thuộc tính của màn chứa, nhưng khai trên phần dùng chung; prefab lồng mang giá trị đó tới mọi màn.
**Làm:** màn khai ngữ cảnh một lần trên gốc của nó (component qua interface); phần dùng chung tìm lên cha lúc gửi, ô riêng chỉ để ghi đè; màn đổi ngữ cảnh theo trạng thái (tab) thì component đọc trạng thái đó. Gửi trước handler của cú bấm, vì handler đổi tab, đóng màn thì event đọc ra màn mới (chụp lúc xảy ra: `data-integrity` › Cách đạt). Máy canh: test EditMode duyệt mọi prefab màn, gọi đúng hàm tìm ngữ cảnh runtime dùng, tìm cả cha đang tắt (`GetComponentInParent<T>(true)`) để soát nút ẩn sẵn; bỏ component ngữ cảnh khỏi màn thì test phải đỏ.

### Sổ nhận–dùng tài nguyên có số dư nhảy hoặc lượt dùng thiếu ngữ cảnh ván
`2026-12` · vấp 1 · đã đo · đúng với event in/out kèm số dư sau (booster, vật phẩm, tiền tệ)
**Thấy:** event out phát trong hàm trừ kho mang nhãn chung ("use") mà không có level, lần chơi, bước; lượt dùng miễn phí (tut, hồi sinh) đi đường riêng không chạm kho nên có lượt dùng mà sổ không ghi, hoặc `balance_after` của hai event liền nhau không khớp `value`. **Vì:** hàm kho chỉ biết số, không biết ván; lượt miễn phí không qua cửa ghi.
**Làm:** in phát ở cửa ghi kho (mọi nguồn cộng qua đó, `balance_after` đọc sau khi ghi); out phát ở chỗ dùng có ngữ cảnh ván, kho thôi phát chiều trừ để không trùng; lượt miễn phí ghi in quà rồi trừ như lượt thường, kho không đổi mà sổ liền mạch (đổi dữ liệu ghi ra nên hỏi developer trước). Khảo sát bằng bảng mọi chỗ số dư đổi (`workflow` memory), mỗi dòng ghi rõ gửi in, out hay cố ý không gửi.

### Event của spec giao cho SDK bên thứ ba gửi
`2026-12` · vấp 1 · đã đo · đúng với SDK quảng cáo, attribution tự gửi event analytics bằng lời gọi Firebase của chính nó
**Thấy:** chốt "event X để SDK lo" rồi QA báo thiếu một action, tên khoá khác spec, khoá spec đòi không có; event đó không qua filter, chống gian lận, kiểm hợp đồng của cửa ghi game. **Vì:** SDK gửi bộ action, tên khoá cố định của nó, có chỗ gọi thẳng `FirebaseAnalytics.LogEvent`; quyết định ghi theo tên event nên action SDK không có rơi khỏi cả hai bên.
**Làm:** lúc chốt, dựng bảng *action của spec → SDK có gửi không (file:dòng trong package cache) → khoá lệch*; action SDK không có thì game tự gửi cùng tên event, khoá theo spec, tài liệu module ghi chủ từng action; khoá SDK gửi lệch chỉ sửa được ở nhà SDK hoặc nhúng package — nêu cho developer, vá ở cổng game theo tên nội bộ của SDK thì nâng gói là vỡ im lặng.
