Code: `Agent/Tools~/repo_audit.py`

# RepoAudit — kiểm kê file và từ vựng cấm cho một đợt dọn repo

Hai câu hỏi trước khi dọn một repo: *file này còn ai đọc không* và *chữ của hệ đã bỏ còn sót ở đâu*. `inventory` trả lời
câu đầu thành một bảng để người dọn phân xử, `vocab` trả lời câu sau thành dòng lỗi mà lệnh kiểm của repo gọi lại được.

## Ngữ cảnh đã chốt

| Mục | Chốt |
|---|---|
| Người dùng | agent dọn repo (xoá hệ cũ, đổi tên khái niệm); lệnh kiểm `Agent/` của một repo gọi `vocab` để chữ đã bỏ không quay lại |
| Đầu vào | file trong git của mỗi `--repo` (bỏ `.meta`, con trỏ submodule) · thư mục ngoài git dưới `--outside`, tới sâu 3 · file từ vựng JSON của repo đang dọn |
| Đầu ra | `inventory`: TSV một dòng một mục, bản tóm ra màn hình · `vocab`: `đường dẫn:dòng: <từ>: <đoạn>`, dòng cuối `lỗi: n`, mã thoát 1 khi có lỗi |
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
python -X utf8 -I Agent/Tools~/repo_audit.py selftest
```

**File từ vựng:** `words` `{id: {"re": regex không phân biệt hoa thường, "why": lý do cấm}}` · `skip` glob đường dẫn
không soát (ảnh, dữ liệu) · `allow` `[{"path": glob, "word": id, "line": chuỗi con của dòng (tuỳ), "why": lý do}]`. Glob
theo `fnmatch`, `*` khớp cả `/`. `vocab` không soát chính file từ vựng khi nó nằm trong repo.

**Đọc kết quả:** cột `readers` 0 là ứng viên xoá, chưa phải kết luận: mở file, tìm người đọc theo tên khái niệm trước khi
xoá · `dir:` là chỉ thư mục cha được nhắc · `~` là tên file trần trùng nhiều file. Ở `vocab`, `miễn không còn khớp, xoá`
là miễn cũ: chỗ nó miễn đã sửa, bỏ dòng miễn đi.

## Cách kiểm

`selftest` dựng một repo git tạm: đọc qua đường dẫn, `import`, type C#, trích dẫn, thư mục cha; một dòng trúng, một dòng
miễn, một miễn cũ phải đỏ; bỏ chỗ trúng và miễn cũ thì xanh, kể cả khi file từ vựng nằm trong repo.
