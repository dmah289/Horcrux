---
name: merge-audit
description: Dùng khi merge hai nhánh của project Unity — nhất là khi một nhánh có commit dời thư mục — hoặc khi nhận merge commit người khác đã đẩy lên, kể cả `git pull` sinh merge commit; hoặc khi dời commit sang nhánh khác. Merge theo bậc trong worktree riêng, kiểm trước và sau bằng công cụ dựng sẵn trong Horcrux, vì git không báo khi ghép nhầm file hay làm rơi dòng.
---

# merge-audit — merge nhánh Unity, chứng minh không mất gì

| Câu hỏi | Công cụ |
|---|---|
| có commit dời thư mục không, merge mấy bậc, file mới nào phải dời tay | `merge_audit.py plan` |
| dòng nào rơi, file nào bị ghép nhầm, chỗ hai bên sửa sát nhau mà git ghép không hỏi, file nào còn ghi field đã bỏ sau merge | `merge_audit.py lines`, `assets` |
| merge người khác đã đẩy lên có sạch không | `merge_audit.py replay` |
| ghép khối object của prefab, scene conflict | `prefab_yaml.py graft`, `check` |
| dời commit chưa push sang nhánh khác, bản chép có mang đúng thay đổi không | `merge_audit.py move` |

Lệnh, cờ, cách đọc: `docs/Editor/MergeAudit.md`, `docs/Editor/PrefabYaml.md`.

## Luật

- **"Không conflict" không phải bằng chứng merge sạch.** Git dò rename theo độ giống; `.meta` cùng importer giống nhau ~90%,
  prefab dựng lại rớt ngưỡng — thay đổi đổ sang file khác không một dòng báo. Bằng chứng là `lines` và `assets` sau merge.
  `git pull` ra merge commit cũng là merge; con trỏ submodule lùi im lặng khi phía kia đẩy con trỏ cũ.
- **Nhánh có commit dời thư mục thì merge theo bậc** (tới cha commit dời → commit dời → đỉnh) để giữ trọn rename và dời tay file mới sinh ở đường dẫn cũ (tra cứu › Merge theo bậc).
- **Merge trong worktree riêng, ngoài checkout Unity đang mở:** Editor import `.meta` và asset còn dấu conflict, sinh GUID
  mới cho file nó đọc không được. Nhánh đã tách hai phía thì `pull` là merge: dựng worktree trước lệnh merge đầu tiên; file
  developer đang sửa hay đã stage để nguyên.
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
- **Sau merge chạy `compile-check`.** Thứ một bên bỏ mà bên kia còn dùng — API (`compile-check` báo), field dữ liệu
  (`assets` báo) — sửa theo ý định bên bỏ, ghi vào báo cáo; thay đổi chủ ý của bên kia trên cùng dữ liệu giữ nguyên.

## Tra cứu — `merge-audit/reference.md`

| Chạm | Mục |
|---|---|
| dựng worktree, merge từng bậc, gói merge commit, submodule lùi, golden test | Merge theo bậc |
| một nhánh đã migrate dữ liệu (đổi tên, đổi kiểu field, xoá asset nguồn), nhánh kia còn viết theo dữ liệu cũ | Merge qua một lần đổi dữ liệu |
