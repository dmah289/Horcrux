# workflow — kinh nghiệm

### Giá trị gửi cho bên phân tích suy từ code bị sửa lại sau khi đã làm
`2026-12` · vấp 1 · đã đo · đúng với spec chỉ có tên trường và mô tả một dòng (tracking, báo cáo, export)
**Thấy:** developer sửa định nghĩa số đếm, mốc tính thời lượng, hoặc đọc một đề xuất thành nhiều giá trị cho cùng kịch bản. **Vì:** code có nhiều số *gần đúng* (bộ đếm nội bộ, các đồng hồ khác nhau); đề xuất viết văn xuôi liệt kê nhiều giá trị.
**Làm:** khảo sát trước bằng bảng *mọi chỗ giá trị đổi → hướng → nhãn đang gửi*, kể cả cheat, khôi phục, code không còn ai gọi, để câu hỏi chỉ vào dòng cụ thể; neo mỗi trường vào thứ người chơi thấy trên màn hoặc một sự kiện gọi tên được; hỏi trước khi code: đếm gồm gì · thời lượng từ đâu tới đâu, trừ gì (nền, quảng cáo, popup) · giá trị 0, nhóm cheat có gửi không · thứ spec có mà game không có thì bỏ hay giữ. Đề xuất là bảng *kịch bản → một giá trị*.

### Script sửa vài dòng mà git báo đổi cả file
`2026-12` · vấp 1 · đã đo · đúng với Python trên Windows
**Thấy:** diff phủ toàn bộ file sau một lần sửa nhỏ bằng script. **Vì:** đọc rồi ghi ở chế độ văn bản mặc định đổi CRLF thành LF và bỏ BOM.
**Làm:** đọc, ghi nhị phân hoặc `newline=""`, giữ BOM (`utf-8-sig`) khi file có; sửa ít dòng thì dùng công cụ Edit.
