# role-learn — tra cứu

## Ống kính

Câu hỏi người làm vai trò đó tự hỏi khi làm ra asset hay thiết kế. Phiên học chỉ đọc mục của các vai trò nhiệm vụ chạm; dùng câu hỏi để
soi bằng chứng và để hỏi developer, không chép câu trả lời thành khối khi chưa có bằng chứng. Mọi vai trò đều hỏi thêm:
*vai trò nào ràng buộc mình ở đây, mình ràng buộc ai?* Trước khi nháp khối, kê mọi chi tiết thấy, nghe được của nhiệm vụ
theo từng vai trò (chữ: màu, viền, bóng, font · hình · hiệu ứng · chuyển động · âm); chi tiết chưa có câu *vì sao* thì hỏi,
hoặc ghi ở Bàn giao là chưa học.

### Art2D

Trong màn chơi:

- Người chơi phân biệt vật này với vật khác trong bao lâu, ở cỡ nhỏ nhất, trên nền nào, khi bị che một phần?
- Trạng thái nào (chọn được, bị khoá, ẩn, sắp hết) phải đọc ra chỉ bằng hình, không cần chữ?
- Hình khối, màu, viền phục vụ đọc nhanh hay phục vụ đẹp — khi hai thứ va nhau thì chọn gì?
- Bộ vật mở rộng thế nào khi thêm chủ đề, biến thể mà không vỡ phong cách?
- Giới hạn kỹ thuật nào (atlas, cỡ texture, số lớp vẽ) đã định hình asset?

Trên màn, popup, HUD:

- Người chơi cần làm gì trên màn này, và mắt đi theo thứ tự nào để làm được?
- Thứ gì phải thấy ngay, thứ gì được phép chìm; nút chính khác nút phụ ở đâu?
- Ngón cái chạm tới đâu; vùng an toàn, tỉ lệ màn khác nhau làm bố cục co thế nào?
- Popup này chen vào luồng chơi ở đâu, đóng bằng cách nào, có làm người chơi mất nhịp không?
- Chữ dài nhất, ngôn ngữ dài nhất, số lớn nhất còn vừa không?
- Màu chữ, viền, bóng đổ chọn theo nền nào, nói cảm xúc gì; vì sao viền màu đó mà không màu khác?
- Màn này dùng lại khuôn nào của màn khác; khác khuôn thì vì sao?
- Phần thưởng trông đáng muốn tới đâu, và người chơi thấy mình còn cách nó bao xa?

### Art3D

- Góc camera, khoảng cách nhìn quyết định chi tiết nào đáng giữ?
- Ngân sách tam giác, texture, draw call của máy thấp nhất là bao nhiêu, và đã cắt ở đâu?
- Chất liệu, ánh sáng làm vật đọc được hình khối hay chỉ để đẹp?
- Phong cách giữ nhất quán thế nào giữa các model do nhiều người làm?

### VFX

- Hiệu ứng báo cho người chơi điều gì: thành công, nguy hiểm, phần thưởng, chuyển trạng thái?
- Mạnh tới đâu thì vừa — không che gameplay, không lấn hiệu ứng quan trọng hơn?
- Nhịp của hiệu ứng khớp với anim, âm thanh, thao tác ở mốc nào?
- Giá trên máy thấp (overdraw, số hạt, shader) là bao nhiêu; bản giảm trông ra sao?

### Anim

- Chuyển động nói gì về vật: nặng, nhẹ, vui, gấp?
- Thời lượng, ease, độ vượt chọn theo cảm giác nào; nhanh hơn hay chậm hơn thì mất gì?
- Người chơi có phải chờ anim xong mới thao tác tiếp không; được bỏ qua không?
- Anim nào lặp lâu (idle) và có gây mỏi mắt không?

## Ống kính GameDesign, Audio, Monetization

### GameDesign

- Luật này tạo ra quyết định gì cho người chơi; bỏ đi thì game mất gì?
- Độ khó tăng theo trục nào (số vật, thời gian, vật cản, ít nước đi) và nghỉ ở đâu?
- Thứ mới giới thiệu lúc nào, dạy bằng cách nào, người chơi hiểu sai thì thấy gì?
- Kinh tế: nguồn và chỗ tiêu của mỗi loại tiền, booster; người chơi hết tài nguyên thì đi đâu?
- Level Design: level này dạy, thử hay thưởng; điểm khó nằm ở đâu và vì sao ở đó?
- LiveOps: sự kiện, cấu hình từ xa đổi gì mà không cần build mới; đo bằng chỉ số nào?

### Audio

- Âm này báo điều gì, và người chơi tắt tiếng thì mất thông tin gì?
- Âm lặp nhiều lần mỗi phút có gây mệt không; biến thể nào chống lặp?
- Âm nào được ưu tiên khi nhiều âm cùng phát?
- Nhạc đổi theo trạng thái chơi ở đâu?

### Monetization

- Chỗ mời xem quảng cáo, mời mua nằm ở khoảnh khắc nào của cảm xúc người chơi?
- Người chơi được gì, mất gì nếu từ chối; có cảm giác bị phạt không?
- Tần suất, giới hạn mỗi phiên, mỗi ngày chọn theo đánh đổi doanh thu và giữ chân nào?
- Gói, giá phân tầng thế nào; người mới và người chơi lâu thấy gì khác nhau?
- Chỉ số nào quyết định giữ hay bỏ một chỗ đặt?

## Bằng chứng

Bằng chứng cho biết *cái gì* đã được làm; *vì sao* đi theo lời developer. Đọc bằng công cụ có sẵn, không viết tool mới:

| Nguồn | Đọc bằng | Lấy ra |
|---|---|---|
| commit, diff của task nguồn | `git show --stat`, `git diff` theo đường dẫn asset | thứ nào thêm mới, thứ nào đổi; trước–sau của số, sprite, bố cục |
| prefab, scene | `docs/Editor/PrefabYaml.md` | cây phần tử, neo, cỡ, thứ tự lớp |
| ảnh demo, ảnh chụp máy | `docs/Editor/UIReskin.md` (`DemoCompare`) | khoảng cách, cỡ, màu đo bằng số |
| video demo | `docs/Editor/VideoDemo.md` | thời lượng, ease, thứ tự xuất hiện |
| Spine | `docs/Editor/SpineJson.md` | track, sự kiện, thời lượng anim |
| hạt, material trên Canvas | `docs/Editor/ParticleCanvasMaterials.md` | số hạt, material, lớp vẽ |
| bảng cấu hình, remote config | file cấu hình, sheet (chỉ đọc) | số đã chốt, cột mới, số đổi |
| tài liệu module, spec của task | `Ngữ cảnh đã chốt`, `Cố ý không làm` | quyết định developer đã nói, thứ cố ý bỏ |
| transcript phiên triển khai | `Agent/Tools~/context_audit.py digest --session <id>`, `--show <#>` | lời developer, lựa chọn bấm trong hộp hỏi (dòng `[hỏi]`): phương án nào agent đề xuất, developer chọn |

Mỗi khối nháp ghi kèm bằng chứng nó dựa vào để developer soát; bằng chứng không vào file vai trò.

**Sổ tay** — số, kiểu đã vào game chưa chắc là quyết định của một vai trò: có thể là phương án agent đề xuất mà developer
bấm chọn, mặc định của thư viện, hay chữ developer đặt tạm chờ art. Trước khi hỏi *vì sao* một vai trò chọn nó, tra ai
chọn (dòng `[hỏi]` của transcript, prefab gốc của thư viện) rồi ghi người chọn vào khối; chỉ hỏi lý do của thứ một vai trò
đã chọn, thứ còn tạm thì thành câu hỏi ở `Questions.md`.

## Brief

Developer đồng ý dòng `Học` ở Bàn giao thì viết brief vào chat, đủ để phiên mới không cần lịch sử phiên cũ:

```
Học <nhiệm vụ> · <Game> · <thêm mới | thay đổi>
Vai trò     <VaiTrò ra quyết định trước, vai trò bị ràng buộc sau>
Mục tiêu    <điều đáng học, một câu>
Nguồn       commit <hash> · asset <đường dẫn> · demo <đường dẫn> · spec, tài liệu module <đường dẫn>
Developer nói  <nguyên văn lý do, quyết định developer đã nêu trong task; không có thì "chưa có">
Hỏi thêm    <câu hỏi agent cần developer trả lời>
Đọc         Agent/horcrux.md → skill role-learn → GameKnowledge~/README.md → Projects/<Game>/Description/Description.md → <VaiTrò>.md của từng vai trò
```

Một nhiệm vụ một brief, gồm mọi vai trò nó chạm; nhiều nhiệm vụ thì nhiều brief.

## Lên General

Cuối phiên, với mỗi khối vừa ghi hay vừa tăng `gặp n`: tìm khối cùng tình huống ở dự án khác cùng dòng. Đủ cổng ở
`GameKnowledge~/README.md` › Lên `General` thì đề xuất bản khái quát kèm dòng `Từ:`; chưa đủ thì nói thiếu gì (dự án thứ hai,
tham khảo thị trường) và chỉ ghi khi developer muốn, với nhãn *giả thuyết từ một dự án*. Khối `General` đang có mà dự án
mới làm khác thì đề xuất sửa `Áp khi` hoặc tách hai tình huống, không ghi đè.
