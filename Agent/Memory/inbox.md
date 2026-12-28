# inbox — bài học chưa rõ miền

Chờ lượt dọn xếp về đúng miền.

### Script đo gọi model chạy trên GPU rất chậm và ăn gần hết bộ nhớ máy
`2026-12` · vấp 1 · đã đo · đúng với `onnxruntime-gpu` (provider CUDA), model có lớp cần khối nhớ lớn
**Thấy:** một lượt đo ảnh mất hơn hai phút, tiến trình nhảy từ 1,6 lên 14,6 GB ngay lần gọi model đầu tiên trên card 12 GB, dễ nhầm với rò cache ảnh của script. **Vì:** arena CUDA của `onnxruntime` mặc định không trần và nhân đôi mỗi khi thiếu, tràn VRAM thì lấn sang RAM hệ thống.
**Làm:** bấm giờ và bộ nhớ tách theo chặng (nạp model, lượt gọi đầu, phần tính Python); đặt `gpu_mem_limit` ở mức thấp nhất còn chạy ổn định (kiểm khớp đầu ra từng pixel) và tự dừng khi RAM trống của máy xuống dưới ngưỡng an toàn.
