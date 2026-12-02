# workflow — kinh nghiệm

### Giá trị gửi cho bên phân tích suy từ code bị sửa lại sau khi đã làm
`2026-12` · vấp 1 · đã đo · đúng với spec chỉ có tên trường và mô tả một dòng (tracking, báo cáo, export)
**Thấy:** developer sửa định nghĩa số đếm, mốc tính thời lượng, hoặc đọc một đề xuất thành nhiều giá trị cho cùng kịch bản. **Vì:** code có nhiều số *gần đúng* (bộ đếm nội bộ, các đồng hồ khác nhau); đề xuất viết văn xuôi liệt kê nhiều giá trị.
**Làm:** khảo sát trước bằng bảng *mọi chỗ giá trị đổi → hướng → nhãn đang gửi*, kể cả cheat, khôi phục, code không còn ai gọi, để câu hỏi chỉ vào dòng cụ thể; neo mỗi trường vào thứ người chơi thấy trên màn hoặc một sự kiện gọi tên được; hỏi trước khi code: đếm gồm gì · thời lượng từ đâu tới đâu, trừ gì (nền, quảng cáo, popup) · giá trị 0, nhóm cheat có gửi không · nguồn chỉ phát khi trạng thái đổi thì ca có input mới mà trạng thái giữ nguyên (rơi về mặc định) có gửi không · thứ spec có mà game không có thì bỏ hay giữ. Đề xuất là bảng *kịch bản → một giá trị*.

### Script sửa vài dòng mà git báo đổi cả file
`2026-12` · vấp 1 · đã đo · đúng với Python trên Windows
**Thấy:** diff phủ toàn bộ file sau một lần sửa nhỏ bằng script. **Vì:** đọc rồi ghi ở chế độ văn bản mặc định đổi CRLF thành LF và bỏ BOM.
**Làm:** đọc, ghi nhị phân hoặc `newline=""`, giữ BOM (`utf-8-sig`) khi file có; sửa ít dòng thì dùng công cụ Edit.

### Cảnh báo "key remote đặt giá trị X thì SDK hỏng" dựa trên giá trị thấy trên console
`2026-12` · vấp 1 · đã đo · đúng với SDK bên thứ ba đọc remote qua cổng provider của chính nó (service locator, adapter)
**Thấy:** đường code hỏng có thật khi key mang giá trị X, giá trị X có trên console, nhưng build hiện tại không chạm được đường đó. **Vì:** SDK chỉ đọc key khi dự án đăng ký provider cho cổng remote của SDK; thiếu thì SDK dùng mặc định, chỉ để lại một dòng log lúc đọc. Giá trị trên console không chứng minh code nào đọc nó.
**Làm:** trước khi lần hậu quả, lần đường đọc: SDK lấy key qua đâu · provider có ai cài và đăng ký không (grep cả `Assets` lẫn package cache) · đọc một lần lúc khởi tạo hay mỗi lần dùng. Kết luận tách hai ý: *đường hỏng có thật* và *bản hiện tại có chạm được không*. Lỗi tiềm ẩn thì đặt `LogError` ở mốc sau khi SDK đã đọc (kiểm lúc dựng service là quá sớm), và ghi vào tài liệu module.
