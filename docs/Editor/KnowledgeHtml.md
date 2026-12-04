Code: `Agent/Tools~/knowledge_html.py`

# KnowledgeHtml — dựng trang và mục lục của kho GameKnowledge

Đọc `Description.md`, các file vai trò và `Questions.md` của một dự án hay dòng game trong `GameKnowledge~`, rồi viết lại
mục `## Mục lục` của `Description.md` và sinh `Description/Description.html` tự chứa. Chạy cuối mỗi phiên học (`role-learn`)
sau khi ghi khối; model không viết HTML hay mục lục bằng tay.

## Ngữ cảnh đã chốt

| Mục | Chốt |
|---|---|
| Người dùng | agent cuối phiên học; developer mở `.html` để đọc |
| Đầu vào | khuôn khối, khuôn câu hỏi, bảng tên vai trò ở `GameKnowledge~/README.md` — tên vai trò đọc từ bảng đó, không chép vào script |
| Đầu ra | mục `## Mục lục` của `Description.md` (từ dòng đánh dấu tới mục `##` kế tiếp) · `Description.html` |
| Chỗ đặt | `Agent/Tools~/`: Unity không import; kho nằm trong `GameKnowledge~` vì cùng lý do |
| Phụ thuộc | thư viện chuẩn Python; chạy được bằng `-I` |

**Cố ý không làm:** trang cho từng vai trò · biểu đồ quan hệ vai trò (bảng đủ khi tham chiếu chéo còn ít) · sửa khối sai
khuôn.

## Lệnh

```
python -X utf8 -I Agent/Tools~/knowledge_html.py build [<thư mục> ...]
```

`<thư mục>` là `GameKnowledge~/Projects/<Game>` hoặc `GameKnowledge~/General/<Dòng>`; bỏ trống thì dựng mọi dự án và dòng.

## Đọc kết quả

```
Projects/<Game>/Description/Description.html: 2 vai trò, 5 khối, 1 câu hỏi
SAI KHUÔN Projects/<Game>/UI.md: khối "<tiêu đề>" sai dòng nhãn: `2026-12` · vấp 1
```

| Dòng | Nghĩa | Làm |
|---|---|---|
| `<html>: n vai trò, …` | đã dựng; số khối khớp số khối vừa ghi | mở `.html` soát |
| `SAI KHUÔN … sai dòng nhãn` | dòng ngay dưới `### ` không theo khuôn ở README (tháng, `gặp n`, loại, nguồn) | sửa khối rồi chạy lại |
| `SAI KHUÔN … vai trò lạ` | `Ràng buộc từ` trỏ tên không có trong bảng vai trò | sửa tên |
| `SAI KHUÔN … không phải tên vai trò` | file `.md` cạnh `Description/` không mang tên vai trò | đổi tên hay dời |

Mã thoát 1 khi có dòng `SAI KHUÔN`; trang vẫn dựng để xem. File vai trò đã tách thành thư mục `<VaiTrò>/` thì mỗi file là
một chủ đề, mục lục ghi `chủ đề › khối`.

## Trang có gì

Tổng quan (phần `Description.md` trước `## Mục lục`) · mỗi vai trò một phần, mỗi khối một thẻ với nhãn màu theo loại
(*thêm mới*, *thay đổi*) và theo nguồn (*developer nói*, *bộ phận xác nhận*, *suy luận, chưa xác nhận*, *thị trường*) ·
bảng ràng buộc chéo dựng từ trường `Ràng buộc từ` · bảng câu hỏi đang chờ.
