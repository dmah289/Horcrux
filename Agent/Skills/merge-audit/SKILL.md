---
name: merge-audit
description: Dùng khi merge hai nhánh của project Unity, khi nhận merge commit người khác đã đẩy lên (kể cả `git pull` sinh merge commit), hoặc khi dời commit sang nhánh khác.
---

# merge-audit — merge nhánh Unity, chứng minh không mất gì

| Câu hỏi | Công cụ |
|---|---|
| có commit dời thư mục không, merge mấy bậc, conflict có chạm file Unity import hay cần `compile-check` không | `merge_audit.py plan` |
| dòng nào rơi, chỗ hai bên sửa sát nhau, tham chiếu/field/GUID nào gãy sau merge (1 lệnh gộp cả hai) | `merge_audit.py check` (`lines` + `assets`) |
| giải conflict một file text mà không bỏ phần git đã ghép sạch | `merge_audit.py take` |
| merge người khác đã đẩy lên có sạch không | `merge_audit.py replay` |
| ghép khối object của prefab, scene conflict | `prefab_yaml.py graft`, `check` |
| dời commit chưa push sang nhánh khác, bản chép có mang đúng thay đổi không | `merge_audit.py move` |

Lệnh, cờ, cách đọc: `docs/Editor/MergeAudit.md`, `docs/Editor/PrefabYaml.md`.

## Tư tưởng

- **"Không conflict" không phải bằng chứng merge sạch.** Git dò rename theo độ giống; `.meta` cùng importer giống nhau ~90%,
  prefab dựng lại rớt ngưỡng — thay đổi đổ sang file khác không một dòng báo. Bằng chứng là `lines` và `assets` sau merge.
  `git pull` ra merge commit cũng là merge; con trỏ submodule lùi im lặng khi phía kia đẩy con trỏ cũ.
- **Nhánh có commit dời thư mục thì merge theo bậc** (tới cha commit dời → commit dời → đỉnh) để giữ trọn rename và dời tay file mới sinh ở đường dẫn cũ (tra cứu › Merge theo bậc).
- **Bảo vệ Editor khỏi dấu conflict trên file Unity đọc, không dựng worktree thừa:** Editor import `.meta`, YAML hay `.cs`/`.asmdef` còn dấu conflict sẽ sinh GUID mới hoặc gãy nạp domain — khi Editor đang mở *và* `plan` báo có commit dời thư mục, conflict chạm nhóm file này hoặc cây chính đang bẩn trùng file chạm thì merge trong worktree riêng; ngược lại (`0` commit dời, conflict chỉ ở tài liệu/`Agent/`/`*~/`, cây sạch) thì merge thẳng một bậc tại chỗ. File developer đang sửa hay đã stage luôn để nguyên.
- **Chỉ chạm đúng miền phải phân xử và kiểm một lần ở cuối:** file git đã tự ghép sạch không cần đọc lại luật/memory miền của nó; chỉ nạp thêm luật miền ở nơi phải giải conflict ngữ nghĩa hoặc vá API/dữ liệu gãy. Đưa nhánh đích lên xong chỉ chạy `compile-check` một lần trên project chính khi nhánh có đổi C#/`asmdef`/package (không biên dịch C# hai lần ở cả worktree lẫn checkout chính).
- **File cấu hình gộp hợp hai bên, không chọn một bên:** dependency và scope trong manifest package cùng lock, define symbol
  theo platform, assembly reference của asmdef — chọn một bên là gỡ thứ bên kia đang dùng.
- **Prefab, scene conflict không lấy nguyên một bên:** lấy bản đổi cấu trúc nhiều hơn rồi ghép khối object phía kia bằng
  công cụ, không sửa YAML tay; rồi mở trong Editor xem.
- **Conflict ngữ nghĩa là quyết định của developer** (NT1): hai bên đổi cùng hành vi khác hướng, một bên bỏ tính năng bên
  kia vừa sửa, hai số đo cho cùng thứ. Bày phương án (`workflow` › Thiết kế) theo *giữ gì · mất gì*, hỏi.
- **Mọi dòng công cụ báo đều được phân loại:** *chủ ý* (nêu lý do) hay *rơi* (sửa ngay). Lỗi có sẵn ở một cha thì báo,
  không sửa trong merge.
- **Test golden đổi vì schema đổi thì chứng minh tương đương trước khi ghi mốc mới.**
- **Dời commit sang nhánh khác là chép rồi lùi, theo thứ tự đó:** nhánh nguồn chỉ lùi khi bản chép trên đích đã chứng
  minh mang đúng thay đổi; commit đã lên remote thì chỉ chép, vì lùi là viết lại lịch sử người khác đã kéo. Conflict
  text hay con trỏ submodule rẽ nhánh khi chép là conflict merge, giải theo các luật ở đây.
- **Merge đã lên remote thì sửa bằng commit mới**, không amend, không force push.
- **Sau merge có chạm C#/`asmdef`/package thì chạy `compile-check` một lần.** Thứ một bên bỏ mà bên kia còn dùng — API (`compile-check` báo), field dữ liệu (`check`/`assets` báo) — sửa theo ý định bên bỏ, ghi vào báo cáo; thay đổi chủ ý của bên kia trên cùng dữ liệu giữ nguyên.

## Tra cứu — `merge-audit/reference.md`

| Chạm | Mục |
|---|---|
| dựng worktree, merge từng bậc, gói merge commit, submodule lùi, golden test | Merge theo bậc |
| một nhánh đã migrate dữ liệu (đổi tên, đổi kiểu field, xoá asset nguồn), nhánh kia còn viết theo dữ liệu cũ | Merge qua một lần đổi dữ liệu |
