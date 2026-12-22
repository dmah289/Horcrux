---
name: weekly-report
description: Dùng khi developer nhờ viết báo cáo tuần trong khoảng hai ngày A tới B — tổng hợp việc developer đã commit ở cả dự án chính và Horcrux thành báo cáo gọn, đủ chi tiết cho Dev Manager đánh giá.
---

# weekly-report — báo cáo tuần cho Dev Manager

Người đọc là Dev Manager cần nắm rõ developer đã làm gì trong tuần để đánh giá tiến độ và chất lượng công việc. Báo cáo
phải ngắn gọn, dễ quét nhưng đủ chi tiết kỹ thuật và giá trị mang lại để thấy rõ khối lượng thực tế đã hoàn thành.

## Nguồn và phạm vi

- **Lấy từ commit thật của chính developer** ở cả dự án chính và submodule Horcrux trong trọn khoảng `[A, B]` (mặc định
  theo tác giả cấu hình trong git hiện tại, trừ khi developer chỉ định khác; quét đủ các nhánh và lấy trọn khung giờ từ
  đầu ngày `A` tới hết ngày `B` để tránh git cắt theo giờ hiện tại).
- **Lọc nhiễu:** bỏ commit của người khác, merge, đồng bộ, hay commit chỉ trỏ lại submodule.
- **Bằng chứng trước, không suy đoán:** message chưa rõ thì đọc thêm thân commit, `--stat` hoặc diff để nắm đúng công
  việc; commit ngoài khung ngày để cho tuần tương ứng; ngày không có commit thì chỉ nhắc một dòng ngoài báo cáo.

## Thống nhất góc nhìn sản phẩm

- **Không tách Horcrux khỏi dự án chính:** mọi công việc ở Horcrux đều trình bày thống nhất như phần việc developer làm
  trực tiếp cho dự án; không nhắc các khái niệm nội bộ như "Horcrux", "submodule", "framework dùng chung".
- **Không lộ bản tạm khi đã có kế hoạch chuẩn hoá:** hệ thống đang triển khai bản tạm kèm plan để developer viết lại lên
  hệ chung thì trình bày như bản chính thức, tuyệt đối không gọi là "bản tạm" hay nhấn mạnh trạng thái tạm.

## Bao phủ và cách trình bày

- **Gom theo nhóm mảng việc, chia gạch đầu dòng ngắn:** tổ chức theo các nhóm lớn (tính năng, tối ưu, sửa lỗi, công cụ
  Editor/kiểm thử...) và tách từng đầu việc thành gạch đầu dòng súc tích, dễ quét — không viết dồn thành đoạn văn dài
  hay liệt kê rời rạc từng commit.
- **Đủ ý nhưng không sa đà chi tiết code:** mỗi gạch nêu rõ việc làm được gì và giá trị mang lại cho sản phẩm/quy
  trình; tránh nhồi tên class, tên hàm hay chi tiết kỹ thuật vụn không giúp Dev Manager đánh giá bức tranh chung.
- **Đầy đủ các mảng việc của developer:** liệt kê rõ cả hệ thống tính năng, sửa lỗi, công cụ Editor, tối ưu và refactor
  kỹ thuật như các task chính thức, không gộp sơ sài làm mờ công sức.
- **Khái quát việc hạ tầng agent:** quy tắc, tài liệu hoặc công cụ hỗ trợ agent chỉ tóm lược gọn thành ý khái quát.
- **Số liệu có chọn lọc:** chỉ giữ con số thể hiện quy mô hoặc kết quả đo được (số lượng màn/asset xử lý, mức cải thiện
  hiệu năng, độ phủ kiểm thử...).
- **Việc còn lại (nếu có):** chỉ nêu khi thật sự có hạng mục dở dang ảnh hưởng bàn giao hoặc phát hành (đang tắt, chờ
  chơi thử, việc cần làm lúc release); không đưa hệ thống tạm có plan vào mục này.
