# async-presentation — kinh nghiệm

### Port DOTween sang PrimeTween đúng số mà nhịp khác
`2026-10` · vấp 1 · đã đo · đúng với dự án chuyển từ DOTween mà phải giữ cảm giác
**Thấy:** chép nguyên thời lượng và ease ở call site DOTween sang PrimeTween nhưng nhịp khác và bị cảnh báo bắt đầu ngay tại đích. **Vì:** DOTween ẩn mặc định (`OutQuad`, `DOVirtual.DelayedCall` unscaled, `SetRelative` tính lúc chạy, im lặng khi đầu trùng đích).
**Làm:** khai tường minh ease, `useUnscaledTime`, giá trị đầu–đích (trùng đích thì bỏ tween), `Sequence.Insert`/`Chain`, `Stop`; `OutBack(s)` → `Easing.Overshoot(s / 1.70158f)`, `InBack(s)` → `Tween.Custom` `t*t*((s+1)*t - s)`, punch/shake quy đổi `frequency = (int)(vibrato * 1.35f)`, `asymmetryFactor = 1 - elasticity` (`async-presentation` › tra cứu › Stack async).

### Key Addressables là chuỗi đến từ remote hay save
`2026-11` · vấp 1 · đã đo
**Thấy:** nạp Addressables theo chuỗi từ server/save dễ nổ `InvalidKeyException` khi đổi tên asset. **Vì:** address không tự đổi theo tên file và chỉ lộ lỗi lúc chạy.
**Làm:** lọc tên hợp lệ theo label, tên lạ `LogError` rồi lùi về `AssetReference` mặc định; nạp xong mới `Release` bản cũ trong cùng group Pack Together và canh address = tên lúc authoring (`async-presentation` › tra cứu › Stack async).

### FPS tụt hẳn sau khi app Android quay lại từ nền, không tự hồi
`2026-11` · vấp 1 · đã đo · đúng với Android màn 90/120Hz, Unity 6, Optimized Frame Pacing bật
**Thấy:** quay lại từ nền bị kẹt 30–45 FPS dù `targetFrameRate` vẫn là 60. **Vì:** sau resume, Unity/Swappy chốt lại ước số vsync khác và bỏ qua phép gán lại đúng số cũ.
**Làm:** một chủ giữ frame rate, khi về foreground đặt `-1` trong 1 frame rồi gán lại mốc mục tiêu (vẫn tụt thì thử tắt Optimized Frame Pacing); đo trước bằng `docs/Editor/DeviceProbe.md` › Đo một nghi vấn FPS.

### Chờ cờ bật từ event Start của clip Spine mà cờ không bao giờ bật, clip vẫn chạy
`2026-12` · vấp 1 · đã đo · đúng với spine-csharp 4.x
**Thấy:** chờ mốc `entry.Start` bị treo vĩnh viễn khi gọi trên track vừa xoá rỗng. **Vì:** `SetAnimation`/`AddAnimation` trên track rỗng kích và xả ngay event `Start` trước khi dòng `entry.Start +=` kịp chạy.
**Làm:** đăng ký xong kiểm ngay `state.GetTrack(i) == entry` để tự bật cờ, và luôn kiểm trên đường không có clip mở đầu (`async-presentation` › Async và vòng đời).

### Chèn bước `await` trước một bước có sẵn, bước mới ném thì bước cũ không chạy
`2026-12` · vấp 1 · suy luận · đúng với chuỗi bước độc lập nối tuần tự (vào màn, kết màn)
**Thấy:** chèn `await A` trước `B` làm `B` (bước khôi phục trạng thái màn) bị bỏ qua khi `A` ném lỗi. **Vì:** nối `await` biến hai bước độc lập thành phụ thuộc lỗi.
**Làm:** bọc bước độc lập mới chèn trong `try/catch` (cho `OperationCanceledException` đi qua, còn lại `LogException` rồi chạy tiếp bước sau).

### Trình diễn báo trước kết màn không chạy, hoặc chạy sai lúc, ở vài đường thắng
`2026-12` · vấp 1 · suy luận · đúng với hiệu ứng kích hoạt trước event thắng chốt
**Thấy:** gắn hiệu ứng báo trước vào bộ đếm HUD làm trễ hoặc mất hiệu ứng khi vật phẩm dọn hộ hay thắng qua cheat. **Vì:** bộ đếm UI không phủ các đường tắt đi thẳng tới thắng.
**Làm:** phát event báo trước ngay tại nơi logic chốt chắc chắn thắng; bên diễn nghe cả event báo trước lẫn event chốt và chặn chạy một lần mỗi màn.

### Event kết thúc không gửi dù event bắt đầu có
`2026-12` · vấp 1 · đã đo · đúng với gửi event kết thúc trong `OnDisable`
**Thấy:** đóng màn bằng `SetActive(false)` mất event `end`. **Vì:** lúc `OnDisable` chạy thì `activeSelf` đã là `false` nên guard `if (gameObject.activeSelf)` luôn chặn.
**Làm:** không guard bằng `activeSelf`/`activeInHierarchy` trong `OnDisable`; dùng cờ riêng bật lúc phát `start`.

### Hiệu ứng toàn bàn lệch khỏi giữa màn ở vài màn, trôi dần khi bàn vơi
`2026-12` · vấp 1 · đã đo · đúng với hiệu ứng toàn bàn đặt theo khung bao các vật còn sống
**Thấy:** tâm hiệu ứng lệch ngang ở màn có kệ trượt ngoài khung và trôi dần khi vật vơi đi. **Vì:** khung bao tính trên tập vật động thay vì khung bố cục màn.
**Làm:** đặt theo tâm khung neo bố cục cố định của màn và thử ở màn có vật trượt lẫn lúc gần hết vật.

### Hiệu ứng trên `SpriteRenderer` bỏ qua mọi sprite, log báo "đã có property block" dù không code nào gắn
`2026-12` · vấp 1 · đã đo · đúng với Unity 6000.0 mượn `MaterialPropertyBlock`
**Thấy:** guard `HasPropertyBlock()` trả `true` trên 100% `SpriteRenderer` có sprite nên bỏ qua hiệu ứng sáng. **Vì:** engine tự dùng property block để giữ `_MainTex` của sprite.
**Làm:** kiểm đúng thuộc tính sắp ghi qua `GetPropertyBlock` + `HasColor(id)`, lúc nghỉ trả `SetPropertyBlock(null)` (engine tự giữ `_MainTex`), và chạy kiểm trên vật thật trước khi giao.
