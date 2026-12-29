Code: `Editor/PartialCommit/Tools~/partial_commit.py`

# PartialCommit — commit đúng phần của mình khi working tree có sửa dở của người khác

Một lệnh liệt kê hunk, một lệnh commit các hunk và file đã chọn. Commit dựng trong **index tạm** từ `HEAD`, nên index thật (thứ
developer đã stage) và working tree không bị đụng; sau commit, path chưa ai stage được đưa index theo commit mới để `git status`
chỉ còn phần chưa commit.

## Ngữ cảnh đã chốt

| Mục | Chốt |
|---|---|
| Người dùng | agent commit việc của mình khi developer hay session khác đang sửa dở cùng repo, kể cả cùng file (`workflow` › tra cứu › Git) |
| Đầu vào | path tính từ gốc repo chứa thư mục hiện tại; submodule thì chạy trong submodule |
| Ranh giới | chỉ tạo commit và dời nhánh hiện tại; không push, không sửa working tree (`--untrack` cũng để file yên trên đĩa), không chạm path đã stage riêng |
| Chỗ đặt | `Editor/PartialCommit/Tools~/`; cần `git`, Python 3; không có C# |

**Cố ý KHÔNG làm**

| Không làm | Vì |
|---|---|
| Chọn hunk theo nội dung (regex) | regex chọn nhầm im lặng khi hai bên sửa cùng chữ: người commit đọc `list` rồi chọn bằng số. `save`, `locate` chỉ tìm lại hunk **đã chọn**, so trọn các dòng của nó; `--ids`, `--block`, `--drop` chọn theo khoá đúng một dòng, một khối |
| Tự tách một hunk thành nhiều phần | hunk `-U0` chỉ gộp các dòng liền nhau; không máy nào biết dòng nào của ai — người commit chép hunk ra file, giữ dòng của mình, đưa vào `--patch` |

**Quyết định trái trực giác**

| Chỗ | Vì |
|---|---|
| Diff `-U0`, áp bằng `--unidiff-zero` | ngữ cảnh 3 dòng gộp sửa của hai người nằm gần nhau vào một hunk; `-U0` tách tới từng dòng liền khối |
| Tool đánh lại số dòng phía mới của mọi hunk trước khi áp | `git apply --unidiff-zero` đặt hunk chỉ-chèn theo số phía mới; số của diff đầy đủ đã cộng độ lệch của hunk bị bỏ qua, giữ nguyên thì dòng chèn rơi sai chỗ không báo lỗi (đã rơi lên đầu file một lần) |
| `locate` so số lần hunk xuất hiện, không chỉ hỏi còn hay không | phiên khác thêm một hunk giống hệt thì không biết hunk nào của ai: từ chối, không chọn cả hai |
| `locate` in số cho người gọi dán, `commit` không tự đọc file đã lưu | lệnh commit nêu đủ số hunk thì người và hook đọc được nó mang gì; bước soát trước commit nhận cùng `--hunks` |
| Không dùng `git commit -- <path>` | commit theo pathspec lấy nguyên file trong working tree, kéo theo sửa dở của người khác trong cùng file |
| Gặp `index.lock` thì chỉ chẩn đoán, không tự dời khoá | dời nhầm khoá đang sống làm hỏng index của lệnh kia; chủ khoá phải khởi động trước lần ghi khoá, nên không git nào cũ hơn khoá là mồ côi |
| Index thật chỉ đổi ở path mà index trùng `HEAD` cũ | path đã stage riêng là ý định của người khác; ghi đè làm mất phần họ đã chọn |
| `--untrack` đòi file đã có luật `.gitignore` che | thiếu luật thì file hiện `??` ngay sau commit, và lượt `changed` kế tiếp của bất kỳ phiên nào đưa nó trở lại |
| Đọc trọn index và cây `HEAD` một lần, ghi index bằng một lệnh | mỗi path một lệnh git thì 300 path mất 36 giây, nay 2,7; 1.572 path 9 giây (đo 2026-12, Windows). `selftest` canh số lệnh git không tăng theo số path |

## Dùng

```bash
python -X utf8 -I "<horcrux>/Editor/PartialCommit/Tools~/partial_commit.py" list Agent/Rules/workflow/RULE.md Plans/A.md
python -X utf8 -I "<horcrux>/Editor/PartialCommit/Tools~/partial_commit.py" commit -m @msg.txt \
    --hunks Agent/Rules/workflow/RULE.md:2,5-6 --whole docs/Editor/New.md --whole Plans/Old.md
python -X utf8 -I "<horcrux>/Editor/PartialCommit/Tools~/partial_commit.py" save mine.json --hunks Agent/Rules/workflow/RULE.md:2,5-6
python -X utf8 -I "<horcrux>/Editor/PartialCommit/Tools~/partial_commit.py" locate mine.json
python -X utf8 -I "<horcrux>/Editor/PartialCommit/Tools~/partial_commit.py" commit -m @msg.txt --ids Plans/pool.jsonl:entry-a,entry-b
python -X utf8 -I "<horcrux>/Editor/PartialCommit/Tools~/partial_commit.py" commit -m @msg.txt --block "Agent/Memory/inbox.md:Selftest chép cả cây"
python -X utf8 -I "<horcrux>/Editor/PartialCommit/Tools~/partial_commit.py" commit -m @msg.txt --whole Tools~/x.py --drop "docs/backlog.md:| 2 |"
python -X utf8 -I "<horcrux>/Editor/PartialCommit/Tools~/partial_commit.py" changed --exclude Horcrux --exclude docs/shared.md > mine.txt
python -X utf8 -I "<horcrux>/Editor/PartialCommit/Tools~/partial_commit.py" commit -m @msg.txt --whole @mine.txt
git -c core.quotePath=false ls-files -ci --exclude-standard > gone.txt    # file git đang giữ mà .gitignore đã che
python -X utf8 -I "<horcrux>/Editor/PartialCommit/Tools~/partial_commit.py" commit -m @msg.txt --whole .gitignore --untrack @gone.txt
python -X utf8 -I "<horcrux>/Editor/PartialCommit/Tools~/partial_commit.py" lock
python -X utf8 -I "<horcrux>/Editor/PartialCommit/Tools~/partial_commit.py" selftest
```

| Tham số | Nghĩa |
|---|---|
| `list <path>...` | in hunk từng file, số từ 1, kèm hai dòng đổi đầu |
| `save <file> --hunks <path>:<n,n-m>...` | ghi nội dung các hunk đã chọn ra `<file>` (JSON, để ngoài repo), in lại danh sách như `list` với dấu `*` ở hunk đã lưu |
| `locate <file>` | in một dòng `--hunks …` với số hiện tại của các hunk đã lưu, để dán vào `commit` hay bước soát trước commit. Một hunk đã sửa, đã commit, dính hunk liền cạnh hay có thêm bản giống hệt thì thoát 1, nêu hunk đó và số của phần còn tìm thấy |
| `-m <chuỗi>` · `-m @<file>` | message; `@file` cho message nhiều dòng (UTF-8) |
| `--hunks <path>:<n,n-m>` | các hunk đã chọn của file đó, theo số của `list` chạy trên cùng working tree |
| `--whole <path>` | cả file: thêm, sửa, **xoá** (path không còn trên đĩa), hoặc con trỏ submodule (lấy `HEAD` của submodule lúc commit: phiên khác commit vào đó sau lượt kiểm thì commit này mang luôn, nên đọc `git ls-tree HEAD <path>` rồi mới ghi số hiệu vào báo cáo) |
| `--whole @<file>` | danh sách path cho `--whole`, mỗi dòng một path, bỏ dòng trống và dòng `#`; thường là đầu ra của `changed` đã soát |
| `--untrack <path>` · `--untrack @<file>` | file rời git, vẫn nằm trên đĩa. Từ chối khi `.gitignore` chưa che nó, khi `HEAD` không có nó (thư mục thì kê từng file), khi nó cũng ở `--whole`, `--hunks`. Danh sách lấy bằng lệnh `git ls-files` ở trên (thiếu `core.quotePath=false` thì tên có dấu bị bọc ngoặc), đọc trước khi commit: nó gồm cả file người khác cố ý giữ bằng `git add -f`. Máy khác `git pull` commit này, hay máy này về commit cũ rồi quay lại, thì git **xoá file khỏi đĩa**: có sẵn lệnh dựng lại hay bản sao, báo người dùng chung repo trước |
| `changed [--exclude <path>]...` | in mọi path khác `HEAD`: sửa, xoá, mới chưa track (từng file, cả trong thư mục mới), con trỏ submodule đã đổi commit (cây submodule bẩn thì không). File dời ra **hai** path, tên cũ và tên mới: danh sách dò rename chỉ mang tên mới, tên cũ ở lại cây commit. `--exclude` bỏ đúng path đó hoặc cả thư mục đó — file, con trỏ của người khác |
| `--patch <file>` | hunk sửa tay, khi hai người sửa hai dòng liền nhau hay cùng một dòng: chép hunk từ `git diff -U0 HEAD -- <path>` (giữ dòng `diff --git`, `---`, `+++`), chỉ giữ dòng của mình, sửa số đếm trong header `@@`; số dòng phía mới tool tự đánh lại; áp như `--hunks` |
| `--ids <path>:<id,id,...>` | file JSONL nhiều session cùng ghi thêm dòng, mỗi dòng một object có `"id"`: lấy file của `HEAD`, thay dòng có id đã kê bằng dòng ở working tree, chèn id mới sau id gần nhất phía trên mà `HEAD` có, dòng khác giữ như `HEAD`; id phải có đúng một dòng ở working tree, file phải có ở `HEAD`, mỗi file một `--ids` |
| `--block <path>:<đầu tiêu đề>` | file Markdown nhiều session cùng thêm khối `### ` (memory): như `--ids`, khoá là chữ sau `### `. Đầu tiêu đề phải khớp đúng một khối ở working tree; khối có ở `HEAD` thì thay, khối mới chèn sau khối gần nhất phía trên mà `HEAD` có (không có thì sau phần mở đầu). Khối kéo tới tiêu đề cấp 1–3 kế tiếp ngoài khối code. Lặp `--block` cho nhiều khối của một file; xoá khối thì dùng `--patch` |
| `--drop <path>:<đầu dòng>` | commit riêng việc xoá một dòng (hàng `docs/backlog.md` xong việc) khi phiên khác cũng đang sửa file đó: lấy file của `HEAD`, bỏ đúng một dòng bắt đầu bằng chuỗi đã cho (so nguyên văn, kể cả khoảng trắng đầu), dòng khác giữ như `HEAD`. Từ chối khi `HEAD` có 0 hay nhiều dòng khớp, khi dòng đó còn ở working tree (chưa xoá, hay gõ nhầm đầu dòng), khi hai đầu dòng trúng cùng một dòng, khi file đã ở `--hunks`, `--patch`, `--ids`, `--block`. Lặp `--drop` cho nhiều dòng của một file; giữ kiểu xuống dòng của `HEAD` |
| `lock` | git báo *Unable to create index.lock: File exists*: nói khoá còn chủ (kèm pid, dòng lệnh) hay mồ côi, và lệnh dời nó. Mã 0 không có khoá, 1 còn khoá |

`selftest` chạy ca kiểm của chính tool trong repo tạm; các ca bỏ từng bước và lệnh chạy chúng: mục Kiểm. Kết quả `commit`
in `git log --stat` của commit mới. Cảnh báo khi `HEAD` detached (đưa nhánh lên commit bằng `git branch -f <nhánh> HEAD`)
và khi một path có phần đã stage riêng (index giữ nguyên, `git status` thấy chênh với `HEAD` mới).

`commit` tự chờ khoá thoáng qua của lệnh git nền 5 giây. Khoá có sẵn thì dừng với *chưa commit gì*; khoá xuất hiện ở bước cuối thì báo
*commit … ĐÃ THÀNH* kèm lệnh `git reset -q -- <path>` để đưa nốt index theo commit.

## Bẫy

| Bẫy | Hệ quả |
|---|---|
| `git rm --cached` rồi commit bằng `git commit -- <path>` hay `--whole` | file còn trên đĩa nên được thêm lại, commit như không có gì; dùng `--untrack` |
| Commit lại khi thấy *ĐÃ THÀNH* | nhánh có hai commit cho một việc; chỉ chạy lệnh `git reset` được in ra |
| Chạy `list` rồi để working tree đổi trước `commit` | số hunk trôi, commit nhầm hunk; `list` và `commit` liền nhau. Có bước dài ở giữa (soát, chờ duyệt) thì `save` ngay sau khi chọn, `locate` ngay trước `commit` |
| Chọn hunk của mình bằng cách loại hunk mang chữ của phiên khác | hunk của họ không mang chữ ấy lọt vào im lặng (đo 2026-12: hai hunk lọt, chỉ lộ khi đọc danh sách). Nhận từng hunk mình đã viết; đọc hết hunk có dấu `*` mà `save` in ra |
| `changed` ghi file rồi commit không soát | phiên khác tạo file giữa hai lệnh thì file đó không vào danh sách (an toàn), nhưng file phiên khác đã có từ trước vào nếu quên `--exclude`; đọc danh sách trước `commit` |
| Một file vừa `--hunks` vừa `--patch` | hunk `-U0` không có ngữ cảnh, hunk áp trước làm trôi số dòng của hunk sau; tool từ chối, gom mọi hunk của file đó vào một patch |
| `--whole` trên file người khác cũng đang sửa | file lấy nguyên lúc commit, kể cả phần họ ghi sau lần soát; dùng `--hunks`, và soát số dòng mỗi file trong `--stat` tool in ra |
| Gán dòng `locate` in ra vào một biến rồi truyền `$H` | dấu nháy trong dòng ấy thành ký tự, tool dừng ở `ValueError`; dán thẳng `--hunks "<path>:…"` vào lệnh `commit` |
| File mới chưa track đưa vào `--hunks` | diff với `HEAD` của file chưa track rỗng; file mới dùng `--whole` |
| Commit trong submodule không đổi con trỏ ở dự án | dự án vẫn trỏ bản cũ; developer yêu cầu commit con trỏ thì chạy thêm một lần ở dự án với `--whole <đường dẫn submodule>` |
| `save` ghi file vào trong repo | file ấy hiện `??` trong `git status`, `changed` kéo nó vào commit; để ở thư mục tạm của phiên |
| Path chính mình đã stage trước (`git mv`, `git add` của mình hay subagent) | commit đúng working tree nhưng index giữ bản stage cũ, tool cảnh báo, `git status` hiện `MM`; `git diff HEAD -- <path>` rỗng thì `git restore --staged <path>` |

## Kiểm

`selftest` 77/77. Ca bỏ từng bước của `save`, `locate`, phép đọc `--hunks` dùng chung với `commit`, của phần soát, chờ,
báo khoá, và của `--whole`, `--untrack`: `Editor/PartialCommit/Tools~/partial_commit_cases.json`, đỏ 31/31 (2026-12-26);
sửa phần nào trong đó thì chạy lại:

```bash
python -X utf8 -I "<horcrux>/Editor/MutateCheck/Tools~/mutate_check.py" run --root "<horcrux>/Editor/PartialCommit/Tools~" --cases "<horcrux>/Editor/PartialCommit/Tools~/partial_commit_cases.json" --workers 5 --show "^FAIL" -- '{python}' -X utf8 -I '{root}/partial_commit.py' selftest
```

Trên một repo thật, bốn file hai phiên cùng sửa, 23 hunk đã lưu: `locate` ra đúng số của bản viết tay trước đó ở ba lần file
đổi, và từ chối cùng một hunk khi nó dính sửa của phiên kia.

Trên bản clone của một repo thật: phát lại một commit bỏ 1.572 file khỏi git từng dựng bằng tay thì `--untrack` ra đúng cây
ấy, 1,2 giây, đủ 1.572 file còn trên đĩa, `git status` sạch.
