# feel-tune — kinh nghiệm

### Play ra lỗi thiếu service, event đăng ký trùng sau một eval mở scene
`2026-10` · vấp 1 · đã đo · đúng với service toàn cục nằm ở scene do scene khởi động nạp
**Thấy:** Play báo thiếu service — code không đổi gì. **Vì:** eval `OpenScene` để lại scene khác scene khởi động; Play từ đó bỏ qua bước nạp scene chứa service.
**Làm:** eval nào mở scene thì cuối cùng mở lại scene khởi động; thiếu service lúc Play thì xem scene đang mở trước khi sửa code.

### Bàn giao "chỉ còn chơi thử cảm giác", mà một nhánh của hiệu ứng hỏng ở mọi lần chạy
`2026-12` · vấp 1 · đã đo · đúng với hiệu ứng có nhiều đích hay nhiều lớp con, có đích chỉ chạy ở trạng thái hiếm
**Thấy:** compile, test, review code theo Plan đều xanh; đích dùng ở trạng thái hiếm (hết tài nguyên) chưa chạy lần nào trên vật thật, guard của nó luôn đúng nên vật chỉ nhún, không sáng; developer gặp log lỗi khi chơi. Lượt đo bù xanh mà đo nhầm hình: kịch bản ép điều kiện chọn đích, vật vẫn mang hình theo save thật (hết lượt), hình đó không bao giờ đi cùng hiệu ứng. **Vì:** test chỉ phủ phần thuần, review so code với Plan mà giả định sai nằm ngay trong Plan; cả hiệu ứng bị xếp vào "cảm giác" nên phần đúng–sai đo được (có chạy, màu có đổi, nghỉ có trả) không ai kiểm.
**Làm:** trước khi giao chơi thử, tách phần đo được khỏi cảm giác và chạy mỗi đích, mỗi lớp con một lần trong Play: in điều kiện thật trước, giả lập trạng thái hiếm trong bộ nhớ kèm cả hình của vật ở trạng thái đó, đo lúc diễn, lúc nghỉ (`SignalMeter`) và một pixel trên màn (`PixelAsync`, `docs/Editor/Probe.md`).

### GC vọt vài MB trong một frame lúc chữ mới hiện
`2026-10` · vấp 1 · suy luận · đúng với font TMP atlas Dynamic
**Thấy:** trace có một frame cấp phát vài MB ngay khi chữ mới lên màn; asset font hiện đổi trong `git status` sau Play. **Vì:** atlas động thêm glyph và dựng lại texture lúc chạy, rồi ghi ngược vào asset.
**Làm:** chốt bằng Profiler đúng frame đó trước khi sửa; đúng thì bake atlas tĩnh theo tập ký tự game dùng (`docs/Editor/BuildSize.md` › Đọc kết quả).

### Pipeline Editor không tới được ngay sau khi vào Play qua công cụ
`2026-10` · vấp 1 · đã đo · đúng với Windows, Editor điều khiển qua CLI hoặc MCP
**Thấy:** sau lệnh vào Play mọi lệnh báo pipeline unreachable kéo dài, `serverReachable` false. **Vì:** Editor không focus thì không tick Play, nên không tới được bước bật `runInBackground`.
**Làm:** đưa cửa sổ Editor lên trước bằng PowerShell `(New-Object -ComObject WScript.Shell).AppActivate(<pid>)`, chờ tới khi pipeline tới được, rồi bật `runInBackground` (`PlayFrom` tự bật); MCP nối lại thì nạp lại tool.

### Bản sửa hiệu năng làm theo nguyên nhân ước từ thông số phần cứng chỉ gỡ được một phần
`2026-11` · vấp 1 · đã đo · đúng với đo FPS trên máy thật
**Thấy:** chốt nguyên nhân GPU bằng phép tính × số pixel ÷ GFLOPS của chip, cộng tương quan FPS giữa hai lần đo cách nhau; sửa xong chỉ lên 4–8 FPS. **Vì:** ước từ thông số lệch nhiều lần (băng thông, trần xung bị siết); hai lần đo cách nhau phút lẫn biến khác (trần xung trôi, quảng cáo, vừa vào màn).
**Làm:** trước khi sửa, tách biến bằng phép thử trên đúng màn, hai bên đo liền nhau ≥ 20 s: bật–tắt thứ nghi ngờ, hoặc đổi độ phân giải (`docs/Editor/DeviceProbe.md` › `res-ab`); báo nguyên nhân kèm phép thử đó, không kèm phép ước.

### Đường tới cheat trên máy thật kẹt ở màn hướng dẫn hoặc mã PIN
`2026-11` · vấp 1 · đã đo · đúng với build phát hành giấu bảng debug sau thao tác bí mật
**Thấy:** chạm qua adb tới bảng debug thì màn hướng dẫn chặn nút, rồi bảng đòi PIN. **Vì:** lớp hướng dẫn nuốt chạm ngoài ô được chỉ; PIN là mã truy cập, agent không nhập.
**Làm:** chơi qua màn hướng dẫn trước (chạm theo tay chỉ); chuỗi chạm nhanh gửi trong một `adb shell "for …; do input tap …; done"` cho khớp giới hạn giữa hai chạm; tới bước PIN thì gom mọi thao tác cheat vào một lời nhờ developer, kèm "không bật Bypass" khi đang kiểm tracking (`docs/Editor/DeviceProbe.md`).

### Doanh thu quảng cáo dồn về giá trị mặc định (level đầu, placement "0") mà code không gửi giá trị đó
`2026-11` · vấp 1 · đã đo · đúng với SDK quảng cáo tự log doanh thu thẳng lên analytics, còn event của game đi qua cổng có anti-cheat
**Thấy:** một nhóm nhỏ user có doanh thu quảng cáo dồn ở giá trị mặc định của level và placement; code không có chỗ sinh giá trị đó. **Vì:** máy cài APK ngoài store bị anti-cheat của game coi là cheater, cổng analytics của game bỏ mọi event và user property, nhưng SDK quảng cáo log `ad_impression` thẳng và hỏi anti-cheat riêng của SDK (chưa đăng ký nên luôn "không cheat"); báo cáo ghép thiếu nên rơi về mặc định.
**Làm:** đo trên máy cắm cáp sớm, trước khi đoán tiếp: DeviceProbe `events` in nguồn cài, event theo tên và tham số, callback doanh thu của SDK (`docs/Editor/DeviceProbe.md` › Kiểm event analytics). Sửa bằng một luật: đăng ký interface anti-cheat của SDK trỏ về anti-cheat của game, hoặc cho cả hai cùng qua rồi lọc theo nguồn cài ở phía dữ liệu.

### Chạm mù trên máy thật mở sheet thanh toán hoặc kẹt ở quảng cáo không có nút đóng
`2026-12` · vấp 1 · đã đo · đúng với chạm qua adb trên build có IAP và quảng cáo playable
**Thấy:** chạm theo toạ độ cũ trúng nút giá, mở sheet thanh toán; playable không có nút đóng, chạm tiếp mở store. **Vì:** sau giao dịch hay đóng popup màn đã khác ảnh chụp; playable chỉ đóng sau một quãng hoặc qua BACK.
**Làm:** chụp màn trước mỗi chạm ở màn có nút mua; lỡ mở sheet thì BACK tới khi log ghi huỷ. Playable: chờ, BACK, chụp tìm X.

### Chi phí mỗi event analytics không tách được bằng FPS quanh mốc bắn
`2026-12` · vấp 1 · đã đo · đúng với Unity 6 Editor (Mono) và đo FPS theo giây trên máy thật
**Thấy:** FPS tụt đúng lúc bắn nhiều event; eval Editor đo `GC.GetAllocatedBytesForCurrentThread`, `GC.GetTotalMemory` ra 0 byte dù có boxing. **Vì:** mốc bắn trùng popup, chuyển level nên FPS đo popup; Mono của Editor không đếm byte theo luồng.
**Làm:** trên máy A/B ở màn tĩnh, cùng nhịp chạm: nút có event với chỗ trống, mỗi bên ≥ 7 s, hai vòng. Editor đếm cấp phát bằng `Recorder.Get("GC.Alloc")` (`FilterToCurrentThread`, `sampleBlockCount`).

### Kịch bản Play mở level kế mà đứng ở màn chính
`2026-12` · vấp 1 · đã đo · đúng với game tự chuyển màn khi đóng popup kết quả
**Thấy:** nạp level ngay sau khi đóng popup thì kẹt. **Vì:** đóng popup đã gọi chuyển màn, hai lượt tranh nhau; popup hiện muộn hơn cờ hết level.
**Làm:** chờ popup → đóng → chờ màn chính xong → nạp.

### Ảnh trước và sau khi sửa lỗi lớp vẽ trông giống hệt nhau
`2026-12` · vấp 1 · đã đo · đúng với lỗi hoà thứ tự (nhiều `SortingGroup`, renderer cùng layer, cùng order)
**Thấy:** trả mọi order về bằng nhau để tái hiện lỗi cũ, ảnh vẫn đúng như bản đã sửa. **Vì:** hoà thứ tự ngã về phía nào tuỳ lượt chạy, lượt đó ngã đúng phía không lỗi; thêm nữa hai bounds chạm nhau có khi chỉ là viền trong suốt.
**Làm:** liệt kê cặp hoà bằng `SortTies.Report`, đối chứng bằng `FrameSheet.CompareAsync` với order **đảo ngược**, không cho bằng nhau, ở màn có vùng chồng sâu nhất (lọc từ dữ liệu màn); nói rõ ảnh đảo là ca xấu nhất dựng ra.

### Một dòng kết quả đo tự chọi nhau: chi phí về 0 mà mọi vật vẫn "còn thức"
`2026-12` · vấp 1 · đã đo · đúng với script đo chép một ngưỡng của hệ đang đo
**Thấy:** quét ngưỡng số bước đứng yên để ngủ 20 → 12; script in chi phí 0,00 ms nhưng số vật còn thức bằng toàn bộ, agent kết luận "không bao giờ ngủ" và loại biến thể. **Vì:** script đếm vật thức bằng bản sao ngưỡng 20 viết cứng; bộ đếm của hệ dừng ở 12 nên không vật nào chạm 20.
**Làm:** script đo đọc ngưỡng từ chính hệ (field, hằng qua reflection), không chép số; hai số trong cùng dòng chọi nhau thì nghi phép đo trước khi loại biến thể.
