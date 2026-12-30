---
name: changelog
description: Dùng khi developer nhờ viết changelog từ commit A tới B cho QA và người nhận build.
---

# changelog — bản build khác gì, test ở đâu

Người đọc là QA và người nhận build: họ cần biết **cái gì khác** và **test ở đâu** để chọn chỗ kiểm; cách sửa, tên class
không giúp gì. Chi tiết nằm ở ticket — changelog là mục lục trỏ vào đó.

## Tư tưởng

### Nguồn

- **Viết từ commit và diff trong khoảng A–B, tính cả chính A** (`A^..B`): developer đưa A là commit đầu cần ghi. Kể cả
  phần Horcrux đổi giữa hai con trỏ submodule ở đầu và cuối khoảng — nó cũng vào build. Message mơ hồ thì đọc thân commit, `--stat`, diff; không đoán. Không biết test ở đâu thì hỏi developer.
- **Ghi thay đổi chính của mỗi chức năng tính tới B, không ghi quá trình:** bao nhiêu commit cũng gộp thành một dòng nói
  chức năng đó giờ khác trước A ra sao; thêm rồi sửa trong cùng khoảng là một dòng `[New]`, thêm rồi bỏ thì không có dòng
  nào. Commit sau có thể đảo commit trước, nên kiểm trạng thái ở B, không chép message.
- **Chỉ ghi thứ build hoặc người dùng tool thấy khác.** Tài liệu, luật cho agent, merge, sync thì bỏ; refactor chạm luồng
  người chơi đi qua thì ghi một dòng `[Change]` để QA kiểm hồi quy.
- **Mã ticket lấy từ commit hay tên nhánh**, không bịa; không có thì bỏ trống.

### Hình dạng

- **Mục lớn là tag** (`[New]` `[Fix]` `[Change]` `[Remove]`), không chia theo tính năng; tag không có dòng nào thì bỏ mục.
- **Mỗi tính năng hay task một dòng chính**, không theo commit: mở bằng tên tính năng, nói nó làm gì cho người chơi. **Ca
  QA cần kiểm** (ca biên, thứ tự, khi nào không xảy ra) là gạch con ngắn dưới dòng đó; đủ ca để test, không kể cách làm.
- **Thay đổi và setup tách hẳn:** dòng thay đổi và ca kiểm chỉ nói thứ QA thấy trên build; key, console, cấu hình, bước
  build dồn về mục Cần chú ý, để QA đọc phần thay đổi không vướng việc của người setup.
- **Dòng ngắn, chỉ ý chính** — cả dòng Cần chú ý; từng trường, từng giá trị ở ticket hay tài liệu.
- **Test ở đâu** viết bằng thứ thấy trên màn (màn, nút, level, cheat), không đường dẫn file; một chỗ chính là đủ.
- **Khối changelog dán thẳng được**; ngoài khối chỉ nói phạm vi: từ A tới B, commit nào bỏ, vì sao.

### Cần chú ý

Chỗ duy nhất cho lưu ý setup, đặt cuối khối. Chỉ có khi khoảng A–B có: **key Remote Config** mới, đổi tên, đổi giá trị mặc định · **cheat**, lệnh debug mới · đụng
**ads, IAP, SDK** (code gọi, package, cấu hình). Không có thì bỏ cả mục. Soát bằng **diff**, không chỉ message — commit
ít khi nói đã đổi key. Mỗi dòng nói việc người nhận phải làm, ví dụ key đổi tên thì console đổi cùng lần phát hành.

## Tra cứu — `changelog/reference.md`

| Chạm | Mục |
|---|---|
| dựng khối changelog: khuôn, độ dài dòng, cách đưa vào chat | Khuôn |
