# async-presentation — kinh nghiệm

### Port DOTween sang PrimeTween đúng số mà nhịp khác
`2026-10` · vấp 1 · đã đo · đúng với dự án chuyển từ DOTween mà phải giữ cảm giác
**Thấy:** chép thời lượng, ease theo call site DOTween mà chuyển động, độ trễ khác bản cũ; PrimeTween cảnh báo tween bắt đầu ở đích. **Vì:** cảm giác cũ nằm trong mặc định ẩn của DOTween, không ở call site: không có settings asset thì ease `OutQuad`, scaled time, autoKill · `DOVirtual.DelayedCall` bỏ qua `timeScale` · `SetRelative` tính đích lúc tween bắt đầu · DOTween im lặng khi giá trị đầu bằng đích.
**Làm:** ghi ease tường minh · delay phải chạy khi `timeScale` = 0 thì `useUnscaledTime` · `SetRelative` → tính đích lúc tạo, khi không gì dời vật trước lúc tween chạy · Join/Append/Insert → `Sequence.Insert(atTime, …)` thời điểm tường minh; hai tween nối bằng `OnComplete` → `Chain` · `Kill` → `Stop` · `SetEase(OutBack, s)` → `Easing.Overshoot(s / 1.70158f)`; InBack có tham số → `Tween.Custom` với `t*t*((s+1)*t - s)` · punch, shake không có bản khớp đúng: theo adapter DOTween của package, `frequency = (int)(vibrato * 1.35f)`, `asymmetryFactor = 1 - elasticity` · truyền giá trị đầu tường minh, đã ở đích thì bỏ tween (`async-presentation` › tra cứu › Stack async).

### Key Addressables là chuỗi đến từ remote hay save
`2026-11` · vấp 1 · đã đo
**Thấy:** tên asset cần nạp đến từ server nên không kéo được `AssetReference`; nạp bằng chuỗi thì tên sai ném `InvalidKeyException`, đổi tên asset làm giá trị trên console trỏ vào khoảng không. **Vì:** address không đổi theo tên asset, chuỗi chỉ hỏng lúc chạy.
**Làm:** tên hợp lệ lấy theo label, tên lạ `LogError` rồi về bản mặc định là `AssetReference` kéo thả · nạp bản mới xong mới `Release` bản cũ, mọi bản chung một group Pack Together (bật GUID in Catalog cho bản mặc định) để phụ thuộc chung không nhân bản, không bị nhả lúc đổi · phép kiểm authoring canh address = tên, label, group, schema (`async-presentation` › tra cứu › Stack async).

### FPS tụt hẳn sau khi app Android quay lại từ nền, không tự hồi
`2026-11` · vấp 1 · đã đo · đúng với Android màn 90/120Hz, Unity 6, Optimized Frame Pacing bật
**Thấy:** `targetFrameRate` vẫn 60, nằm nền vài giây rồi quay lại thì bộ đếm báo 30–45 FPS tới khi tắt app. **Vì:** nhịp FPS trên Android là ước số của tần số quét (120Hz → 60/40/30, 90Hz → 45); sau resume Unity và Swappy có thể chốt chu kỳ vsync khác — lỗi Unity còn mở "targetFrameRate changes after locking/unlocking the screen". Gán lại đúng số cũ có thể bị bỏ qua.
**Làm:** một chủ giữ frame rate, khi về foreground trả `-1` một frame rồi xin lại số mục tiêu (`Plans/Horcrux_FrameRate_Plan.md`, chờ gõ) — đo trên máy 120Hz, ra nền rồi về: không xin lại kẹt 30 FPS ở 3/8 lượt, có xin lại 0/9; vẫn tụt thì thử tắt Optimized Frame Pacing. Máy 60Hz không có ca này; trước khi sửa, đo FPS theo trạng thái màn (`docs/Editor/DeviceProbe.md` › Đo một nghi vấn FPS).

### Chờ cờ bật từ event Start của clip Spine mà cờ không bao giờ bật, clip vẫn chạy
`2026-12` · vấp 1 · đã đo · đúng với spine-csharp 4.x
**Thấy:** clip chạy đủ trên màn, nhưng lượt chờ mốc "clip đã bắt đầu" treo mãi; chỉ hỏng khi track vừa bị xoá (lượt diễn thứ hai, đường không có clip mở đầu), đường có clip xếp trước thì chạy. **Vì:** `AddAnimation`, `SetAnimation` trên track rỗng đặt entry thành clip hiện tại và xả hàng event ngay trong lời gọi: `Start` bắn trước khi kịp gắn `entry.Start +=`.
**Làm:** gắn nghe xong thì kiểm `state.GetTrack(i) == entry` — đúng là đã bắt đầu, tự bật cờ; mốc giữa clip (`Event`, `Complete`) bắn lúc `Update` nên không vướng. Tái hiện bằng đường không có clip đứng trước (`async-presentation` › Async và vòng đời).

### Chèn bước `await` trước một bước có sẵn, bước mới ném thì bước cũ không chạy
`2026-12` · vấp 1 · suy luận · đúng với chuỗi bước độc lập chạy tuần tự sau một mốc (vào màn, xong level: popup, hướng dẫn, quà)
**Thấy:** Plan chèn `await A` trước `B` có sẵn; compile, test sạch, review mới thấy A ném thì B bị bỏ, mà B là bước trả lại trạng thái một bước chuẩn bị trước đó đang giữ (màn đã đổi chờ B dựng lại). **Vì:** `await` tuần tự biến hai bước độc lập thành phụ thuộc lỗi; B chưa từng có bước đứng trước có thể ném.
**Làm:** chèn bước vào chuỗi có sẵn thì hỏi *bước này ném thì bước sau còn chạy không, có phải chạy không*; bước độc lập bọc `try/catch` loại `OperationCanceledException` (huỷ vẫn lan), `LogException` rồi đi tiếp (tiêu chí *cô lập được lỗi* đầu `async-presentation`).

### Trình diễn báo trước kết màn không chạy, hoặc chạy sai lúc, ở vài đường thắng
`2026-12` · vấp 1 · suy luận · đúng với hiệu ứng bắt đầu trước event thắng chốt (dọn HUD, dạo nhạc, slow-mo)
**Thấy:** yêu cầu nói "khi món cuối được nhặt"; bộ đếm trên HUD mang đúng chữ đó nhưng không đếm món rời màn bằng đường phụ (vật phẩm hỗ trợ dọn hộ), còn thắng bằng cheat thì nhảy thẳng tới event chốt — gắn vào bộ đếm thì hiệu ứng trễ hoặc không chạy. **Vì:** bộ đếm hiển thị và điều kiện thắng là hai thứ khác nhau; đường tắt (cheat, bỏ qua, khôi phục) thường chỉ phát event chốt.
**Làm:** phát event báo trước ngay tại chỗ logic xác định thắng chắc (nơi đặt cờ kết thúc), không suy từ bộ đếm UI; trình diễn nghe cả event báo trước lẫn event chốt, cờ chạy một lần mỗi level, về trạng thái nghỉ ở event vào level. Khảo sát liệt kê mọi đường gọi tới thắng trước khi chọn mốc.

### Event kết thúc không gửi dù event bắt đầu có
`2026-12` · vấp 1 · đã đo · đúng với Unity, event kết thúc gửi từ `OnDisable`
**Thấy:** có `start`, `show` khi mở màn, đóng màn không có `end`. **Vì:** `OnDisable` do `SetActive(false)` chạy khi `activeSelf` đã là false, nên guard `if (gameObject.activeSelf)` trong đó không bao giờ đúng.
**Làm:** không guard bằng `activeSelf`, `activeInHierarchy` trong `OnDisable`; cần biết màn đã mở thật chưa thì dùng cờ riêng bật lúc gửi event bắt đầu.

### Hiệu ứng toàn bàn lệch khỏi giữa màn ở vài màn, trôi dần khi bàn vơi
`2026-12` · vấp 1 · đã đo · đúng với vật tác động cả bàn (quạt, nam châm, vụ nổ) đặt theo vị trí các vật đang có
**Thấy:** vật hiệu ứng đáp vào tâm khung bao các vật còn trên bàn; ở màn có kệ trượt nó lệch ngang, và bàn vơi thì tâm trôi. **Vì:** tập vật đổi lúc chơi: vật trượt ra ngoài màn vẫn được tính, vật đã đi thì không. **Làm:** đặt theo tâm bố cục, tức chính thứ dùng để canh màn (dải giữa các neo), không theo vật đang có; khảo sát thì thử ở màn có phần tử chuyển động và màn gần hết vật.

### Hiệu ứng trên `SpriteRenderer` bỏ qua mọi sprite, log báo "đã có property block" dù không code nào gắn
`2026-12` · vấp 1 · đã đo · đúng với Unity 6000.0, hiệu ứng mượn `MaterialPropertyBlock` lúc diễn
**Thấy:** guard `HasPropertyBlock()` để khỏi đè block của code khác: 337/337 renderer có sprite trả `true`, 58 renderer không sprite trả `false`; vật chỉ nhún, không sáng. **Vì:** engine tự giữ `_MainTex` của sprite trong chính block đó, nên cờ này không cho biết ai khác có dùng hay không.
**Làm:** hỏi đúng thuộc tính mình sắp ghi (`GetPropertyBlock` rồi `HasColor(id)`); ghi theo `GetPropertyBlock` → đặt → `SetPropertyBlock`; `SetPropertyBlock(null)` lúc nghỉ thì engine tự đặt lại `_MainTex`. Guard dựa trên trạng thái của engine thì chạy một lần trên vật thật trước khi giao: ca "vật thường" mà rơi vào nhánh bỏ qua là guard sai.
