Code: `Agent/Tools~/repo_audit.py`

# RepoAudit — kiểm kê file, từ vựng cấm, đoạn trùng, trang `.html` lệch bản `.md`

`pages` soát một cặp tài liệu vừa sửa (mục riêng bên dưới). Ba lệnh còn lại trả lời ba câu hỏi trước khi dọn một repo: *file này còn ai đọc không*, *chữ của hệ đã bỏ còn sót ở đâu* và *điều nào đang viết
ở hai nơi*. `inventory` trả lời câu đầu thành một bảng để người dọn phân xử, `vocab` trả lời câu sau thành dòng lỗi mà
lệnh kiểm của repo gọi lại được, `dupes` trả lời câu cuối thành danh sách cặp đoạn gần giống.

## Ngữ cảnh đã chốt

| Mục | Chốt |
|---|---|
| Người dùng | agent dọn repo (xoá hệ cũ, đổi tên khái niệm); lệnh kiểm `Agent/` của một repo gọi `vocab` để chữ đã bỏ không quay lại |
| Đầu vào | file trong git của mỗi `--repo` (bỏ `.meta`, con trỏ submodule) · thư mục ngoài git dưới `--outside`, tới sâu 3 · file từ vựng JSON của repo đang dọn |
| Đầu ra | `inventory`: TSV một dòng một mục, bản tóm ra màn hình · `vocab`: `đường dẫn:dòng: <từ>: <đoạn>`, dòng cuối `lỗi: n`, mã thoát 1 khi có lỗi · `dupes`: mỗi cặp `điểm (bộ ba chung)  <repo>/<file>:<dòng>  ~  …` kèm hai đoạn, dòng cuối `đơn vị: n · cặp: k`, luôn thoát 0 · `pages`: `đường dẫn: <lỗi>`, dòng cuối `trang: n · lỗi: k`, mã thoát 1 khi có lỗi hay không thấy trang nào |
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
python -X utf8 -I Agent/Tools~/repo_audit.py pages [--standalone] <trang.html | thư mục> ...
python -X utf8 -I Agent/Tools~/repo_audit.py selftest
```

**`pages`:** mỗi trang `.html` so với file `.md` cùng tên cạnh nó (thêm `--standalone` cho trang tổng hợp nhiều `.md` không có `.md` cùng tên), sau khi bỏ thẻ và giải entity. Năm lỗi: chuỗi trong `<code>` không có trong `.md` (bỏ khối `<pre>`, bỏ qua ở `--standalone`) · `href="#…"` trỏ `id` không tồn tại · `<section id>` không có trong mục lục · ký tự vô hình (NBSP, SHY, ZWSP, BOM giữa file) · nhãn `&lt;name&gt;` trong `<pre class="mermaid">` khi bật `htmlLabels: true` (trình duyệt giải thành thẻ lạ và nuốt mất chữ). Khớp theo chuỗi con, nên tên ngắn có thể trúng nhờ một tên dài hơn. Không soát: dòng "Trước khi chạy" đã sang đủ chưa, câu chữ có khớp nghĩa không — đọc tay. `.md` viết `Call(x)` còn trang viết `IType.Call(x)` cũng là lỗi: chép đúng chuỗi của `.md`.

**`dupes`:** đơn vị là đoạn văn, mục danh sách, hàng bảng (bỏ khối code, tiêu đề, đơn vị dưới `--min-shingles` 8 bộ ba).
Điểm = số bộ ba từ liền nhau chung ÷ số bộ ba của đơn vị ngắn hơn, nên một câu chép vào đoạn dài vẫn ra 1.0. Bộ ba nằm ở
hơn `--common` 12 đơn vị là chữ khuôn (đầu bảng, câu mở memory), không tính; cặp cần ≥ `--min-shared` 6 bộ ba chung.
`--extra <file.jsonl>:<trường>` (trường lồng viết `from.lesson`) thêm mỗi hàng làm đơn vị và chỉ in cặp chạm hàng.
Trường có con trỏ sẵn tới chỗ luật được viết (như `from.lesson`) trả lời câu "luật nào có máy canh" chắc hơn so chữ.
Đo trên repo tool cùng Horcrux (~9.500 đơn vị): 0,6 s.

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

`pages`: trang khớp thì sạch, kể cả khi `.md` ngắt dòng giữa một tên; tên lạ trong `<code>`, mục lục trỏ hụt, section thiếu
mục lục, ký tự vô hình, thẻ lạ trong Mermaid bật `htmlLabels: true` ra đúng lỗi của mình; `--standalone`, `{name}` trong Mermaid và BOM đầu file qua.
