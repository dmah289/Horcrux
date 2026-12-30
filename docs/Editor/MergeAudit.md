Code: `Editor/MergeAudit/Tools~/merge_audit.py`

# MergeAudit — merge nhánh Unity mà không mất gì im lặng

Bốn phép kiểm cho một lần merge, một phép trước push. `plan`, chạy trước merge, chỉ ra chỗ git sẽ ghép sai: commit dời thư mục, cặp rename khác
GUID, asset không đi theo `.meta`, file mới lạc vào thư mục bên kia đã dời. `take`, dùng lúc giải conflict, chọn từng khối của một file text và giữ nguyên phần git đã ghép sạch. `lines`, chạy sau merge, chứng minh mỗi dòng
một cha thêm vẫn còn trong merge, và chỉ ra chỗ hai cha sửa sát nhau mà git ghép không conflict. `assets` chứng minh merge không sinh GUID trùng, `.meta` lệch, tham chiếu gãy, thư mục
sống lại, field một cha đã bỏ mà merge còn ghi, entry Addressables mất hay con trỏ submodule lùi. `refs`, chạy trước push, chỉ ra YAML trong một khoảng commit
trỏ GUID mà commit không mang — asset mới còn nằm ngoài git. `replay` dựng lại merge tự động của một merge commit có sẵn và chỉ ra phần người merge
sửa tay. `move` dời chuỗi commit chưa push sang nhánh khác: chép lên đích, chứng minh bản chép mang đúng thay đổi, rồi
mới lùi nhánh nguồn. `squash` gộp commit chưa push của dự án và mọi submodule, giữ lại commit mà ref khác hay commit
repo cha còn trỏ tới. `regroup` gom lịch sử của một nhánh, kể cả phần đã push, thành ít commit theo điểm cắt chọn sẵn; nội dung ở mọi
điểm cắt giữ nguyên, và dừng khi bản cuối của một file đã xoá sẽ biến khỏi lịch sử. Git chỉ báo conflict text; ghép nhầm file, đổ thay đổi sang file khác, rơi entry, commit thiếu asset thì im lặng. Năm phép này đo
đúng những thứ git không báo.

## Ngữ cảnh đã chốt

| Mục | Chốt |
|---|---|
| Người dùng | agent: trước khi merge nhánh, sau mỗi lần giải conflict, và khi nhận merge commit người khác đã đẩy lên; skill `merge-audit` trỏ về đây · `refs`: trước push hay bàn giao commit có prefab, scene, asset mới (`workflow` › tra cứu › File nhiễu, worktree) · `move`: commit nằm nhầm nhánh · `squash`: việc xong, gộp commit trước push (`workflow` › tra cứu › Git) · `regroup`: developer bảo gom lịch sử của nhánh chỉ mình họ dùng |
| Đầu vào | repo git, hai rev (`plan`), một merge commit hai cha (`lines`, `assets`), merge commit hoặc khoảng rev (`replay`), khoảng rev hay một commit (`refs`), nhánh nguồn, đích và khoảng cần dời (`move`), nhánh đang checkout và file kế hoạch (`regroup`). Tất cả đọc từ object git, kể cả submodule ở đúng commit mỗi rev trỏ tới (submodule phải có commit đó cục bộ, thiếu thì cảnh báo và tham chiếu sang nó bị báo gãy); không đọc working tree, trừ `Library/PackageCache` để nhận GUID của package và `.meta` chưa track cho `refs` |
| Ranh giới | tool **chỉ kiểm**, không merge, không sửa; riêng `move`, `squash`, `regroup` ghi commit mới và dời nhánh; `regroup` không chạm index, cây làm việc, không đẩy; `squash` không chạm index, cây làm việc (trừ entry con trỏ submodule), `move` chỉ sau khi mọi bản chép đã kiểm, dừng ở conflict đầu tiên khi chưa nhánh nào đổi. Kết quả là danh sách để agent phân loại: *chủ ý* (một cha sửa hay xoá có lý do) hay *rơi* (merge làm mất) |
| Chỗ đặt | `Editor/MergeAudit/Tools~/merge_audit.py`; cần `git` 2.40+ trên PATH (`merge-tree --write-tree -X`); thư mục đuôi `~` Unity không import. Không có C# |

**Cố ý KHÔNG làm**

| Không làm | Vì |
|---|---|
| Tự merge theo bậc | mỗi bậc có conflict riêng phải giải tay, và file mới lạc thư mục cần `git mv` theo quyết định; quy trình nằm ở skill `merge-audit`, tool cấp số liệu cho từng bước |
| Phán dòng mất là đúng hay sai | dòng một cha xoá có chủ ý cũng hiện như dòng rơi; chỉ đọc hai phía mới biết |
| Kiểm `.meta` trong `lines` | `.meta` đổi chủ yếu do Unity tự serialize lại; GUID và cặp ghép đã do `plan`, `assets` lo |
| Kiểm nội dung prefab, scene (fileID trùng, cây Transform) | YAML không thấy override của prefab lồng; kiểm bằng mở trong Editor hoặc quét object đã dựng |
| Đổi field cũ sang field mới trong file bị báo | giá trị mới tính từ giá trị cũ theo luật của dự án (bảng ánh xạ, đổi đơn vị); quy trình ở skill `merge-audit` › tra cứu › Merge qua một lần đổi dữ liệu |
| `regroup` tự chọn điểm cắt, tự đặt tiêu đề, tự đẩy | cắt theo mảng việc phải đọc lịch sử; kế hoạch nháp theo ngày chỉ là chỗ bắt đầu. Đẩy đè ghi lên kho xa: tool in lệnh, developer chạy |
| `regroup` ký lại tag | tag có chữ ký dời sang commit mới thì chữ ký không còn khớp; ký lại bằng tay |

**Quyết định trái trực giác**

| Chỗ | Vì |
|---|---|
| `plan` coi cặp rename **cùng GUID** là đúng dù độ giống thấp | Unity giữ GUID khi dời, nên GUID trùng là chứng cứ cặp đúng; độ giống chỉ là dấu hiệu khi không có GUID |
| `plan` báo asset mà `.meta` rename 100% nhưng chính asset bị git coi là xoá + thêm | asset sửa nhiều khi dời (prefab dựng lại) rớt ngưỡng 50%; thay đổi của phía kia trên file cũ thành conflict modify/delete hoặc đổ sang file giống nhất |
| `lines` bỏ dòng đã có trong bản base của cùng file | file dời mà không ghép rename thì cả file hiện là "thêm"; dòng base bị phía kia sửa không phải dòng mất |
| `lines` so file JSON (`.json`, `.asmdef`, `.asmref`) theo từng giá trị kèm khoá, không theo dòng | một bên viết lại mỗi mục trên một dòng là mọi dòng bên kia thêm thành "mất"; đo trên một merge thật 2026-12: 119 dòng JSON bị báo, còn 3 khi so theo giá trị, cả 3 là đổi thật. Đổi lại: hai mục đổi chỗ giá trị cho nhau thì không báo |
| `take` đòi đủ một lựa chọn cho mỗi khối, thiếu hay lạ thì không ghi gì | chọn một chữ cho cả file là lặp lại lỗi `git checkout --theirs`: khối không ai đọc bị quyết theo |
| `lines` tìm file đích trong merge theo GUID của `.meta` | file một cha sửa có thể đã bị cha kia dời; tra theo đường dẫn thì báo "không còn" sai |
| `lines` báo chỗ hai cha sửa cách nhau 1 tới `--near` dòng, chỉ khi merge còn nguyên dòng cả hai bên thêm | git chỉ báo conflict khi hai chỗ sửa chồng hay liền nhau; cách một dòng là ghép sạch, câu bên này vẫn có thể trỏ vào thứ bên kia vừa xoá. Chỗ người merge đã viết lại thì đã hiện ở phần dòng mất |
| mục ghép sát bỏ asset YAML, và chỉ so file cùng đường dẫn ở cả hai cha | hai bên sửa hai field cạnh nhau của một component là chuyện thường, dữ liệu đã có `assets` soát; file một cha dời thì không vào mục này |
| `assets` chỉ đếm lỗi **mới do merge** | dự án lớn luôn có tham chiếu gãy có sẵn; lỗi có sẵn ở một cha in số đếm, `--all` mới liệt kê, mỗi dòng gắn `[cha 1]`, `[cha 2]` hay `[cả hai]` — lỗi chỉ ở cha nhánh nguồn là mới với nhánh đích dù không do merge sinh ra |
| Tham chiếu gãy tính là có sẵn khi GUID đó đã gãy ở một cha, kể cả ở file khác | file dời giữa hai cha mang theo tham chiếu gãy cũ |
| Field đã bỏ xét theo từng script (GUID `m_Script`), không theo tên khoá toàn repo | tên field như `level`, `speed` lặp ở nhiều script; một script đổi tên field không nói gì về script khác giữ tên đó |
| Field đã bỏ chỉ tính khi cha bỏ nó còn file dùng script đó, và base có field đó | cha xoá cả script thì phần tham chiếu gãy báo; field chỉ nhánh kia mới thêm không phải field bị bỏ |
| `refs` chỉ đếm GUID chưa gãy ở đầu khoảng | dự án có sẵn hàng chục tham chiếu gãy (asset xoá từ lâu); GUID gãy sẵn ở base không do khoảng này, kể cả khi file mới trong khoảng trỏ thêm vào nó |
| `move` chép bằng `merge-tree --merge-base` rồi `commit-tree`, không checkout | worktree của dự án Unity nặng; chép trên object git không chạm checkout Editor đang mở, nhánh đích đang checkout ở đâu thì `merge --ff-only` ở đó |
| `move` so dòng bỏ, dòng thêm từng file, không so patch-id | đích có sửa khác gần chỗ đó thì ngữ cảnh lệch, patch-id khác dù bản chép đúng; file ra cùng nội dung với commit gốc thì khỏi so |
| `move` không tự giải conflict con trỏ submodule | một bên là con cháu bên kia thì git đã tự lấy bản con cháu; còn conflict là rẽ nhánh hay thiếu commit cục bộ — quyết định của người merge |
| `move` bỏ qua con trỏ submodule khi soát worktree nguồn đang sửa | lùi nhánh chỉ đổi index của submodule, không chạm thư mục của nó; thư mục đó giữ bản mới nên `git status` báo `M` tới khi nguồn nhận lại đích |
| `regroup` soát **bản cuối trước khi xoá** của từng file, không soát đường dẫn | file còn ở một điểm cắt với bản cũ hơn thì đường dẫn có mà nội dung cuối đã mất; sau lần đẩy đè không lấy lại được |
| `regroup` không coi commit upstream còn trong reflog của nhánh là commit người khác | gom xong chưa đẩy thì upstream vẫn là lịch sử cũ của chính nhánh này; chặn thì không gom lại hay sửa kế hoạch được. Commit nhánh chưa từng có mới là thứ lần đẩy đè sẽ xoá |
| `regroup` in lệnh đẩy khoá theo đỉnh upstream lúc gom (`--force-with-lease=<ref>:<sha>`) | bản trần của cờ này so với nhánh remote cục bộ, một lần `fetch` nền là mất tác dụng khoá |
| `replay` mặc định dựng lại như `git merge` thường | merge commit người khác đẩy lên được tạo bằng ngưỡng rename mặc định; `--find-renames 100` khi merge đó làm theo bậc |

## Luồng dữ liệu

```
plan ours theirs
  merge-base ── log -M100% --diff-filter=R ── commit ≥ --min-renames rename → bậc merge "C^ → C → tip"
  diff -M base side ── cặp R ── GUID(base:old.meta) ≠ GUID(side:new.meta) ∧ phía kia sửa old → GHÉP SAI GUID
                               .meta R mà asset không ghép cùng cặp ∧ phía kia sửa asset   → ASSET KHÔNG THEO META
  diff -M100% base side ── thư mục cũ → mới theo đa số, chỉ thư mục đã biến mất
  diff base other (A) ── file nằm dưới thư mục đã dời → đường dẫn gợi ý cho git mv
  merge-tree --write-tree (mặc định, -Xfind-renames=100%) ── số file conflict mỗi cách

lines merge
  cha k: diff --no-renames base cha (A, M, --ext) ── GUID(cha:path.meta) → đường dẫn trong merge
  dòng (strip, bỏ ngoặc trơn) của cha  −  dòng của merge  −  dòng base cùng GUID  → dòng mất
  file cả hai cha sửa (M, cùng đường dẫn, không phải asset YAML): diff -U0 base cha k → đoạn theo số dòng base
  cặp đoạn cha 1 × cha 2 cách nhau 1..--near dòng base  ∧  merge còn đủ dòng hai đoạn thêm  → ghép sạch mà sát nhau

assets merge
  merge, cha 1, cha 2, base: ls-tree, guid map, grep "guid: …" trên YAML, m_GUID trong AssetGroups
  lỗi(merge) − lỗi(cha 1) − lỗi(cha 2) → mới do merge
  gitlink(merge) là tổ tiên thật của gitlink(cha k) trong submodule (merge-base --is-ancestor) → con trỏ lùi
  field: file YAML khác giữa cha k và merge ── khoá mỗi document MonoBehaviour theo GUID m_Script
         khoá ∈ merge  ∧  khoá ∉ mọi file của script đó ở cha k  ∧  khoá ∈ base  → field cha k đã bỏ mà merge còn ghi

refs a..b
  gãy(b) − GUID gãy(a) → mới · GUID đó có trong .meta chưa track (ls-files --others --exclude-standard) → đường dẫn cần commit

squash (từ trên xuống: tìm phần phải giữ)
  mỗi repo: nhánh đang checkout, @{upstream}..HEAD thẳng, không merge
  mốc giữ = commit mới nhất trong khoảng là merge-base với: mọi ref khác (nhánh, remote, tag, stash), HEAD worktree tách
            rời, commit submodule mà commit sống sót của repo cha trỏ tới (log --all --raw -- <path>, trừ phần cha sẽ gộp),
            con trỏ ở đỉnh cha khi submodule đã đi khác nó
squash (từ dưới lên: ghi)
  submodule trước → commit-tree <cây đỉnh cũ> -p <mốc giữ> → update-ref nhánh
  repo cha: index tạm (GIT_INDEX_FILE) read-tree HEAD, thay con trỏ bằng commit gộp của submodule → write-tree → commit-tree
  diff --no-renames <đỉnh cũ> <commit gộp> phải đúng bằng tập con trỏ đã thay, không thì dừng trước update-ref

regroup
  không --plan: chuỗi cha thứ nhất của [base..]HEAD, chia theo ngày viết → kế hoạch nháp, kèm commit xoá file và chỗ cắt giữ được bản cuối
  có --plan: điểm cắt c1 ⊂ c2 ⊂ … ⊂ HEAD (cái trước là tổ tiên cái sau) → nhóm i = rev-list c(i-1)..c(i), merge trong nhóm vẫn gom được
  log -M --diff-filter=D --raw → blob bị xoá ∉ cây của mọi điểm cắt, base → mất bản cuối: mã 1, chưa ghi gì
  mỗi nhóm: commit-tree <cây điểm cắt> -p <commit mới trước đó>, tác giả và ngày của commit cuối nhóm
  nhánh và tag đứng ở điểm cắt dời trong một giao dịch update-ref --stdin, khoá theo mã cũ
```

## Lệnh

```bash
python -X utf8 -I "<horcrux>/Editor/MergeAudit/Tools~/merge_audit.py" plan   <ours> <theirs> [--min-renames 20]
python -X utf8 -I "<horcrux>/Editor/MergeAudit/Tools~/merge_audit.py" take   <file> [<lựa chọn khối 1> <khối 2> ...]
python -X utf8 -I "<horcrux>/Editor/MergeAudit/Tools~/merge_audit.py" check  [<merge>] [--ext .cs,.md,...] [--samples 3] [--near 3] [--all] [--groups <dir>]
python -X utf8 -I "<horcrux>/Editor/MergeAudit/Tools~/merge_audit.py" lines  [<merge>] [--ext .cs,.md,...] [--samples 3] [--near 3]
python -X utf8 -I "<horcrux>/Editor/MergeAudit/Tools~/merge_audit.py" assets [<merge>] [--all] [--groups <dir>]
python -X utf8 -I "<horcrux>/Editor/MergeAudit/Tools~/merge_audit.py" refs   [<a>..<b> | <commit>]
python -X utf8 -I "<horcrux>/Editor/MergeAudit/Tools~/merge_audit.py" replay <merge>... | --range <a>..<b> [--find-renames 100]
python -X utf8 -I "<horcrux>/Editor/MergeAudit/Tools~/merge_audit.py" move   <nguồn> <đích> [--range <a>..<b>] [--keep-source] [--dry-run]
python -X utf8 -I "<horcrux>/Editor/MergeAudit/Tools~/merge_audit.py" squash [-m <repo>=<file>]... [--dry-run]
python -X utf8 -I "<horcrux>/Editor/MergeAudit/Tools~/merge_audit.py" regroup > plan.txt        # kế hoạch nháp theo ngày, sửa rồi:
python -X utf8 -I "<horcrux>/Editor/MergeAudit/Tools~/merge_audit.py" regroup --plan plan.txt [--base <rev>] [--trailer <dòng>] [--allow-lost] [--dry-run]
```

| Cờ | Nghĩa |
|---|---|
| `--repo` | gốc repo, mặc định thư mục hiện tại (đặt trước hay sau lệnh con đều được) |
| `--top` | số mục tối đa mỗi phần, mặc định 40 |
| `--min-renames` | `plan`: số rename nguyên vẹn để coi một commit là commit dời thư mục |
| `<lựa chọn>` | `take`, mỗi khối một chữ theo thứ tự trong file: `ours` · `theirs` · `ours+theirs`, `theirs+ours` (giữ cả hai) · `none` · `keep` (để lại dấu) · `@<file>` (chữ thay, lấy kiểu xuống dòng của file đích). Bỏ trống thì liệt kê khối, không ghi |
| `--ext` | `lines`: đuôi file text được so dòng |
| `--samples` | `lines`: số dòng mẫu, số chỗ ghép sát in dưới mỗi file |
| `--near` | `lines`: số dòng base tối đa giữa hai chỗ sửa của hai cha để còn báo là ghép sát, mặc định 3; `0` tắt mục |
| `--all` | `assets`: in cả lỗi có sẵn ở một cha |
| `--groups` | `assets`: thư mục group Addressables, mặc định `Assets/AddressableAssetsData/AssetGroups` |
| `--range` | `replay`: mọi merge commit trong `a..b` · `move`: chuỗi cần dời, mặc định `<nguồn>@{upstream}..<nguồn>` (commit chưa push) |
| `--keep-source` | `move`: chỉ chép sang đích, không lùi nguồn — bắt buộc khi commit đã lên remote hay khoảng không tới đỉnh nguồn |
| `--dry-run` | `move`: dựng và kiểm bản chép, in kết quả, không đổi nhánh · `squash`: in phần giữ, phần gộp từng repo · `regroup`: dựng và kiểm lịch sử mới, không dời nhánh, tag |
| `--plan <file>` | `regroup`: mỗi dòng `<commit cuối nhóm> <tiêu đề>`, cũ trước mới sau, dòng cuối là đỉnh nhánh; bỏ dòng trống, dòng `#`. Nhóm một commit bỏ trống tiêu đề thì giữ nguyên message; nhóm nhiều commit ra tiêu đề kèm danh sách tiêu đề cũ |
| `--base <rev>` | `regroup`: giữ nguyên lịch sử tới commit này, chỉ gom phần sau — lần gom kế thì đặt ở commit cuối đã gom |
| `--trailer <dòng>` | `regroup`: dòng cuối của message nhóm gom |
| `--allow-lost` | `regroup`: vẫn gom khi có file mất bản cuối, sau khi đã đọc danh sách |
| `-m <repo>=<file>` | `squash`: message cho một repo, `<repo>` là `.` hay đường dẫn submodule như kế hoạch in; repo gộp từ hai commit trở lên phải có, repo một commit giữ message cũ |
| `<a>..<b>`, `<commit>` | `refs`: khoảng kiểm, một commit là `commit^..commit`; mặc định `@{upstream}..HEAD` (commit chưa push) |
| `--find-renames` | `replay`: ngưỡng rename khi dựng lại |

Mã thoát: 0 sạch · 1 có phát hiện (`move`: conflict; `take`: còn khối chưa giải; `regroup`: có file mất bản cuối) · 2 dùng sai hoặc git lỗi (`move`: bị chặn trước khi đổi nhánh). Trên repo 16 nghìn file: `assets` khoảng 15 giây (mục field đã bỏ chiếm một nửa), các lệnh khác dưới 5 giây.
Merge commit tạo bằng `commit-tree` hay merge thường đều đọc được; `lines` và `assets` mặc định đọc `HEAD`.

## Đọc kết quả

| Thấy gì | Nghĩa là | Làm gì |
|---|---|---|
| `plan` có commit dời thư mục | merge một lần sẽ dò rename theo độ giống trên hàng trăm file | merge theo bậc in ra, mọi bậc `-X find-renames=100%` |
| `plan` `[GHÉP SAI GUID] a.meta -> b.meta` | `.meta` gần giống nhau (texture cùng importer) bị ghép chéo | merge theo bậc; sau merge so GUID file `b.meta` với cha giữ nó |
| `plan` `[ASSET KHÔNG THEO META]` | thay đổi của phía kia trên asset cũ không tự sang đường dẫn mới | sau merge, ghép tay vào file mới; `lines` xác nhận |
| `plan` file mới lạc thư mục | rename nguyên vẹn không kéo theo directory rename | `git mv <cũ> <gợi ý>` trước khi commit bậc |
| `lines` `KHÔNG CÒN trong merge` | file một cha thêm hoặc sửa biến mất | chủ ý (tính năng bị bỏ) thì ghi vào báo cáo; không thì lấy lại từ cha |
| `lines` `n dòng mất` | dòng cha thêm không còn | đọc mẫu: phía kia sửa cùng chỗ → chủ ý; không ai sửa → rơi. Rơi ở file vừa giải conflict bằng cách lấy nguyên một bên thì dựng lại file từ ba bản rồi lấy một bên theo từng khối (`take`, hay một bên cho mọi khối): `git merge-file -p --ours\|--theirs <bản cha 1> <bản base> <bản cha 2>` |
| `lines` `ghép sạch mà sát nhau` `n chỗ <file>`, kèm `dòng base a (cha 1) · b (cha 2) · cách k` | hai cha sửa hai chỗ gần nhau, git ghép cả hai không hỏi | mở đoạn đó trong merge, đọc liền cả hai phần: hàng bảng, khối, hàm độc lập đứng cạnh nhau → chủ ý; câu bên này nhắc tới thứ bên kia vừa đổi hay xoá ("như trên", tên biến, điều kiện) → viết lại cho khớp, là conflict ngữ nghĩa thì hỏi developer |
| `assets` GUID trùng mới | hai file cùng GUID: Unity sinh GUID mới cho một bên lúc import, tham chiếu trỏ lệch | giữ bản có tham chiếu, xoá bản kia |
| `assets` tham chiếu gãy mới, ghi `từng là X ở cha k` | một cha xoá asset mà file của cha kia còn dùng | gắn asset thay thế, hoặc khôi phục asset |
| `assets` thư mục sống lại | file thêm vào thư mục cũ sau khi bên kia dời | `git mv` sang thư mục mới |
| `assets` `<Script>.<field> — cha k bỏ; merge còn ghi ở n file` | cha k đã đổi tên hay bỏ field (migrate dữ liệu); file của cha kia viết trên dữ liệu cũ, kể cả file git tự ghép hay file mới. Unity bỏ qua khoá lạ không báo, field mới nhận giá trị mặc định | đổi từng file sang field mới theo luật migrate của cha k; field có `[FormerlySerializedAs]` thì Unity tự đổi, ghi là chủ ý |
| `assets` entry Addressables mất | entry một cha thêm không còn | thêm lại entry |
| `assets` con trỏ submodule lùi | cha kia đổi con trỏ về bản cũ (máy người đẩy chưa cập nhật submodule), cha này không đổi so với base nên git nhận bản cũ không báo | commit mới trả con trỏ về bản của cha k; báo người đẩy chạy `git submodule update` |
| `assets` `gỡ chủ ý theo merge ba chiều` | một cha gỡ entry, cha kia giữ như base | soát ý định: thường là chủ ý (đổi sang asset khác cùng address) |
| `refs` `chưa track: <file>` | commit trỏ asset chỉ có trên máy này; máy khác, CI mất tham chiếu, sprite trống không lỗi | `git add` asset và `.meta` đó (kể cả `.meta` thư mục cha mới) rồi commit trước push |
| `refs` `không có .meta chưa track mang GUID này` | asset đã xoá, đổi GUID, hoặc đã commit ở commit sau khoảng | kiểm ở khoảng tới `HEAD`; còn gãy thì gắn lại tham chiếu |
| `move` `CONFLICT` | chép lên đích đụng thay đổi bên đích; chưa nhánh nào đổi | cherry-pick tay trong worktree riêng, giải theo skill `merge-audit` |
| `move` `đích đổi con trỏ sang X, commit trỏ Y là con cháu` | cả hai nhánh đổi con trỏ submodule; bản chép lấy bản mới hơn | không làm gì |
| `move` `đích đã ở X, mới hơn` | đích đã đi xa hơn con trỏ commit mang; bản chép giữ bản đích | không làm gì |
| `move` `worktree submodule vẫn ở bản mới` | nguồn lùi con trỏ, thư mục submodule giữ nguyên | để nguyên; hết khi nguồn merge lại đích |
| `move` mã 2 `đã lên remote`, `không phải đỉnh` | lùi nguồn sẽ viết lại lịch sử đã đẩy, hay bỏ cả commit sau khoảng | hỏi developer; chỉ chép thì `--keep-source` |
| `move` mã 2 `đang sửa file` | worktree nguồn có file sửa dở mà các commit chạm; lùi sẽ đụng | commit hay cất file đó rồi chạy lại |
| `move` mã 2 `bản chép lệch` | merge tự động cho file khác thay đổi của commit gốc | cherry-pick tay, đọc diff file đó |
| `squash` `giữ n tới X — ref Y` | nhánh, remote, tag hay worktree tách rời khác chứa X; gộp qua X thì ref đó trỏ commit không còn trên nhánh | không làm gì; muốn gộp cả thì xoá ref đó trước, hỏi developer nếu là remote |
| `squash` `giữ n tới X — <repo cha> C trỏ tới` | commit C của repo cha (đã push, ở nhánh khác, hay dưới mốc giữ của cha) trỏ X; gộp qua X thì checkout C hỏng submodule | không làm gì; gộp cả thì phải viết lại C — force push, hỏi riêng |
| `squash` `cần message` | repo gộp từ hai commit mà thiếu `-m`; chưa repo nào đổi | viết message từ danh sách commit kế hoạch in |
| `squash` mã 2 `tách rời`, `không có upstream`, `merge commit`, `đã stage` | chưa biết phần đã push, không gộp thẳng được, hay index có con trỏ đang sửa | checkout nhánh, đặt upstream, gộp tay, hay commit, bỏ stage trước |
| `squash` mã 2 `khác đỉnh cũ` | commit gộp mang cây khác đỉnh cũ; nhánh repo đó chưa đổi, submodule bên dưới đã đổi (dòng in trước) | báo lỗi tool; trả submodule về đỉnh cũ in ở dòng của nó bằng `git update-ref` |
| `regroup` `bản cuối trước khi xoá của n file không còn ở điểm cắt nào` | file bị xoá giữa một nhóm; sau lần đẩy đè chỉ còn trong reflog của máy này | file đáng giữ (dữ liệu, trạng thái cuối của thứ đã bỏ): thêm điểm cắt ở commit ngay trước lần xoá; file thừa: `--allow-lost`, nêu số file khi báo |
| `regroup` mã 2 `upstream có n commit chưa có` | remote có commit nhánh này chưa từng có | `git pull` rồi lập lại kế hoạch |
| `regroup` mã 2 `ở giữa một nhóm` | tag đứng ở commit sẽ bị gom | thêm điểm cắt ở đó, hay xoá tag |
| `regroup` `n tác giả trong phần viết lại`, `còn đứng trên lịch sử cũ` | người khác, nhánh khác giữ bản cũ; merge nhánh đó về sau đem lịch sử cũ vào lại | hỏi developer trước khi đẩy |
| `regroup` `repo cha …: từng trỏ n commit cũ` | sau lần đẩy đè, mở commit cũ của repo cha trên máy khác không lấy được submodule | báo developer; đẩy submodule trước, commit con trỏ mới ở repo cha rồi mới đẩy repo cha |
| `replay` `SỬA NGOÀI CONFLICT` | merge commit có thay đổi ngoài conflict | đọc diff file đó: ghép tay có chủ ý, hay sửa lén trong merge |

## Đã sai một lần

- Merge một lần qua commit dời 400+ file: thay đổi của một prefab đổ sang prefab khác tên gần giống, bốn `.meta` texture
  ghép chéo GUID, git không báo conflict ở cả năm file.
- Unity đang mở project lúc merge thì import `.meta` còn dấu conflict; merge trong worktree riêng, checkout khi cây đã sạch.
- Chỉ đếm dòng của nhánh đích mà bỏ phía kia: dòng của nhánh tính năng rơi không ai thấy.
- Script so dòng không trừ dòng base báo hàng chục file "mất" ở phía đã dời thư mục — toàn dòng base bị phía kia sửa.
- Gộp tay bằng `reset --soft` rồi commit theo danh sách `git diff --cached --name-only`: file dời chỉ hiện tên mới, xoá
  ở tên cũ rơi khỏi commit; `squash` dùng `commit-tree` trên cây đỉnh cũ nên không có danh sách đường dẫn nào để sót.
- `git worktree list` trong submodule ghi worktree chính bằng thư mục `.git/modules/<path>`; so theo đường dẫn thì nhánh
  đang gộp tự giữ chính nó.
- `git cat-file --batch` trả `<rev>:<path> missing`; đường dẫn có dấu cách cũng tách ba mảnh như header thật.
- Giải một file conflict bằng `git checkout --theirs <file>`: cả file về bản phía kia, sáu dòng phía này mà git đã ghép
  sạch ở chỗ khác trong file rơi theo; `lines` báo, dựng lại bằng `git merge-file`.
- `git commit` kết thúc merge trong lệnh viết `X=<thư mục>; cd $X` bị hook báo thiếu pathspec, mà giữa merge git không nhận
  pathspec: hook tìm `MERGE_HEAD` ở thư mục tên `$X`. `agent_hooks.py` đọc được biến gán ngay trong lệnh.
- Một đoạn hai bên cùng sửa cách nhau một dòng ghép sạch, câu của một bên trỏ vào phần bên kia đã viết lại; `lines` không
  mất dòng nào nên không báo, chỉ lộ vì đọc lại đoạn đó. Từ đó `lines` có mục ghép sát.

## Nghiệm thu

Repo thật có commit dời 436 file ở một nhánh, nhánh kia sửa prefab và texture `.meta` trong thư mục bị dời. Kỳ vọng và đã
đạt: `plan` in đúng commit dời và bậc, 4 cặp `GHÉP SAI GUID` và 1 `ASSET KHÔNG THEO META` trùng với 5 file merge một lần đã
làm hỏng, 160 file mới lạc thư mục; `lines` trên merge commit liệt kê đúng các file bị bỏ chủ ý; `assets` báo đúng 6 tham
chiếu gãy mới của một prefab tool và tách 3 entry Addressables gỡ chủ ý; trên merge nhận con trỏ submodule cũ từ commit người khác báo đúng một dòng lùi 9
commit, ba merge sạch báo 0; `replay` trên hai merge thường ra 0 file khác, trên
merge theo bậc ra đúng phần ghép tay. `refs` trên commit thêm một prefab popup trỏ bốn icon chưa track báo đúng 4 dòng, mã 1;
commit sau và khoảng tới khi icon đã commit báo 0; `.meta` tạm chưa track mang một GUID đó hiện ở cột `chưa track`. `move` trên repo giả (`Tools~/merge_audit_move_test.py`, mã 0 khi xanh), đáp án viết tay, 14/14 ca: con trỏ submodule hai bên đổi (lấy con cháu; đích mới hơn thì giữ đích), rẽ
nhánh và conflict text dừng mã 1 không đổi nhánh, ngữ cảnh lệch vẫn chép đúng, tác giả, ngày, message giữ nguyên, worktree
nguồn sửa dở file bị chạm chặn trước khi đổi gì (file khác thì giữ nguyên), commit đã push, khoảng có merge, khoảng không tới
đỉnh bị chặn, khoảng mặc định theo upstream, đích checkout ở worktree khác, `--dry-run`, commit đã có trên đích, và phép so
bản chép bị làm lệch thì chặn. Repo thật: dời 2 commit con trỏ submodule sang nhánh đã đổi con trỏ, bản chép trùng nội dung
commit gốc. Ca sai: rev không tồn tại, commit một cha, `replay` không đối số → mã 2 hoặc bỏ qua
có ghi chú. `squash` trên dự án giả có submodule và remote trần (`Tools~/merge_audit_squash_test.py`), 9/9 ca: dự án đã push
trỏ commit giữa cụm submodule thì giữ tới đó và gộp phần sau, dự án gộp trỏ commit gộp, cây giữ nguyên kể cả file dời,
index thật khớp; nhánh khác, worktree tách rời, con trỏ đỉnh trỏ commit giữa cụm đều giữ đúng mốc; thiếu message, submodule
tách rời, con trỏ đã stage chặn mã 2 không đổi gì; cây gộp bị làm lệch thì dừng trước khi đổi nhánh. Dự án thật ba tầng
(dự án, công cụ, framework): `--dry-run` giữ đúng 9 commit tới commit mà dự án đã push trỏ tới, như đã gộp tay.

`regroup` trên repo giả (`Tools~/merge_audit_regroup_test.py`), đáp án viết tay, 12/12 ca: cây, tác giả, ngày ở từng điểm cắt; kế hoạch
nháp dùng lại được ngay; lệnh đẩy và lệnh lấy lại bản cũ in ra chạy được; mất bản cuối thì dừng; file dời không tính là mất; `--base`;
`--dry-run`; remote có commit lạ; kế hoạch sai; tag có lời, tag thường, tag giữa nhóm; lịch sử có merge; submodule; gom lần hai khi
chưa đẩy. Ca cấy lỗi ở `Tools~/merge_audit_regroup_cases.json`: 12/12 đỏ (2026-12-30). Repo thật, bản nhân bản tạm: 834 commit có một
merge và một tag ra đúng mã đỉnh của lần gom trước bằng script riêng (18 commit), 3 giây; 225 commit ra 17, cây, tác giả, ngày trùng
script riêng, message thêm danh sách của commit đã gom trước đó mà script riêng bỏ mất.

```bash
python -X utf8 -I Editor/MutateCheck/Tools~/mutate_check.py run --root Editor/MergeAudit/Tools~ --cases Editor/MergeAudit/Tools~/merge_audit_regroup_cases.json --workers 4 -- {python} -X utf8 -I {root}/merge_audit_regroup_test.py
```

Mục field đã bỏ của `assets`, trên repo giả (`Tools~/merge_audit_fields_test.py`), đáp án viết tay, 6/6 ca: đổi tên field
thì file mới và file conflict lấy bản nhánh kia bị báo, file git tự ghép không bị báo; đổi hết thì 0; field cùng tên ở
script khác, field nhánh kia mới thêm, script bị một cha xoá đều không báo; cha 2 bỏ field, prefab nhiều document với field
trong phần tử list báo đúng document của script đó. Bỏ từng điều kiện (base có field, cha còn dùng script, khoá trong phần tử
list) thì 5, 1, 1 ca đỏ. Repo thật: nhánh nội dung viết trên field tham chiếu đã đổi sang field enum ở nhánh đích, merge lấy
nguyên bản nhánh nội dung báo đúng một dòng 28 file, trùng 28 file conflict; merge đã đổi báo 0.

`take` và cách `lines` so JSON (`Tools~/merge_audit_take_test.py`), đáp án viết tay, 9/9 ca: khối kiểu diff3 và kiểu thường,
giữ cả hai theo thứ tự, `keep`, file CRLF, đầu vào sai thì không ghi, JSON chỉ đổi cách xuống dòng, JSON rơi một mục, JSON
hỏng. Ca bỏ bước ở `Tools~/merge_audit_take_cases.json`: 11/11 đỏ (2026-12-25). Ca thật: merge 48 khối conflict, chọn một bên cho mọi khối (kiểu thường và diff3) ra đúng từng byte bản `git merge-file --ours` và `--theirs`, 88/88 lượt.

```bash
python -X utf8 -I Editor/MutateCheck/Tools~/mutate_check.py run --root Editor/MergeAudit/Tools~ --cases Editor/MergeAudit/Tools~/merge_audit_take_cases.json --workers 4 -- {python} -X utf8 -I {root}/merge_audit_take_test.py
```

Mục ghép sát của `lines`, trên repo giả (`Tools~/merge_audit_near_test.py`), đáp án viết tay theo số dòng base, 9/9 ca: hai
dòng liền nhau thì git báo conflict (giả định của mục này); cách một dòng báo đúng file và số dòng; cách bốn dòng chỉ báo
khi `--near 4`; một bên chỉ xoá, một bên chỉ chèn; chỗ người merge đã viết lại chuyển sang phần dòng mất; hai bên sửa giống
hệt, asset YAML, `--near 0` không báo. Bỏ từng điều kiện (lọc chỗ đã viết lại, bỏ qua YAML, cận trên, vị trí đoạn chèn) thì
mỗi lần đúng một ca đỏ. Repo thật, merge 24 commit với 16 commit, 6 file conflict: trên bản git tự ghép báo 4 file, trong
đó một đoạn tài liệu mà câu một bên thêm trỏ tới giới hạn bên kia vừa viết lại (cách 1 dòng, không conflict, `lines` và
`assets` cũ đều không thấy); ba file còn lại là hàng bảng và khối độc lập đứng cạnh nhau. Sau khi viết lại câu đó còn 3 file.
