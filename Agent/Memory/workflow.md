# workflow — kinh nghiệm

### Giá trị gửi cho bên phân tích suy từ code bị sửa lại sau khi đã làm
`2026-12` · vấp 1 · đã đo · đúng với spec chỉ có tên trường và mô tả một dòng (tracking, báo cáo, export)
**Thấy:** developer sửa định nghĩa số đếm, mốc tính thời lượng sau khi đã làm. **Vì:** code có nhiều số *gần đúng* (bộ đếm nội bộ, các đồng hồ khác nhau). Nhãn phân loại một kịch bản một giá trị: `data-integrity` › Cách đạt.
**Làm:** khảo sát trước bằng bảng *mọi chỗ giá trị đổi → hướng → nhãn đang gửi*, kể cả cheat, khôi phục, code không còn ai gọi, để câu hỏi chỉ vào dòng cụ thể; neo mỗi trường vào thứ người chơi thấy trên màn hoặc một sự kiện gọi tên được; hỏi trước khi code: đếm gồm gì · thời lượng từ đâu tới đâu, trừ gì (nền, quảng cáo, popup) · giá trị 0, nhóm cheat có gửi không · nguồn chỉ phát khi trạng thái đổi thì ca có input mới mà trạng thái giữ nguyên (rơi về mặc định) có gửi không · thứ spec có mà game không có thì bỏ hay giữ.

### Script sửa vài dòng mà git báo đổi cả file
`2026-12` · vấp 1 · đã đo · đúng với Python trên Windows
**Thấy:** diff phủ toàn bộ file sau một lần sửa nhỏ bằng script. **Vì:** đọc rồi ghi ở chế độ văn bản mặc định đổi CRLF thành LF và bỏ BOM.
**Làm:** đọc, ghi nhị phân hoặc `newline=""`, giữ BOM (`utf-8-sig`) khi file có; sửa ít dòng thì dùng công cụ Edit.

### Cảnh báo "key remote đặt giá trị X thì SDK hỏng" dựa trên giá trị thấy trên console
`2026-12` · vấp 1 · đã đo · đúng với SDK bên thứ ba đọc remote qua cổng provider của chính nó (service locator, adapter)
**Thấy:** đường code hỏng có thật khi key mang giá trị X, giá trị X có trên console, nhưng build hiện tại không chạm được đường đó. **Vì:** SDK chỉ đọc key khi dự án đăng ký provider cho cổng remote của SDK; thiếu thì SDK dùng mặc định, chỉ để lại một dòng log lúc đọc. Giá trị trên console không chứng minh code nào đọc nó.
**Làm:** trước khi lần hậu quả, lần đường đọc: SDK lấy key qua đâu · provider có ai cài và đăng ký không (grep cả `Assets` lẫn package cache) · đọc một lần lúc khởi tạo hay mỗi lần dùng. Kết luận tách hai ý: *đường hỏng có thật* và *bản hiện tại có chạm được không*. Lỗi tiềm ẩn thì đặt `LogError` ở mốc sau khi SDK đã đọc (kiểm lúc dựng service là quá sớm), và ghi vào tài liệu module.

### QA báo event thiếu tham số hoặc thiếu action
`2026-12` · vấp 3 · đã đo · đúng với event analytics có spec tham số, gửi qua Firebase
**Thấy:** QA báo event thiếu khoá X hay thiếu một action; sửa theo câu chữ báo cáo thì sửa nhầm chỗ, hoặc hứa sửa thứ game không chạm được. **Vì:** một dòng báo cáo gộp nhiều gốc: bộ kiểm của QA đòi hợp tham số mọi action cho cả event trong khi spec không khai X cho action đó · spec đòi giá trị chưa tồn tại lúc event xảy ra (vị trí hiển thị lúc tải trước quảng cáo) · event do SDK bên thứ ba gửi thẳng (`data-integrity` memory) · **Firebase bỏ khoá vi phạm giới hạn** (tên 40, 25 tham số, chuỗi 100 ký tự): event còn, mang `firebase_error` = mã, `error_value` = tên khoá, `error_length` = độ dài thật; code có gửi, test snapshot dùng giá trị mẫu ngắn nên xanh · code thiếu thật.
**Làm:** trước khi sửa, đếm theo nhóm (DeviceProbe › Kiểm event analytics: `timeline --keys`; khối `FIREBASE BỎ DỮ LIỆU` của `timeline`, `events` dịch mã lỗi), build cũ có thiếu không, grep tên event và action ở cả `Assets` lẫn package cache để biết ai gửi; mỗi lỗi một dòng *nguyên nhân · bằng chứng (file:dòng, giờ log) · loại: code thiếu / spec đòi thứ không có / SDK ngoài tầm · ai quyết*. Chỉ loại code thiếu sửa ngay; loại khác trả QA một dòng kèm đề xuất sửa spec hay báo nhà SDK, ghi vào dấu hiệu hỏng của tài liệu module. Có `firebase_error` thì lần nguồn ra chuỗi dài `error_length` rồi đổi sang định danh ngắn đúng nghĩa, không cắt cụt — Unity IAP 5 trên Google Play: `order.Info.TransactionID` là purchaseToken (~140–150 ký tự), mã đơn `GPA.…` là `GooglePlayReceipt.orderID` trong kết quả `CrossPlatformValidator.Validate`. Đang nâng ① sửa gốc: cổng ghi kiểm giới hạn, từ chối kèm `LogError` (`Plans/Horcrux_Analytics_Plan.md`); dự án chuyển sang thì bỏ ý Firebase khỏi khối.

### Test EditMode `Assert.AreSame` hai Object Unity đỏ dù cùng một asset
`2026-12` · vấp 1 · đã đo · đúng với object lấy lại qua property của engine (`renderer.sharedMaterial`) sau khi tạo asset
**Thấy:** `AreSame(source, renderer.sharedMaterial)` đỏ, thông báo in hai tên giống nhau; `GetInstanceID()` hai bên bằng nhau. **Vì:** engine có thể trả wrapper C# khác cho cùng object native; `AreSame` so tham chiếu C#.
**Làm:** so Object Unity bằng `AreEqual` trên `GetInstanceID()` (hoặc `==` của Unity), không `AreSame`.
