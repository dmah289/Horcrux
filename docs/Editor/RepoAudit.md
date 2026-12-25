Code: `Agent/Tools~/repo_audit.py`

# RepoAudit — kiểm kê file, từ vựng cấm, đoạn trùng, trang `.html` lệch bản `.md`, lệnh không có thật trong tài liệu

`pages` soát một cặp tài liệu vừa sửa, `commands` soát lệnh mà tài liệu nêu (hai mục riêng bên dưới). Ba lệnh còn lại trả lời ba câu hỏi trước khi dọn một repo: *file này còn ai đọc không*, *chữ của hệ đã bỏ còn sót ở đâu* và *điều nào đang viết
ở hai nơi*. `inventory` trả lời câu đầu thành một bảng để người dọn phân xử, `vocab` trả lời câu sau thành dòng lỗi mà
lệnh kiểm của repo gọi lại được, `dupes` trả lời câu cuối thành danh sách cặp đoạn gần giống; `dupes --py` hỏi câu đó
với code Python.

## Ngữ cảnh đã chốt

| Mục | Chốt |
|---|---|
| Người dùng | agent dọn repo (xoá hệ cũ, đổi tên khái niệm); lệnh kiểm `Agent/` của một repo gọi `vocab` để chữ đã bỏ không quay lại |
| Đầu vào | file trong git của mỗi `--repo` (bỏ `.meta`, con trỏ submodule) · thư mục ngoài git dưới `--outside`, tới sâu 3 · file từ vựng JSON của repo đang dọn |
| Đầu ra | `inventory`: TSV một dòng một mục, bản tóm ra màn hình · `vocab`: `đường dẫn:dòng: <từ>: <đoạn>`, dòng cuối `lỗi: n`, mã thoát 1 khi có lỗi · `dupes`: mỗi cặp `điểm (bộ ba chung)  <repo>/<file>:<dòng>  ~  …` kèm hai đoạn, dòng cuối `đơn vị: n · cặp: k`, luôn thoát 0 (`--py`: vị trí là `<file>:<dòng đầu>-<dòng cuối>`) · `pages`: `đường dẫn: <lỗi>`, dòng cuối `trang: n · lỗi: k`, mã thoát 1 khi có lỗi hay không thấy trang nào · `commands`: `<repo>/<file>:<dòng>: <script> <lệnh>: script không có lệnh này`, dòng cuối `script: n · chỗ gọi: m · lỗi: k`, mã thoát 1 khi có lỗi |
| Chỗ đặt | `Agent/Tools~/`: Unity không import; từ vựng là của repo dùng nó (NT8), Horcrux chỉ giữ cơ chế |
| Phụ thuộc | `git`, thư viện chuẩn Python; chạy được bằng `-I` |

**Cố ý không làm:** tự xoá hay tự sửa file — cột `readers` là heuristic (khớp đường dẫn, tên file, `import`, type C#,
trích dẫn, thư mục cha), không chứng minh không ai đọc · soát file ngoài git bằng `vocab` — dữ liệu máy không phải tài
liệu của repo.

## Lệnh

```
python -X utf8 -I Agent/Tools~/repo_audit.py inventory --words <words.json> --repo <dir> [--repo <dir> ...]
                                             [--outside <dir> ...] [--cite <đường dẫn>=<regex> ...] [--out <file.tsv>]
python -X utf8 -I Agent/Tools~/repo_audit.py vocab --words <words.json> --repo <dir>
python -X utf8 -I Agent/Tools~/repo_audit.py dupes --repo <dir> [--repo <dir> ...] [--glob '*.md'] [--skip <glob>]
                                             [--extra <file.jsonl>:<trường>[,<trường>]] [--threshold 0.5] [--limit 400]
python -X utf8 -I Agent/Tools~/repo_audit.py dupes --py --repo <dir> [--repo <dir> ...] [--skip <glob>]
                                             [--min-shingles 25] [--threshold 0.55] [--common 40] [--limit 400]
python -X utf8 -I Agent/Tools~/repo_audit.py pages [--standalone] <trang.html | thư mục> ...
python -X utf8 -I Agent/Tools~/repo_audit.py commands --repo <dir> [--repo <dir> ...] [--skip <glob>]
python -X utf8 -I Agent/Tools~/repo_audit.py selftest
```

**`pages`:** mỗi trang `.html` so với file `.md` cùng tên cạnh nó (thêm `--standalone` cho trang tổng hợp nhiều `.md` không có `.md` cùng tên), sau khi bỏ thẻ và giải entity. Năm lỗi: chuỗi trong `<code>` không có trong `.md` (bỏ khối `<pre>`, bỏ qua ở `--standalone`) · `href="#…"` trỏ `id` không tồn tại · `<section id>` không có trong mục lục · ký tự vô hình (NBSP, SHY, ZWSP, BOM giữa file) · nhãn `&lt;name&gt;` trong `<pre class="mermaid">` khi bật `htmlLabels: true` (trình duyệt giải thành thẻ lạ và nuốt mất chữ). Khớp theo chuỗi con, nên tên ngắn có thể trúng nhờ một tên dài hơn. Không soát: dòng "Trước khi chạy" đã sang đủ chưa, câu chữ có khớp nghĩa không — đọc tay. `.md` viết `Call(x)` còn trang viết `IType.Call(x)` cũng là lỗi: chép đúng chuỗi của `.md`.

**`commands`:** mỗi chỗ `.md`, `.html` viết `<script>.py <lệnh>` như code (mở bằng dấu nháy ngược, `<code>`, hay `python …`)
so với lệnh con mà script cùng tên file khai bằng `argparse`. Tài liệu nêu lệnh đã đổi tên hay chưa từng có thì đọc vẫn trôi,
chỉ lộ khi có người gõ. Script và tài liệu của mọi `--repo` gộp làm một, nên tài liệu repo này nêu script repo kia cũng soát
được. Tên lệnh lấy rộng (mọi chuỗi và tên đối số trong hàm khai lệnh, cả hàm chung nó gọi) để lệnh đúng không bị báo.
Không thấy: script tự đọc `sys.argv`; hai script trùng tên file mà một bản không có lệnh con; cờ sai (`--x`); lệnh có thật mà
tài liệu nói sai việc nó làm. Hàm của một module thì viết tách tên hàm và tên file; viết liền như một lệnh là lỗi.

**`dupes`:** đơn vị là đoạn văn, mục danh sách, hàng bảng (bỏ khối code, tiêu đề, đơn vị dưới `--min-shingles` 8 bộ ba).
Điểm = số bộ ba từ liền nhau chung ÷ số bộ ba của đơn vị ngắn hơn, nên một câu chép vào đoạn dài vẫn ra 1.0. Bộ ba nằm ở
hơn `--common` 12 đơn vị là chữ khuôn (đầu bảng, câu mở memory), không tính; cặp cần ≥ `--min-shared` 6 bộ ba chung.
`--extra <file.jsonl>:<trường>` (trường lồng viết `from.lesson`) thêm mỗi hàng làm đơn vị và chỉ in cặp chạm hàng.
Trường có con trỏ sẵn tới chỗ luật được viết (như `from.lesson`) trả lời câu "luật nào có máy canh" chắc hơn so chữ.
Đo trên repo tool cùng Horcrux (~9.500 đơn vị): 0,6 s.

**`dupes --py`:** cách chấm và cách in của `dupes`, mặc định soát `*.py`, không đi với `--extra`. File không parse được
thì nêu ở stderr và bỏ qua.

- **Đơn vị:** mỗi câu lệnh ghép (hàm, `for`, `while`, `with`, `try`, `if`; hàm chỉ tính thân, bỏ tên, tham số,
  decorator, docstring) và mỗi dict literal từ 4 khoá, ở bất kỳ vị trí nào; dict là đối số của một lời gọi cũng là chỗ
  hay chép.
- **Token:** đi thẳng AST của đơn vị: tên loại node và toán tử, tên thuộc tính, tên đối số; tên **không** gán trong đơn vị
  giữ nguyên, tên gán trong đơn vị (đích gán, `for`, `with`, comprehension, tham số) thành `v0`, `v1`… theo thứ tự gặp,
  nên bản chép đổi tên biến vẫn khớp; số và chuỗi tới 20 ký tự giữ nguyên, chuỗi dài hơn thành một token, chữ của
  f-string bỏ.
- **Cặp:** trong một file hay giữa các file. Không ghép một đơn vị với đơn vị bao nó hay nằm trong nó; cặp đã nằm gọn
  trong một cặp bao ngoài thì không in, nên một hàm bị chép ra một dòng; hai đơn vị cùng dải dòng (câu lệnh một dòng
  và dict trong nó) là một cặp.
- **Số mặc định:** bộ ba token; `--min-shingles` 25, `--threshold` 0.55, `--common` 40. Trần chữ khuôn cao hơn văn xuôi
  vì một đoạn code được đếm ở cả từng đơn vị bao nó. Đo trên một thư mục code thật (3.312 đơn vị, giữ 2.453 từ 25 bộ
  ba): 49 cặp, 4 s. Ngưỡng 0.6 còn 33 cặp nhưng sót dict chép; `--min-shingles` 20 lên 310 cặp; `--common` 12 còn 3 cặp ở
  ngưỡng 0.6 và sót gần hết đoạn chép.
- **Đọc một cặp:** `điểm (bộ ba chung)  <repo>/<file>:<đầu>-<cuối>  ~  …`, hai dòng dưới là dòng đầu của mỗi bên. Mở cả
  hai dải rồi mới kết luận: code test và các lời gọi cùng khuôn (`with` mở file, `try` quanh import) cũng ra cặp.
- **Không thấy:** đoạn ngắn hơn 25 bộ ba (vòng lặp hai ba dòng); bản chép đã đảo nhiều câu lệnh; một khái niệm tính theo
  hai cách; bản chép đổi tên biến khai báo ngoài đơn vị (khớp yếu đi); đoạn chép ở rất nhiều nơi (bộ ba của nó thành chữ
  khuôn); list, tuple literal và dict dưới 4 khoá ngoài câu lệnh ghép.

**File từ vựng:** `words` `{id: {"re": regex không phân biệt hoa thường, "why": lý do cấm}}` · `skip` glob đường dẫn
không soát (ảnh, dữ liệu) · `allow` `[{"path": glob, "word": id, "line": chuỗi con của dòng (tuỳ), "why": lý do}]`. Glob
theo `fnmatch`, `*` khớp cả `/`. `vocab` không soát chính file từ vựng khi nó nằm trong repo.

**Đọc kết quả:** cột `readers` 0 là ứng viên xoá, chưa phải kết luận: mở file, tìm người đọc theo tên khái niệm trước khi
xoá · `dir:` là chỉ thư mục cha được nhắc · `~` là tên file trần trùng nhiều file. Ở `vocab`, `miễn không còn khớp, xoá`
là miễn cũ: chỗ nó miễn đã sửa, bỏ dòng miễn đi.

## Cách kiểm

`selftest` dựng một repo git tạm: đọc qua đường dẫn, `import`, type C#, trích dẫn, thư mục cha; một dòng trúng, một dòng
miễn, một miễn cũ phải đỏ; bỏ chỗ trúng và miễn cũ thì xanh, kể cả khi file từ vựng nằm trong repo. `dupes`: một câu viết lại vài
chữ ở hai file ra đúng một cặp; câu đó trong khối code, chữ khuôn lặp ở 17 file và một đoạn chỉ mượn 7 bộ ba (dưới
ngưỡng) không thành cặp; `--extra` với đường dẫn ổ đĩa Windows ra hai cặp chạm đúng hàng. Đối chứng bằng `MutateCheck`:
bỏ từng bước (bỏ khối code, chặn chữ khuôn, ngưỡng, lọc cặp chạm hàng, tách đường dẫn ở dấu `:` cuối) đều đỏ, 5/5.

`dupes --py`: một hàm chép sang file khác, đổi mọi tên cục bộ, docstring và lời một câu báo, ra đúng một cặp kèm dải
dòng, điểm 1.00; một hàm khác hẳn, vòng lặp nằm trong chính hàm và file hỏng cú pháp (nêu ở stderr) không thành cặp; hai
dict cùng bộ khoá ra một cặp; câu lệnh một dòng chép nguyên ra một cặp. Bỏ một trong bảy bước (đánh số tên cục bộ, gộp
chuỗi dài, bỏ docstring, lọc đơn vị bao nhau, lọc cặp nằm trong cặp, gộp cặp cùng dải dòng, bỏ qua file hỏng cú pháp)
đều đỏ.

`commands`: lệnh khai thẳng, qua vòng lặp, qua hàm chung ở file khác, và script không có lệnh con hay hỏng cú pháp thì sạch;
ba lệnh không có ở bảng, `<code>` và dòng `python …` ra đúng dòng. Bỏ một trong bảy bước (hàm chung, tên đối số,
gạch dưới thành gạch nối, script trùng tên, dòng `python …`, tên file đứng sau tên script, file hỏng cú pháp) đều đỏ. Trên một repo thật
(76 script, 552 chỗ gọi) ở bản trước một lượt soát tài liệu: 13 lỗi, 10 chỗ nêu lệnh không có thật, 3 chỗ viết tên hàm hay
tên phép đo như lệnh; lượt soát đọc tay sửa 9 trong 10 chỗ ấy, sót một (đo 2026-12-25).

`pages`: trang khớp thì sạch, kể cả khi `.md` ngắt dòng giữa một tên; tên lạ trong `<code>`, mục lục trỏ hụt, section thiếu
mục lục, ký tự vô hình, thẻ lạ trong Mermaid bật `htmlLabels: true` ra đúng lỗi của mình; `--standalone`, `{name}` trong Mermaid và BOM đầu file qua.
