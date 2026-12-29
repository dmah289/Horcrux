# code-design — kinh nghiệm

### Helper ở class con làm overload của engine biến mất
`2026-11` · vấp 1 · chuyển sang, chưa kiểm lại
**Thấy:** helper trùng tên ở class con che overload của `UnityEngine.Object`. **Vì:** C# phân giải tên ở con trước base.
**Làm:** đổi thành extension method (`code-design` › tra cứu › Quy ước code).

### Service tiêm qua `Init` bị null lúc chạy, compile chỉ hiện warning CS0108
`2026-10` · vấp 1 · đã đo
**Thấy:** service null lúc chạy, build báo `CS0108`. **Vì:** `Awake` riêng ở con che `Awake` tiêm phụ thuộc của base InitArgs.
**Làm:** override `OnAwake()` và luôn soát `CS0108` (`code-design` › tra cứu › Stack và quy ước).

### Bản sao `Instantiate` lúc chạy có field service null, bản đầu thì chạy đúng
`2026-10` · vấp 1 · đã đo · đúng với InitArgs
**Thấy:** bản đầu đúng, bản clone sau bị null service. **Vì:** `*Initializer` tự huỷ sau `Awake` nên clone từ instance sống mất Initializer.
**Làm:** clone từ prefab asset hoặc để chủ truyền service (`code-design` › tra cứu › Stack và quy ước).

### Refactor hay thêm hiệu ứng làm kết quả sinh ngẫu nhiên của màn chơi đổi khác
`2026-10` · vấp 1 · chuyển sang, chưa kiểm lại · đúng với `UnityEngine.Random` hoặc `List.Sort`
**Thấy:** đổi `OrderBy` sang `List.Sort` hay thêm random âm thanh làm lệch màn cùng seed. **Vì:** chung `Random` toàn cục và `List.Sort` không giữ thứ tự phần tử hoà.
**Làm:** tách random trình diễn khỏi gameplay; `Sort` kèm tie-break chỉ số gốc (`code-design` › tra cứu › Bất biến).

### Lớp UI phủ toàn màn bật lên làm FPS máy yếu tụt mạnh dù CPU nhàn
`2026-11` · vấp 1 · đã đo · đúng với GPU mobile yếu, nhiều lớp UI trong suốt
**Thấy:** mở nền tối/popup toàn màn tụt còn 40–50 FPS dù CPU ~5 ms. **Vì:** nghẽn fill-rate GPU và shader lặp cả khe mảng rỗng.
**Làm:** dồn phần tử sống lên đầu mảng shader; đo bằng `docs/Editor/DeviceProbe.md` › `res-ab` để cắt lớp phủ chồng.

### Trường giá trị tuỳ chọn gửi ra ngoài luôn dính mặc định 0
`2026-12` · vấp 1 · đã đo · đúng với serializer chỉ bỏ trường `null`
**Thấy:** mọi nhánh event đều gửi `progress=0` dù chỉ một nhánh đặt. **Vì:** value type không bao giờ `null`.
**Làm:** khai nullable (`int?`) và snapshot test cả vế *vắng khoá* (`code-design` › tra cứu › Bất biến).

### Tỉ lệ trong báo cáo mô phỏng thấp hơn thật khi có ca chạm trần chưa quyết được
`2026-12` · vấp 1 · đã đo · đúng với bộ giải giới hạn bước
**Thấy:** báo cáo xuất tỉ lệ `0` dù đa số ca chạm trần bước chưa kết luận được. **Vì:** đẩy ngầm ca chưa quyết sang vế "không".
**Làm:** chạm trần thì xuất tỉ lệ `null` kèm số đếm `unknown` và test ép trần bằng 1.

### Thuật toán tìm kiếm cây chạy tức thì trên ca thử, treo hàng phút trên cỡ màn thật
`2026-12` · vấp 1 · đã đo · đúng với tìm kiếm có nhánh tăng theo cỡ bàn
**Thấy:** mượt trên fixture nhỏ, treo 275 s/lượt trên màn thật. **Vì:** nổ mũ theo nhánh không lộ ở bàn nhỏ.
**Làm:** bấm giờ trên cỡ màn thật từ đầu; cắt tỉa phải đối chiếu bản vét cạn trên bàn nhỏ cùng seed.

### Cờ "đang chạy" ghép từ cặp sự kiện bắt đầu–kết thúc bị kẹt bật hoặc bỏ sót
`2026-12` · vấp 1 · đọc tài liệu · đúng với trạng thái ghép từ nhiều nơi phát rời
**Thấy:** cờ tutorial kẹt bật khi một nhánh thoát sớm không phát kết thúc. **Vì:** thiếu chủ sở hữu đóng vòng đời.
**Làm:** giữ cờ ở một service chủ và tắt trong `finally`.

### Báo cáo chỉ đọc vòng cuối của luồng hỏi nhiều vòng nên rơi mất hàng đã chốt ở vòng trước
`2026-12` · vấp 1 · đã đo · đúng với luồng hỏi nhiều vòng chỉ chạy lại phần dở
**Thấy:** báo cáo cuối mất mục chốt ở vòng đầu. **Vì:** chỉ đọc file vòng mới nhất (tập con hỏi lại).
**Làm:** gộp mọi vòng theo `id` (mới nhất thắng) và test chuỗi nhiều vòng giảm dần.

### Lọc ký tự ẩn bằng `char.GetUnicodeCategory` để lọt dấu ngắt mềm `U+00AD`
`2026-12` · vấp 1 · đã đo · đúng với Mono trên Unity 6000.0
**Thấy:** lọc `Format` bắt `U+200B` nhưng lọt `U+00AD`. **Vì:** `char.GetUnicodeCategory` trên Mono dùng bảng Latin-1 cũ.
**Làm:** dùng `CharUnicodeInfo.GetUnicodeCategory` kèm ca test `U+00AD`.

### Selftest xanh trên bản chép thư mục tạm nhưng nổ `ValueError` khi chạy tại repo gốc
`2026-12` · vấp 1 · đã đo · đúng với Windows khi repo và `%TEMP%` khác ổ đĩa
**Thấy:** `os.path.relpath` xanh ở `%TEMP%` (`C:`) nhưng nổ `ValueError` tại repo (`D:`). **Vì:** khác ổ đĩa trên Windows.
**Làm:** truyền gốc tương đối làm tham số và chạy thêm một lượt tại repo thật.

### Đột biến xanh 100% nhưng bộ chọn test theo vết phụ thuộc vẫn bỏ sót file
`2026-12` · vấp 1 · đã đo · đúng với lọc test/cache theo vết đọc file
**Thấy:** đột biến xanh hết nhưng sửa một file ngoài vết vẫn không kích test. **Vì:** đột biến chỉ chạm các file đã có trong vết.
**Làm:** kiểm **phần bù**: phá mọi file ngoài vết trên cây tạm mà test vẫn xanh mới đủ vết.

### Bản ghi đã lưu vẫn giữ con trỏ trỏ tới bản ghi bị loại ở bước duyệt
`2026-12` · vấp 1 · đã đo · đúng với lô bản ghi trỏ chéo chọn duyệt từng mục
**Thấy:** mục đã lưu vẫn giữ id trỏ sang mục vừa bị loại. **Vì:** kiểm con trỏ chạy trước bước duyệt, không kiểm lại lúc ghi.
**Làm:** kiểm/cắt con trỏ ngay tại mọi cửa ghi trên tập sắp lưu, kèm ca test loại mục đang được trỏ.

### Quà ở một mốc hụt hoặc mất khi người chơi đã có sẵn món đó từ nguồn khác
`2026-12` · vấp 1 · đọc tài liệu · đúng với quà mốc (mở khoá, lên cấp, quà đầu) cộng vào kho mà nguồn khác cũng cộng
**Thấy:** người mua gói trước mốc không được tặng gì khi tới mốc dù người không mua vẫn được, không lỗi nào báo. **Vì:** code bù kho lên mức tối thiểu (`max(0, mức − đang có)`), lấy số dư làm dấu hiệu đã tặng nên tính nhầm đồ đã mua là quà.
**Làm:** quà là phép cộng và chống tặng lặp bằng cờ riêng của mốc (chỉ bù khi thiết kế ghi rõ "bảo đảm tối thiểu"); kịch bản kiểm mốc luôn có ca *đã có sẵn từ nguồn khác*.

### Việc treo vào sự kiện "đã đổi" chạy với đa số, không bao giờ chạy với một phần người dùng
`2026-12` · vấp 1 · suy luận · đúng với trạng thái có mặc định ngay từ đầu, câu trả lời về muộn quyết lại
**Thấy:** người có câu trả lời trùng mặc định đứng mãi ở nhánh chờ, không lỗi nào báo. **Vì:** cửa ghi bỏ qua khi giá trị không đổi nên "đã trả lời" không phát ra ngoài.
**Làm:** bên dùng đọc trạng thái ngay lúc cần thay vì chờ sự kiện; cần mốc "đã trả lời" thì giữ riêng, tách *chưa trả lời* khỏi *trả lời rỗng*; test luôn có ca câu trả lời trùng mặc định.
