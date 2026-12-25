# merge-audit — tra cứu

## Merge theo bậc

> **Nền tảng** — rename nguyên vẹn (`-X find-renames=100%`) không kéo theo directory rename: file mới phía kia ở thư mục cũ
> nằm lại thư mục cũ. Windows giới hạn 260 ký tự đường dẫn: vượt thì `worktree add` báo `Could not reset index file`,
> `worktree remove` báo `Filename too long`. Con trỏ submodule: phía kia đẩy con trỏ cũ (máy họ chưa cập nhật submodule),
> phía này không đổi so với base, git lấy bản cũ; pull fast-forward thì dấu hiệu là `git status` báo submodule `M` ngay sau
> pull.

**Sổ tay** — một lượt merge đã chạy được:

1. `plan <đích> <nhánh>`: đọc commit dời và bậc, cặp `GHÉP SAI GUID` / `ASSET KHÔNG THEO META`, file mới lạc thư mục, số
   conflict mỗi cách. Không commit dời, không cặp nào → merge một bậc, `git merge --no-ff --no-commit <nhánh>`.
2. Worktree từ đích, đường dẫn ngắn: `git -c core.longpaths=true worktree add <thư mục tạm> <đích> --detach`; gỡ cũng kèm cờ
   đó. Worktree không cần index của checkout chính sạch, nên không `stash`.
3. Mỗi bậc: `git merge --no-ff --no-commit -X find-renames=100% <mốc bậc>` → `git mv` file lạc thư mục của bậc → giải
   conflict theo Tư tưởng, file text chọn từng khối bằng `merge_audit.py take` → commit bậc.
4. Gói thành một merge commit hai cha **chưa thuộc nhánh nào**: `git commit-tree <tree bậc cuối> -p <đích> -p <nhánh>
   -F <message>`; một bậc thì `git add` xong lấy tree bằng `git write-tree`, khỏi commit bậc.
5. Soát trên commit đó, trước khi nhánh đích đổi: `lines <merge>`, `assets <merge>`, phân loại từng dòng; phần rơi thì sửa
   rồi gói lại. Mã C# biên dịch từ worktree bằng `define_check.py --source`. `git show --remerge-diff <merge>` là phần người merge tự quyết: người duyệt đọc phần này trước trọn diff.
   Repo cha dùng repo này làm submodule thì kiểm trên bản chép (`git clone -s` repo cha, trong đó `git clone -s` submodule
   rồi checkout `<merge>`), không chạm checkout phiên khác đang dùng.
6. Đưa nhánh đích lên `<merge>` bằng `merge --ff-only` ở checkout chính (chỉ từ chối khi chạm đúng file đang bẩn), xoá
   worktree; `compile-check` ở project chính.
7. Báo cáo: quyết định đã áp, phân loại phát hiện, prefab, scene vừa ghép developer cần mở xem, kịch bản chơi thử cho tính
   năng chạm cả hai bên (`workflow` › Nghiệm thu).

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
