---
name: changelog
description: Dùng khi developer nhờ viết changelog từ commit A tới B — mục lớn theo tag New, Fix, Change, Remove; mỗi dòng ngắn một thay đổi mở bằng tên tính năng, kèm chỗ test; mục Cần chú ý khi có key Remote Config mới, cheat, hay đụng ads, IAP, SDK.
---

# changelog — bản build khác gì, test ở đâu

Người đọc là QA và người nhận build: họ cần biết **cái gì khác** và **test ở đâu** để chọn chỗ kiểm; cách sửa, tên class
không giúp gì. Chi tiết nằm ở ticket — changelog là mục lục trỏ vào đó.

## Nguồn

- **Viết từ commit và diff trong khoảng A–B, tính cả chính A** (`A^..B`): developer đưa A là commit đầu cần ghi. Kể cả
  phần Horcrux đổi giữa hai con trỏ submodule ở đầu và cuối khoảng — nó cũng vào build. Message mơ hồ thì đọc thân commit, `--stat`, diff; không đoán. Không biết test ở đâu thì hỏi developer.
- **Ghi trạng thái ở B, không ghi chuỗi sửa:** tính năng thêm rồi sửa trong cùng khoảng là một dòng `[New]`; thêm rồi bỏ
  thì không có dòng nào.
- **Chỉ ghi thứ build hoặc người dùng tool thấy khác.** Tài liệu, luật cho agent, merge, sync thì bỏ; refactor chạm luồng
  người chơi đi qua thì ghi một dòng `[Change]` để QA kiểm hồi quy.
- **Mã ticket lấy từ commit hay tên nhánh**, không bịa; không có thì bỏ trống.

## Hình dạng

```
**Changelog <A>..<B>**

[New]
- <MÃ> <Tính năng>: <cái gì khác, nói bằng thứ người chơi thấy> — test: <màn, cách vào, cheat rút đường>
  + <một ca cần kiểm: ca biên, thứ tự, khi nào không xảy ra>

[Fix] · [Change] · [Remove] — cùng dạng

:warning: **Cần chú ý**
- <việc phải làm hoặc rủi ro, kèm tên key, cheat, SDK>
```

- **Mục lớn là tag**, theo thứ tự `[New]` `[Fix]` `[Change]` `[Remove]`; tag không có dòng nào thì bỏ mục. Không chia mục
  theo tính năng, không gắn tag ở đầu từng dòng.
- **Trong mục, mỗi tính năng hay task một dòng chính**, không theo commit: mở bằng tên tính năng, nói nó làm gì cho người
  chơi. **Các ca QA cần kiểm** (ca biên, thứ tự, khi nào không xảy ra) là **gạch con ngắn** dưới dòng đó, mỗi ca một gạch;
  đủ ca để test, không kể cách làm.
- **Mỗi dòng ~10–20 chữ, chỉ ý chính** — cả dòng Cần chú ý: không liệt kê từng trường, từng giá trị; thứ đó ở ticket
  hoặc tài liệu.
- **Test ở đâu** viết bằng thứ thấy trên màn (màn, nút, level, cheat), không đường dẫn file; một chỗ chính là đủ.
- **Khối changelog dán thẳng được:** đưa trong khối code markdown — chat hiển thị đã render thì copy mất gạch đầu dòng; ngoài khối, trong chat chỉ nói phạm vi: từ A tới B, commit nào bỏ, vì sao.

## Cần chú ý

Chỉ có khi khoảng A–B có: **key Remote Config** mới, đổi tên, đổi giá trị mặc định · **cheat**, lệnh debug mới · đụng
**ads, IAP, SDK** (code gọi, package, cấu hình). Không có thì bỏ cả mục. Soát bằng **diff**, không chỉ message — commit
ít khi nói đã đổi key. Mỗi dòng nói việc người nhận phải làm, ví dụ key đổi tên thì console đổi cùng lần phát hành.
