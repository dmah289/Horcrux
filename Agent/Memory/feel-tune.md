# feel-tune — kinh nghiệm

### Bàn giao "chỉ còn chơi thử cảm giác", mà một nhánh của hiệu ứng hỏng ở mọi lần chạy
`2026-12` · vấp 1 · đã đo · đúng với hiệu ứng có nhánh/lớp con chỉ kích ở trạng thái hiếm
**Thấy:** test thuần xanh nhưng nhánh hiếm chưa từng chạy trên vật thật nên guard luôn chặn; lượt đo bù ép điều kiện nhưng để sót hình ảnh cũ nên xanh giả. **Vì:** xếp cả hiệu ứng vào "cảm giác" làm bỏ qua phần đúng–sai có thể đo.
**Làm:** chạy từng nhánh và lớp con trong Play trước khi bàn giao: giả lập đồng bộ cả trạng thái lẫn hình ảnh của vật, đo bằng `SignalMeter` và `PixelAsync` (`docs/Editor/Probe.md`).

### GC vọt vài MB trong một frame lúc chữ mới hiện
`2026-10` · vấp 1 · suy luận · đúng với font TMP atlas Dynamic
**Thấy:** xuất hiện chữ mới làm frame cấp phát vài MB và asset font bị bẩn sau Play. **Vì:** atlas động dựng lại texture lúc chạy rồi ghi ngược vào asset.
**Làm:** xác nhận trên Profiler đúng frame đó rồi bake atlas tĩnh theo tập ký tự game dùng (`docs/Editor/BuildSize.md` › Đọc kết quả).

### Pipeline Editor không tới được ngay sau khi vào Play qua công cụ
`2026-10` · vấp 1 · đã đo · đúng với Windows, Editor điều khiển qua CLI hoặc MCP
**Thấy:** sau lệnh vào Play mọi lệnh báo `serverReachable: false` kéo dài. **Vì:** Editor mất focus nên không tick Play để kịp bật `runInBackground`.
**Làm:** kích focus cửa sổ Editor bằng `(New-Object -ComObject WScript.Shell).AppActivate(<pid>)`, chờ pipeline thông rồi bật `runInBackground` (`PlayFrom` tự bật).

### Bản sửa hiệu năng làm theo nguyên nhân ước từ thông số phần cứng chỉ gỡ được một phần
`2026-11` · vấp 1 · đã đo · đúng với đo FPS trên máy thật
**Thấy:** đoán nghẽn GPU từ công thức GFLOPS và hai lần đo cách xa nhau, sửa xong chỉ tăng vài FPS. **Vì:** ước tính bỏ sót băng thông/hạ xung nhiệt và hai lượt đo cách xa bị nhiễu biến ngoại cảnh.
**Làm:** cô lập biến bằng A/B liền kề ≥ 20 s ngay trên cùng màn (bật–tắt phần nghi ngờ hoặc `docs/Editor/DeviceProbe.md` › `res-ab`).

### Đường tới cheat trên máy thật kẹt ở màn hướng dẫn hoặc mã PIN
`2026-11` · vấp 1 · đã đo · đúng với build phát hành giấu bảng debug sau thao tác bí mật
**Thấy:** chạm adb mở bảng debug bị lớp hướng dẫn nuốt chạm rồi vướng mã PIN. **Vì:** tutorial chặn vùng ngoài ô chỉ định và agent không nhập mã bảo mật.
**Làm:** đi qua hướng dẫn trước, gộp chuỗi chạm nhanh vào một vòng `adb shell "for …; do input tap …; done"`, tới bước PIN thì gom thao tác nhờ developer (dặn tắt Bypass khi kiểm tracking — `docs/Editor/DeviceProbe.md`).

### Doanh thu quảng cáo dồn về giá trị mặc định (level đầu, placement "0") mà code không gửi giá trị đó
`2026-11` · vấp 1 · đã đo · đúng với SDK quảng cáo tự gửi doanh thu tách khỏi cổng anti-cheat của game
**Thấy:** một nhóm user có doanh thu quảng cáo rơi hết về level/placement mặc định. **Vì:** APK ngoài store bị anti-cheat của game chặn event gameplay, trong khi SDK quảng cáo chưa nối anti-cheat nên vẫn bắn `ad_impression` lẻ làm bảng ghép rơi về mặc định.
**Làm:** kiểm sớm qua `DeviceProbe` `events` (`docs/Editor/DeviceProbe.md` › Kiểm event analytics) và nối chung một quyết định anti-cheat cho cả game lẫn SDK quảng cáo.

### Chạm mù trên máy thật mở sheet thanh toán hoặc kẹt ở quảng cáo không có nút đóng
`2026-12` · vấp 1 · đã đo · đúng với chạm adb trên build có IAP và quảng cáo playable
**Thấy:** chạm theo toạ độ cũ bấm nhầm nút mua mở sheet thanh toán, hoặc kẹt ở playable không có nút đóng mở thẳng ra store. **Vì:** bố cục màn đã đổi và playable chỉ cho thoát sau hạn chờ/nút BACK.
**Làm:** luôn chụp màn trước mỗi cú chạm ở màn có IAP (lỡ mở sheet thì BACK tới khi log báo huỷ); gặp playable thì chờ rồi BACK và chụp tìm nút X.

### Chi phí mỗi event analytics không tách được bằng FPS quanh mốc bắn
`2026-12` · vấp 1 · đã đo · đúng với Unity 6 Editor (Mono) và đo FPS trên máy thật
**Thấy:** FPS quanh lúc bắn event lẫn chi phí chuyển màn/popup, còn `GC.GetAllocatedBytesForCurrentThread` trên Mono Editor trả 0 dù có boxing. **Vì:** thời điểm bắn trùng tác vụ nặng và Mono Editor không đếm cấp phát theo luồng.
**Làm:** trên máy thật đo A/B chạm nút có event vs vùng trống trên màn tĩnh (≥ 7 s × 2 vòng); trong Editor đo cấp phát bằng `CostMeter.Allocations` (`docs/Editor/Probe.md`).

### Kịch bản Play mở level kế mà đứng ở màn chính
`2026-12` · vấp 1 · đã đo · đúng với game tự chuyển màn khi đóng popup kết quả
**Thấy:** gọi nạp level ngay lúc vừa đóng popup kết quả làm game kẹt ở màn chính. **Vì:** lệnh đóng popup tự kích chuyển màn tranh chấp với lệnh nạp mới.
**Làm:** chờ popup hiện → đóng → chờ về màn chính ổn định rồi mới gọi nạp level.

### Ảnh trước và sau khi sửa lỗi lớp vẽ trông giống hệt nhau
`2026-12` · vấp 1 · đã đo · đúng với lỗi hoà thứ tự (`SortingGroup`/renderer trùng layer và order)
**Thấy:** trả order về bằng nhau để tái hiện lỗi nhưng ảnh chụp vẫn trông đúng. **Vì:** thứ tự khi hoà ngã ngẫu nhiên theo lượt chạy và có thể rơi đúng chiều không lỗi.
**Làm:** quét cặp hoà bằng `SortTies.Report`, dựng đối chứng bằng `FrameSheet.CompareAsync` với order **đảo ngược hẳn** trên màn chồng sâu nhất.

### Một dòng kết quả đo tự chọi nhau: chi phí về 0 mà mọi vật vẫn "còn thức"
`2026-12` · vấp 1 · đã đo · đúng với script đo chép cứng ngưỡng của hệ đang đo
**Thấy:** hạ ngưỡng ngủ từ 20 xuống 12 thì chi phí về `0,00 ms` nhưng script báo mọi vật vẫn thức. **Vì:** script đo giữ hằng `20` chép cứng trong khi bộ đếm hệ đã dừng ở `12`.
**Làm:** đọc ngưỡng trực tiếp từ hệ (field/hằng/reflection) thay vì chép số; thấy hai chỉ số cùng dòng mâu thuẫn thì soát phép đo trước.
