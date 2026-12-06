Code: `Agent/Tools~/knowledge_html.py`

# KnowledgeHtml — dựng trang và mục lục của kho GameKnowledge

Đọc `Description.md`, các file vai trò và `Questions.md` của một dự án hay dòng game trong `GameKnowledge~`, rồi viết lại
mục `## Mục lục` của `Description.md` và sinh `Description/Description.html`. Chạy cuối mỗi phiên học (`role-learn`)
sau khi ghi khối; model không viết HTML hay mục lục bằng tay.

## Ngữ cảnh đã chốt

| Mục | Chốt |
|---|---|
| Người dùng | agent cuối phiên học; developer mở `.html` để đọc |
| Đầu vào | khuôn khối, khuôn câu hỏi, bảng tên vai trò ở `GameKnowledge~/README.md` — tên và icon vai trò đọc từ bảng đó, không chép vào script; thiếu icon thì dùng `circle` |
| Thư viện trên trang | font Be Vietnam Pro, icon Lucide 0.468.0, Mermaid 11.4.1 (chỉ nạp khi có ràng buộc hay liên quan) — từ CDN, ghim phiên bản; mất mạng thì chữ, bảng vẫn đủ, sơ đồ hiện mã nguồn |
| Đầu ra | mục `## Mục lục` của `Description.md` (từ dòng đánh dấu tới mục `##` kế tiếp) · `Description.html` |
| Chỗ đặt | `Agent/Tools~/`: Unity không import; kho nằm trong `GameKnowledge~` vì cùng lý do |
| Phụ thuộc | thư viện chuẩn Python; chạy được bằng `-I` |

**Cố ý không làm:** trang cho từng vai trò · sửa khối sai khuôn · ghi ngày dựng lên trang (dựng lại khi kho không đổi thì
không ra diff).

## Lệnh

```
python -X utf8 -I Agent/Tools~/knowledge_html.py build [<thư mục> ...]
```

`<thư mục>` là `GameKnowledge~/Projects/<Game>` hoặc `GameKnowledge~/General/<Dòng>`; bỏ trống thì dựng mọi dự án và dòng.
Sửa script thì thử trên thư mục fixture ngoài kho (scratchpad: `Description/Description.md` có dòng đánh dấu mục lục, một
file vai trò có khối đúng và khối sai khuôn, `Questions.md`), không tạo dự án giả trong kho: sót lại là lọt vào commit và
vào lần dựng không đối số. Sau đó dựng lại cả kho: kho không đổi thì không ra diff.

## Đọc kết quả

```
Projects/<Game>/Description/Description.html: 2 vai trò, 5 khối, 1 câu hỏi
SAI KHUÔN Projects/<Game>/Art2D.md: khối "<tiêu đề>" sai dòng nhãn: `2026-12` · vấp 1
```

| Dòng | Nghĩa | Làm |
|---|---|---|
| `<html>: n vai trò, …` | đã dựng; số khối khớp số khối vừa ghi | mở `.html` soát |
| `SAI KHUÔN … sai dòng nhãn` | dòng ngay dưới `### ` không theo khuôn ở README (tháng, `gặp n`, loại, nguồn) | sửa khối rồi chạy lại |
| `SAI KHUÔN … vai trò lạ` | `Ràng buộc từ`, `Liên quan` trỏ tên không có trong bảng vai trò | sửa tên |
| `SAI KHUÔN … khối không có` | `Ràng buộc từ`, `Liên quan` trỏ tiêu đề không khớp nguyên văn khối nào của vai trò đó | chép đúng tiêu đề, hay ghi khối đích trước |
| `SAI KHUÔN … hiện thực trỏ …` | `Hiện thực` trỏ skill, rule, mục (`#` tiêu đề trong `SKILL.md`, `RULE.md`, `reference.md`) hay tài liệu không có; khối `General` trỏ tài liệu ngoài Horcrux | sửa con trỏ; tài liệu dự án chỉ ở khối `Projects/` |
| `SAI KHUÔN … không phải tên vai trò` | file `.md` cạnh `Description/` không mang tên vai trò | đổi tên hay dời |

Mã thoát 1 khi có dòng `SAI KHUÔN`; trang vẫn dựng để xem. File vai trò đã tách thành thư mục `<VaiTrò>/` thì mỗi file là
một chủ đề, mục lục ghi `chủ đề › khối`.

## Trang có gì

Mục lục bên trái (vai trò kèm icon, số khối) · đầu trang: tên, dòng game, bốn số — vai trò có khối, khối, khối *chưa xác
nhận*, câu hỏi chờ · Tổng quan (phần `Description.md` trước `## Mục lục`) · ô tìm và nút lọc theo loại, theo nguồn ·
mỗi vai trò một phần, mỗi khối một thẻ: viền trái màu theo loại (*thêm mới* xanh, *thay đổi* cam), nhãn màu theo nguồn,
viền đứt khi *suy luận, chưa xác nhận* · liên hệ giữa vai trò: sơ đồ nét liền vai trò ra quyết định → vai trò bị ràng
buộc, nét chấm cho liên quan, kèm bảng · phía developer: bảng khối → tri thức developer dựng, đo nó · bảng câu hỏi đang chờ.
