# code-design — kinh nghiệm

### Helper ở class con làm overload của engine biến mất
`2026-11` · vấp 1 · chuyển sang, chưa kiểm lại
**Thấy:** helper cùng tên trong class con che **mọi** overload của `UnityEngine.Object`. **Vì:** tên trùng ở class con che mọi overload cùng tên của base.
**Làm:** đưa ra extension method thì hết, vì extension không che instance method (`code-design` › tra cứu › Quy ước code).

### Service tiêm qua `Init` null lúc chạy, compile chỉ có warning CS0108
`2026-10` · vấp 1 · đã đo
**Thấy:** service null lúc chạy; build sạch lỗi, chỉ có `warning CS0108` — bước kiểm compile chỉ in lỗi nên không thấy. **Vì:** class con của base InitArgs khai báo `Awake` riêng, che `Awake` của base nên bước tiêm `Init` không chạy.
**Làm:** viết `protected override void OnAwake()`; dò ca này bằng cách đếm `warning CS0108` trong output build (`code-design` › tra cứu › Stack và quy ước).

### Bản sao sinh lúc chạy có field service null, bản gốc thì không
`2026-10` · vấp 1 · đã đo · đúng với InitArgs
**Thấy:** compile sạch; phần tử đầu chạy đúng, phần tử thứ hai nổ `NullReferenceException` ở service. **Vì:** `*Initializer` tiêm ở `Awake` rồi tự huỷ; `Instantiate` từ một **instance** đã khởi tạo (ô mẫu trong cùng prefab) cho bản sao không còn Initializer. Nhân bản từ prefab asset thì vẫn còn.
**Làm:** service đặt ở chủ đã được tiêm, con nhận qua chủ; trước khi thêm `IInitializable` vào component, grep `Instantiate(` xem có ai nhân bản nó từ instance không (`code-design` › tra cứu › Stack và quy ước).

### Refactor, tối ưu xong thì nội dung sinh ngẫu nhiên ra khác
`2026-10` · vấp 1 · chuyển sang, chưa kiểm lại · đúng với nội dung sinh từ `UnityEngine.Random` toàn cục
**Thấy:** thay LINQ bằng vòng lặp tay, hay thêm một lần lấy ngẫu nhiên cho trình diễn (cao độ tiếng), làm level, thứ tự phần tử khác bản cũ. **Vì:** mọi nơi dùng chung một luồng `Random`: thêm, bớt, đổi thứ tự một lần gọi ở bất kỳ đâu là dời cả chuỗi sau đó · `OrderBy` ổn định, `List.Sort` không.
**Làm:** trong đường sinh nội dung giữ nguyên thứ tự và số lần gọi `Random`; ngẫu nhiên cho trình diễn lấy từ hàm của dữ liệu (chỉ số ô) hoặc nguồn riêng; thay `OrderBy` bằng `Sort` thì thêm tie-break theo chỉ số gốc (`code-design` › tra cứu › Bất biến).

### Lớp UI phủ toàn màn bật lên thì FPS máy yếu tụt dù CPU nhàn
`2026-11` · vấp 1 · đã đo · đúng với GPU mobile tầm thấp, game 2D nhiều lớp UI trong suốt
**Thấy:** lớp tối hay popup toàn màn hiện là FPS rơi từ ~58 xuống 40–50, tắt là về; luồng main nhàn (~5 ms mỗi khung). Hạ độ phân giải thì màn đó hồi gần đủ, màn thường không đổi. **Vì:** màn thường đã sát ngân sách GPU; mỗi lớp phủ toàn màn cộng một lượt vẽ mọi pixel, shader lặp mảng cố định (cả phần tử trống) cộng thêm phép tính mỗi pixel.
**Làm:** shader toàn màn chỉ lặp phần tử đang sống (dồn lên đầu mảng, truyền số lượng): màn lớp tối lên thêm 5–8 FPS. Phần còn lại là số pixel vẽ chồng: đo bằng A/B độ phân giải trên máy (`docs/Editor/DeviceProbe.md` › `res-ab`), rồi bớt lớp phủ toàn màn chồng nhau hoặc hạ độ phân giải render.

### Trường tuỳ chọn gửi ra ngoài luôn mang giá trị 0
`2026-12` · vấp 1 · đã đo · đúng với bộ chuyển bỏ trường `null` (analytics, JSON bỏ null)
**Thấy:** mọi action của một event đều gửi `progress=0`, dù kịch bản chỉ đặt trường ở một action. **Vì:** bộ chuyển chỉ bỏ trường `null`; kiểu giá trị (`int`, `bool`, enum) không bao giờ null nên luôn đi kèm mặc định.
**Làm:** trường tuỳ chọn khai nullable (`int?`) hoặc chỉ ghi khi đặt; test snapshot kiểm cả vế *không có khoá* ở action không đặt (`code-design` › tra cứu › Bất biến).

### Tỉ lệ trong báo cáo đo thấp hơn thật khi một phần ca không quyết được
`2026-12` · vấp 1 · đã đo · đúng với số đo đếm ca qua một phép tính có trần (nút, thời gian, số lần thử) trả "không biết"
**Thấy:** báo cáo mô phỏng ghi tỉ lệ một sự kiện là 0 và so dải đích ra `in`, trong khi gần hết ca đã chạm trần của bộ giải, chưa ca nào được chứng minh có hay không. **Vì:** phép đếm chỉ cộng ca "có", ca "không biết" lặng lẽ rơi vào phía "không"; giá trị 0 trông như kết quả đo.
**Làm:** tỉ lệ có ca không biết thì ghi `null`, kèm `count` và `unknown` cạnh nó; so dải với `null` ra `unknown`. Phép kiểm dựng ca ép chạm trần (trần 1) và đòi `null`, đối chứng bỏ vế này phải đỏ. Họ hàng: "Trường tuỳ chọn gửi ra ngoài luôn mang giá trị 0".

### Tìm trọn mọi chuỗi n bước chạy nhanh trên ca thử, chậm hàng trăm lần trên đầu vào cỡ thật
`2026-12` · vấp 1 · đã đo · đúng với tìm kiếm có nhánh tăng theo cỡ đầu vào (người chơi ảo nhìn trước, bộ giải, AI lượt)
**Thấy:** bộ chọn nước nhìn trước 3 bước xanh trên level thử vài món; trên level cỡ thật (khoảng 140 nước mỗi lượt) một lượt chơi mất 275 s. **Vì:** chi phí là nhánh mũ độ sâu, mà ca thử có nhánh nhỏ nên không lộ.
**Làm:** đo một lượt trên đầu vào cỡ thật ngay khi thuật toán chạy được, trước khi viết test quanh nó. Rút gọn (chỉ xét bước có lợi, giữ kết quả bước không bị chạm từ trạng thái cha) thì so với bản tìm trọn trên ca nhỏ cùng seed — tỉ lệ thắng, lựa chọn — và giữ một phép kiểm so hai bản trên nhiều trạng thái ngẫu nhiên; một biến thể rút gọn khác trượt phép so này và bị bỏ.

### Test dựng gốc tạm bằng cách chép một phần repo đỏ vì import, sau khi code thật thêm phụ thuộc sang thư mục mới
`2026-12` · vấp 1 · đã đo · đúng với test chép script, cấu hình sang gốc tạm theo một danh sách thư mục viết tay
**Thấy:** thêm module ở một thư mục mới và cho module lõi import nó; mọi selftest khác xanh, riêng test dựng gốc tạm theo danh sách thư mục thì đỏ `ModuleNotFoundError`, ở xa chỗ vừa sửa. **Vì:** danh sách chép là bản thứ hai của đồ thị phụ thuộc; không gì giữ nó khớp với import thật.
**Làm:** gốc tạm chép trọn cây, chỉ loại thứ nặng hay sinh ra (model, cache); phải chọn lọc thì mỗi lần thêm import sang thư mục mới, grep mọi chỗ dựng gốc tạm (`copytree`, danh sách thư mục) và chạy hết selftest trước khi báo xong.

### Cờ "đang chạy" dựng từ cặp sự kiện bắt đầu–kết thúc kẹt bật hoặc không bật
`2026-12` · vấp 1 · đọc tài liệu · đúng với trạng thái mà nhiều nơi tự phát sự kiện (tutorial, popup, trình diễn)
**Thấy:** Plan cho hệ gợi ý dừng đếm bằng cờ bật ở sự kiện bắt đầu, tắt ở sự kiện kết thúc của tutorial; review lần theo mọi nơi phát: một luồng thoát sớm chỉ phát bắt đầu (cờ kẹt bật, gợi ý không bao giờ hiện), các luồng cùng loại khác không phát gì (cờ không bật). **Vì:** mỗi nơi phát tự lo cặp của nó; đường thoát sớm, ngoại lệ, huỷ không đi qua lệnh phát kết thúc, và không ai sở hữu trạng thái.
**Làm:** hỏi trạng thái từ chủ của nó — service bật đồng bộ lúc bắt đầu, tắt trong `finally`; chủ chưa có thì thêm cờ ở chủ, không dựng lại từ sự kiện. Buộc dùng sự kiện thì grep mọi nơi phát và soát từng đường ra (return, ngoại lệ, huỷ) có phát kết thúc.

### Lọc ký tự không nhìn thấy mà dấu ngắt mềm lọt qua
`2026-12` · vấp 1 · đã đo · đúng với Mono của Unity 6000.0
**Thấy:** `char.GetUnicodeCategory` trả `DashPunctuation` cho U+00AD, nên phép lọc `Format` bỏ sót; U+200B thì đúng. **Vì:** `char` dùng bảng Latin-1 riêng, lệch Unicode.
**Làm:** gọi `CharUnicodeInfo.GetUnicodeCategory` (trả `Format`), và cho U+00AD một ca test.
