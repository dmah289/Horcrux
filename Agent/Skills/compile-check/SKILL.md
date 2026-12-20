---
name: compile-check
description: Dùng sau mỗi task sửa code C# trong project Unity, trước khi báo xong hay commit — một lệnh chạy build, Unity recompile và test EditMode rồi in gọn; không chép tay chuỗi ba lệnh vào plan hay task.
---

# compile-check — một lệnh kiểm sau mỗi task

Công cụ: `verify.sh`; `define_check.py` cho nhánh của nền tảng khác — lệnh, cờ, tên csproj, cách đọc
từng dòng kết quả ở `docs/Editor/CompileCheck.md`.

## Luật

- **Mỗi task code kết bằng một lần `verify.sh`, chạy khi phần code đã xong** — không sau mỗi sửa nhỏ giữa chừng; sửa lỗi
  verify báo thì chạy lại một lần. Báo cáo dán dòng tool in ra, không viết "đã compile sạch"; xanh luôn kèm phạm vi
  chưa phủ — test ngoài phần tool chọn, nhánh define khác, PlayMode. Editor chưa mở hay thiếu builder là **chưa kiểm**,
  không phải xanh.
- **Kiểm đúng phạm vi task:** tool chỉ chạy test bị chạm bởi file đổi; đụng thứ dò tên không thấy (reflection, chuỗi tên
  type), trước merge hay release thì chạy cả assembly. Task chạm Horcrux luôn kèm csproj và assembly test của Horcrux.
- **Fail mới là của task, fail có sẵn thì không.** Báo cáo tách hai nhóm theo nhãn tool gắn; fail có sẵn báo một dòng, không
  sửa trong task, không chạy lại để đổi kết quả. Mốc không ở bản trước task (vừa pull, task trước dở) thì chạy một lần trước
  khi sửa hay merge.
- **Verify chỉ biên dịch nhánh của target đang mở:** task sửa code bọc define của nền tảng khác (`#if UNITY_IOS` khi
  target là Android) thì kiểm thêm nhánh đó bằng `define_check.py`, dán dòng nó in cạnh dòng verify; không chạy được là
  nhánh đó chưa kiểm.
- **Editor mở thì recompile là phép kiểm biên dịch;** lỗi build ngay sau khi thêm, dời, pull file là lỗi tạm (csproj chưa
  có file) — recompile mới là sự thật.
- **Không đổi cây làm việc (pull, checkout, merge) khi tool đang chạy:** Editor nạp file giữa lượt, kết quả không thuộc bản
  nào. Ngay sau khi đổi cây, tool tự chờ Editor import xong; không dựng vòng chờ bên ngoài.
- **PlayMode không qua tool này** (cần Play, chiếm Editor): developer chạy trong Test Runner.
- **Plan, task chỉ ghi một dòng lệnh**; không chép ba bước build–recompile–test.
