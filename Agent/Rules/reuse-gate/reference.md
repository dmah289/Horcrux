# reuse-gate — tra cứu

## Khảo sát

- **Tìm theo câu hỏi và động từ, không theo tên miền hay ngôn ngữ:** công cụ Horcrux xếp theo câu hỏi ở
  `docs/Editor/README.md`, tra đó trước một phép đo, đối chứng, chụp, soát hay commit. Helper còn nằm trong
  `docs/Editor/<Tool>.md` và tài liệu module cạnh code dự án, đặt tên theo việc nó làm. Trước eval dựng, chụp, đo, soát
  hay sửa asset, grep các file đó theo động từ và triệu chứng (`chụp`, `soát`, `Audit`, `gãy`, `World(`, `Edit(`, `BBox`, `Dump`); tìm theo miền đang làm (VFX, world,
  Spine) thì không ra. Viết test cho asset thì grep `Tests/` theo tên type asset trước.
- **Trước script đo đầu tiên** mở tài liệu của công cụ mà bảng chọn công cụ chỉ, ghi nó thiếu gì cho phép đo này; thiếu thì mở
  rộng công cụ. Mẫu "viết file, chạy entry point" của skill điều khiển Editor không thay bước này. Kịch bản đo đặt vào dự án
  ngay từ script đầu: thư mục tạm bị dọn, số của vòng sau chỉ so được khi chạy cùng một script.
- **Công cụ dùng chung hỏng vì thứ bên ngoài đổi:** `git fetch` rồi xem `git log HEAD..@{upstream} -- <file>` trước khi sửa — máy khác có thể đã vá, tự viết tiếp là đẻ bản thứ hai.
- **Việc nhiều đợt, nhiều phiên:** kết bằng một lượt soát chéo bản trùng (`workflow` › tra cứu › Subagent); script Python quét trước bằng `repo_audit.py dupes --py` (`docs/Editor/RepoAudit.md` — công cụ bắt bản chép, còn một khái niệm tính hai cách phải soát người/agent).
- **Bê khuôn có sẵn hay port hệ từ dự án khác:** soi chỗ khuôn cũ *cố ý* làm xem lý do gốc còn đúng không (hết đúng thì đảo và ghi lý do); khi port hệ thì diff với **bản nguồn hiện tại** (cả giá trị mặc định trong scene), hỏi nhánh nào là lõi trước khi tối giản, và kiểm cả package dự án nguồn cài xem dự án đích đã có sẵn chưa.
- **Trùng tên với Horcrux** (CS0121 giữa hai extension cùng tên khi file `using` cả hai namespace): sửa `using` ở chính file
  đó — giữ bản Horcrux, bỏ `using` namespace dự án nếu file không cần gì khác từ đó; không alias, không đụng file extension;
  gộp hai bản là đề xuất riêng.
- **Đường di sản song song** (hệ cũ còn sống cạnh hệ mới): đếm call site đường cũ trước khi thêm vào đường mới — nhánh sót
  lại vẫn chạy, chỉ lệch cấu hình.
- **Tìm mã nguồn package UPM:** định vị thư mục trước theo glob (`Packages/*<tên>*`, `Library/PackageCache/*<tên>*`, hoặc đường `file:` trong `Packages/manifest.json`), kiểm kết quả không rỗng rồi mới grep — không `grep -r` cả `Library/PackageCache`.

## Dữ liệu có kiểu

Nhận chuỗi rồi tự parse là parse hai nơi: che lỗi khỏi log hệ nguồn, mất kiểm tra biên dịch tên field.

> **Nền tảng** — remote config và persistence của Horcrux ép kiểu qua cùng serializer: giá trị có cấu trúc khai generic với
> class dữ liệu thuần, không `string`; JSON hỏng thì hệ tự `LogError` và giữ cache, consumer không `try/catch`. Khớp
> property không phân biệt hoa thường nhưng không đổi tên: đổi tên field thì key cũ rơi thành `null` im lặng, DTO đòi đủ
> khoá thì cả giá trị bị từ chối và máy chạy cache; key thừa luôn bị bỏ qua. Lệch khoá giữa build và console soát bằng tool
> `RemoteConfigDiff`. Chi tiết: `docs/Runtime/RemoteConfigSystem/RemoteConfigSystem.md`.

## Chuyển bản tạm

Bản tạm đã gắn trong asset thì `.meta` bản Horcrux nhận lại GUID của bản tạm, để reference trong prefab, scene không gãy.
Grep nghiệm thu "không còn tên bản tạm" quét `Assets/` (cả Horcrux), không cả repo: spec, plan lịch sử dưới `docs/` giữ tên
cũ nên phép "ra 0" không bao giờ đạt; cây thư mục trong tài liệu cấu trúc viết tên tách dòng (`Thư mục/ Con/`), soát tay.
