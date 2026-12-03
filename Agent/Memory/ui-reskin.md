# ui-reskin — kinh nghiệm

### Đổi màu viền chữ phải sửa từng prefab
`2026-11` · vấp 1 · chuyển sang, chưa kiểm lại
**Thấy:** Đổi màu viền chữ phải sửa từng prefab. **Vì:** viền, bóng đặt thẳng trên component.
**Làm:** kiểu chữ là `StylePreset` dùng chung gắn vào Style Presets, như material preset của TMP.

### Cần nhìn một popup trong Play mà game boot hỏng hay bị màn loading che
`2026-12` · vấp 1 · đã đo · đúng với popup mở qua service, container do boot đăng ký
**Thấy:** vào Play qua công cụ nhiều lần mà service mở popup chưa đăng ký (lỗi khởi tạo hàng loạt, màn loading kẹt); lần mở được thì màn loading của scene khởi động vẫn đè lên popup. **Vì:** đường mở popup đi qua cả chuỗi boot, hỏng ở khâu nào cũng không tới popup; canvas loading vẽ trên cùng.
**Làm:** chỉ cần nhìn hình, hiệu ứng thì không chờ boot: trong Play `Instantiate` prefab vào canvas Overlay tạm (`sortingOrder` cao, Canvas Scaler giống canvas game), gán data, gọi hàm vào màn của popup (qua reflection nếu không public), chụp rồi huỷ canvas. Kiểm luồng mở thật (thứ tự, chờ đóng) thì vẫn đi đường boot.
