# data-integrity — kinh nghiệm

### Event bắn lúc boot của lượt cài mới thiếu user id trên bảng phân tích
`2026-12` · vấp 1 · suy luận · đúng với user id lấy từ SDK attribution (Adjust adid) rồi đặt bằng Firebase `SetUserId`
**Thấy:** event đầu tiên (mở app lần đầu, xếp nhóm lúc boot) không có cột `user_id`, event sau thì có. **Vì:** id của SDK attribution chỉ về sau phản hồi phiên đầu từ server (iOS: sau consent), muộn hơn boot; hết hạn chờ mà gọi `SetUserId(null)` thì còn xoá id tới hết phiên.
**Làm:** event cần id giữ trong hàng sau **một cổng** do chính chỗ đặt user id mở (đặt xong hoặc hết hạn); hai bộ đếm riêng thì lệch, event đi trước id · hết hạn không đặt null, chờ tiếp ở nền · bản ghi chụp giá trị lúc xảy ra, không đọc lúc gửi · event chỉ một lần mà còn trong hàng thì cờ nợ lưu máy, ghi đĩa ngay để phiên sau gửi bù. Hệ dựng sẵn cơ chế này: `Plans/Horcrux_Analytics_Plan.md` › GĐ3.

### Spec đòi trường `user_id` trên event Firebase
`2026-12` · vấp 1 · đọc tài liệu · đúng với Firebase Analytics
**Thấy:** spec tracking hay team data đòi "user_id" như tham số hay user property. **Vì:** `user_id` là tên user property Firebase giữ riêng, `SetUserProperty("user_id", …)` bị bỏ im lặng; user id đặt bằng `SetUserId`, ra BigQuery là cột `user_id` của mọi event sau lúc đặt, không phải tham số.
**Làm:** đặt bằng `SetUserId`; ghi `Giả định (cần xác nhận)` rằng cột đó là thứ team data cần; muốn thêm tham số trùng tên vào event thì hỏi trước.

### Event mang ngữ cảnh (nơi mở, nguồn) của lần trước
`2026-12` · vấp 1 · đã đo · đúng với ngữ cảnh event giữ ở biến static do nơi mở màn đặt
**Thấy:** event gửi placement, nguồn mở của lần mở trước; mở cùng màn từ một lối mới thì mang giá trị cũ; một property "hiện tại" xuất hiện như tham số ở event không đặt nó. **Vì:** ngữ cảnh là state sống do *một số* lối vào đặt, không lối nào xoá khi rời màn, và event đọc nó lúc gửi thay vì chụp ở lối vào (`data-integrity` › Cách đạt); snapshot event bằng reflection đọc cả property static nên state chung lọt vào mọi event cùng type.
**Làm:** grep mọi lối mở màn (nút, popup, HUD, luồng tự mở) — mỗi lối đặt đủ ngữ cảnh, rời màn thì xoá; snapshot chỉ đọc property `Public | Instance`, test snapshot kiểm vế *không có khoá* cho property static. Trên máy: mở cùng màn từ hai lối liền nhau, so tham số bằng DeviceProbe `timeline`.

### Event kết thúc không gửi dù event bắt đầu có
`2026-12` · vấp 1 · đã đo · đúng với Unity, event kết thúc gửi từ `OnDisable`
**Thấy:** có `start`, `show` khi mở màn, đóng màn không có `end`. **Vì:** `OnDisable` do `SetActive(false)` chạy khi `activeSelf` đã là false, nên guard `if (gameObject.activeSelf)` trong đó không bao giờ đúng.
**Làm:** không guard bằng `activeSelf`, `activeInHierarchy` trong `OnDisable`; cần biết màn đã mở thật chưa thì dùng cờ riêng bật lúc gửi event bắt đầu.

### Cùng một khoá định danh mang hai giá trị ở hai event
`2026-12` · vấp 1 · đã đo · đúng với khoá có ở nhiều event (product_id, SKU, id level)
**Thấy:** cùng một lần bấm, event này gửi SKU, event kia gửi chuỗi khác. **Vì:** mỗi event lấy từ một nguồn; ô nhập tay trên prefab trôi khỏi cấu hình gốc. **Làm:** khoá định danh lấy từ đúng một nguồn (cấu hình của món hàng), bỏ ô nhập tay song song; kiểm bằng ghép hai event của cùng thao tác theo giờ trong `timeline`.
