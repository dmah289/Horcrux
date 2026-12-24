# inbox — bài học chưa rõ miền

Chờ lượt dọn xếp về đúng miền.

### Script đo gọi model chạy trên GPU rất chậm và ăn gần hết bộ nhớ máy, trông như script giữ quá nhiều dữ liệu
`2026-12` · vấp 1 · đã đo · đúng với `onnxruntime-gpu` (provider CUDA), model có lớp cần khối nhớ gần nghìn MB
**Thấy:** một lượt đo ảnh mất hơn hai phút, chiếm tới 18 GB; nghi cache ảnh của script. Đo theo từng chặng thì bộ nhớ riêng của tiến trình nhảy từ 1,6 lên 14,6 GB ngay ở lần gọi model đầu tiên, trên card 12 GB. **Vì:** vùng nhớ CUDA của `onnxruntime` mặc định không có trần và nở gấp đôi mỗi lần thiếu, vượt VRAM thì chiếm bộ nhớ của máy.
**Làm:** đo bộ nhớ và thời gian theo chặng (nạp model, lần gọi đầu, phần tính của script) trước khi nghi cache. Vùng nhớ nở quá card thì đặt `gpu_mem_limit` cho phiên: thử vài trần, lấy mức trên trần thấp nhất còn chạy, so đầu ra từng pixel với bản khác trần. Script đo tự dừng khi bộ nhớ còn trống của máy xuống dưới vài GB; không đo lại cấu hình không trần, không chuyển sang CPU để so (cùng model chiếm hơn 17 GB). Phần tính còn lại đo theo hàm: hay gặp là tính cả bộ số trên cả ảnh rồi chỉ dùng một số.

### Phép đếm hình trên ảnh đúng gần hết ở ảnh đã chỉnh, sang bản quay khác thì sót
`2026-12` · vấp 1 · đã đo · đúng với phép đo khớp hình mẫu hay màu trên khung video, ảnh chụp
**Thấy:** chỉnh trên 17 ảnh, đa số loại dấu lệch 0–1; chạy lần đầu trên ảnh chưa từng xem thì một loại đọc 6 trên 11, một loại khác 5 trên 14, dù điểm khớp hình của các dấu bị bỏ vẫn cao: vật nhỏ hơn, nền quanh dấu nhạt hơn mọi ảnh đã chỉnh. Lưu lại ảnh bằng JPEG chất lượng 88 cũng làm mất một phần ba hai loại dấu nhỏ. **Vì:** ảnh chỉnh chung vài bản quay nên thiếu dạng hiếm; ngưỡng phụ đặt theo dạng đã gặp *(suy luận)*.
**Làm:** trước khi chỉnh, để riêng vài ảnh từ bản quay khác, ghi số đếm bằng mắt rồi mới chạy phép đo một lần, báo số lần chạy đó; ảnh đã dùng để sửa thì không còn là ảnh chưa thấy. Ảnh đáp án giữ ở dạng không nén mất.
