# merge-audit — tra cứu

## Merge theo bậc

> **Nền tảng** — rename nguyên vẹn (`-X find-renames=100%`) không kéo theo directory rename: file mới phía kia ở thư mục cũ
> nằm lại thư mục cũ. Windows giới hạn 260 ký tự đường dẫn: vượt thì `worktree add` báo `Could not reset index file`,
> `worktree remove` báo `Filename too long`. Con trỏ submodule: phía kia đẩy con trỏ cũ (máy họ chưa cập nhật submodule),
> phía này không đổi so với base, git lấy bản cũ; pull fast-forward thì dấu hiệu là `git status` báo submodule `M` ngay sau
> pull.

**Sổ tay** — hai đường theo kết quả `plan <đích> <nhánh>`:

- **Đường gọn** (`0` commit dời, `0` cặp sai GUID, `0` conflict chạm file Unity import/compile, cây chính không bẩn trùng file chạm):
  1. `git merge --no-ff --no-commit -X find-renames=100% <nhánh>` ngay trên checkout đang mở → giải các khối text bằng `merge_audit.py take` hoặc công cụ sửa file → commit merge.
  2. `merge_audit.py check` (chạy gộp `lines` + `assets`; không chạm `.meta`/YAML/C#/submodule thì `assets` thoát tức thì) → phân loại từng dòng (*chủ ý* / *rơi*); có dòng *rơi* thì sửa.
  3. Có đổi C#/`asmdef`/package mới chạy `compile-check` 1 lần cuối.

- **Đường theo bậc / worktree** (có commit dời thư mục, cặp sai GUID, cây chính bẩn trùng file chạm, hoặc Editor đang mở mà có conflict trên `.meta`/YAML/C#/`asmdef`):
  1. Worktree đường dẫn ngắn: `git -c core.longpaths=true worktree add <thư mục tạm> <đích> --detach` (gỡ cũng kèm cờ đó; không `stash` checkout chính).
  2. Mỗi bậc: `git merge --no-ff --no-commit -X find-renames=100% <mốc bậc>` → `git mv` file lạc thư mục → giải conflict (`take`, `prefab_yaml.py graft`) → commit bậc (1 bậc thì `git add` + `git write-tree`).
  3. Gói một merge commit hai cha: `git commit-tree <tree cuối> -p <đích> -p <nhánh> -F <message>`, rồi chạy `merge_audit.py check <merge>` và đọc `git show --remerge-diff <merge>`. Chỉ chạy `define_check.py --source` khi cần kiểm biên dịch trên worktree mà chưa được đưa về checkout chính; còn sắp `--ff-only` về project chính rồi chạy `compile-check` thì bỏ qua `define_check` để không biên dịch hai lần.
  4. `git merge --ff-only <merge>` ở checkout chính, xoá worktree; có đổi C#/`asmdef`/package thì chạy `compile-check` ở project chính. Báo cáo quyết định đã áp, phân loại phát hiện và prefab/scene/kịch bản cần developer mở xem hoặc chơi thử (`workflow` › Nghiệm thu).

**Sổ tay** — submodule lùi: trả con trỏ bằng commit mới, báo người đẩy. Golden đổi vì schema: đưa field vừa bỏ trở lại đầu
ra, hash phải khớp mốc cũ; khớp mới ghi mốc mới, kèm comment cách tái lập. Prefab ghép xong: fileID không trùng, cây
Transform (`m_Children` ↔ `m_Father`) khớp — `prefab_yaml.py check`.

## Merge qua một lần đổi dữ liệu

> **Nền tảng** — Unity đọc YAML theo tên field: khoá không còn field nào nhận thì bỏ qua không báo, field mới thiếu khoá
> thì nhận giá trị khởi tạo. `[FormerlySerializedAs]` chỉ đổi tên, không đổi kiểu hay đơn vị.

Dấu hiệu: conflict dồn vào file dữ liệu (level, config) đúng dòng một field, hoặc `assets` báo `<Script>.<field> — cha k bỏ`
hay tham chiếu gãy tới asset cha k đã xoá. Nguy hiểm nhất là file **không** conflict: file mới và file git tự ghép của nhánh
viết trên dữ liệu cũ merge sạch mà mang giá trị mặc định.

**Sổ tay** — một lượt đã chạy được:

1. Tìm commit migrate ở nhánh đích (`git log` trên file conflict) và đọc luật đổi của nó: commit message, công cụ migrate, hay
   so một file trước–sau.
2. Dựng bảng ánh xạ từ object git, không từ trí nhớ: asset nguồn đã xoá thì đọc `.meta` và nội dung ở `<commit xoá>^`
   (GUID → tên → giá trị mới), giá trị mới lấy từ code đích (enum, hằng).
3. Giải conflict: lấy bản nhánh nội dung, đổi field cũ sang mới bằng script tạm theo bảng; quét **toàn cây merge** tìm khoá
   cũ, không chỉ file conflict.
4. Hai phép đối chiếu: file nhánh nội dung không đổi giá trị cũ so với base thì giá trị mới phải trùng bản migrate của
   nhánh đích; file nhánh nội dung có đổi thì giữ theo họ (sửa thiết kế) và liệt kê vào báo cáo.
5. `assets` sau merge: mục field đã bỏ và tham chiếu gãy về 0; `lines` chỉ còn đúng các dòng field đã đổi.

Bảng ánh xạ của một lần migrate cụ thể là từ vựng dự án: ghi ở memory dự án khi còn nhánh chưa nhận bản migrate.
