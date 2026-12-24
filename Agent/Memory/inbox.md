# inbox — bài học chưa rõ miền

Chờ lượt dọn xếp về đúng miền.

### Trang lướt ngang dừng lệch vài chục pixel khi kéo quá trang đầu hay cuối rồi nhả
`2026-12` · vấp 1 · đã đo · đúng với `HorizontalScrollSnap` của UIExtensions trên `ScrollRect` Elastic
**Thấy:** lướt giữa các trang đều về đúng chỗ, riêng kéo quá trang đầu rồi nhả thì thẻ đứng lệch ~26 px và không tự về. **Vì:** nhả
ở ngoài biên thì trang không đổi nên snap không chạy, còn quán tính của `ScrollRect` trôi tiếp qua đích rồi dừng ở đó.
**Làm:** đặt `ScrollRect.decelerationRate` = 0, để snap lo hết chuyển động sau khi nhả. Kiểm bằng `PlayProbe.SwipeAsync` ở cả hai
biên, đọc vị trí content sau 1,5 s; chỉ thử lướt giữa trang thì không thấy lỗi.
