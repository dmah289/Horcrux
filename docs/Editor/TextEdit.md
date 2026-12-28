Code: `Editor/TextEdit/Tools~/text_edit.py`

# TextEdit — thay chuỗi chính xác trên nhiều file trong một lệnh

Một lượt dọn, đổi tên khái niệm hay ghi bài học thường là vài chục chỗ thay chữ rải trên chục file. Sửa từng chỗ bằng
công cụ Edit tốn một lượt đọc và một lời gọi mỗi chỗ; script thay chuỗi viết tay mỗi lần lại vấp cùng mấy lỗi: chuỗi
khớp hai chỗ, file CRLF không khớp chuỗi `\n`, sửa được nửa số file rồi dừng. Tool này nhận một file spec, soát mọi cặp ở
mọi file, chỉ ghi khi tất cả đều khớp đúng một lần.

## Ngữ cảnh đã chốt

| Mục | Chốt |
|---|---|
| Người dùng | agent sửa văn bản ở nhiều file một lượt: tài liệu, rule, memory, dữ liệu JSONL, comment |
| Đầu vào | file spec, đường dẫn trong đó tính từ `--root`, một trong ba dạng (Dùng): JSON `{đường dẫn: [[cũ, mới], ...]}`, chữ gồm các khối `=== `, bản vá gồm các khối `@@@ `; file được sửa là UTF-8, có hoặc không BOM |
| Đầu ra | một dòng mỗi file (`<đường dẫn>: n cặp`), dòng cuối `đã ghi: k file`; lỗi in `LỖI <đường dẫn>: cặp i: …`, thoát 1, không ghi gì |
| Ranh giới | chỉ sửa file đã có; không tạo, không xoá, không dời file |
| Chỗ đặt | `Editor/TextEdit/Tools~/`; Python 3, thư viện chuẩn, chạy được bằng `-I`; không có C# |

**Cố ý KHÔNG làm**

| Không làm | Vì |
|---|---|
| Đoạn giữa hai mốc lấy mốc cuối xa nhất, hay nhận mốc đầu khớp nhiều chỗ | cắt lố mất chữ chưa đọc; mốc cuối gần nhất cắt thiếu thì còn thấy ngay trong file, và lệnh in số dòng cùng dòng đầu, dòng cuối của đoạn bỏ |
| Regex, thay mọi chỗ khớp | thay hàng loạt theo mẫu là đổi tên — `RenameAudit.md` chứng minh nó chỉ đổi tên; tool này thay từng chỗ đã đọc, khớp hai chỗ là dấu hiệu chuỗi cũ chưa đủ dài |
| Tạo file mới | công cụ Write đã làm; gộp vào thì spec có hai nghĩa |

**Quyết định trái trực giác**

| Chỗ | Vì |
|---|---|
| Spec viết `\n`, file CRLF thì tool đổi cả chuỗi cũ và mới sang CRLF | chuỗi cũ nhiều dòng viết `\n` không khớp file CRLF, và chuỗi mới `\n` để file lẫn hai kiểu xuống dòng |
| Các cặp của một file áp nối nhau, đếm trên văn bản đã áp các cặp trước | cặp sau sửa tiếp chỗ cặp trước vừa viết mà không phải gộp hai cặp |
| Soát mọi file rồi mới ghi | dừng giữa chừng để repo ở trạng thái nửa cũ nửa mới, phải dò lại file nào đã sửa |
| Có dạng chữ cạnh JSON | JSON bắt thoát mọi `"`, `\` và xuống dòng: với đoạn nhiều dòng, agent viết script Python để sinh spec thay vì viết spec (đo 2026-12: hai phiên, năm và mười script như vậy). Trong 30 ngày, hook chặn script thay chữ viết tay 57 lần ở 35 phiên |
| Thay cả đoạn theo hai mốc (`....`, hoặc dòng mở và dòng kế của `@@@ `), không chép đoạn cũ | chép lại đoạn dài tốn chữ và dễ sai một ký tự; mốc đầu khớp đúng một chỗ đã đủ chỉ chỗ. Viết lại một mục hay bỏ một bảng dài thì cặp cũ–mới bắt chép nguyên đoạn sắp bỏ vào spec, nên agent quay về script `s[:i] + mới + s[j:]`: 65 script ở 21 phiên và subagent trong 30 ngày, chưa tính script chỉ chèn thêm (đo 2026-12-25) |
| Ghi hỏng thì thử lại chừng 2 s, hết lượt mới báo và nói đã ghi mấy file | trên Windows, tiến trình khác đang ánh xạ file vào bộ nhớ thì mở để ghi ném `OSError 22` dù quyền và đường dẫn đúng, nội dung cũ còn nguyên (dựng lại được, 2026-12-25); bên giữ thường nhả ngay. Lỗi thật (ổ đầy, file chỉ đọc) chậm thêm 2 s |
| Dạng chữ thô: chữ ngoài khối, mốc lặp trong khối là lỗi | bỏ qua thì một mốc gõ sai làm mất cả khối, lệnh vẫn báo đã ghi |

## Dùng

```bash
python -X utf8 -I "<horcrux>/Editor/TextEdit/Tools~/text_edit.py" apply <spec> [--root <dir>] [--dry-run]
python -X utf8 -I "<horcrux>/Editor/TextEdit/Tools~/text_edit.py" selftest
```

```json
{
  "docs/a.md": [["chuỗi cũ đủ dài để chỉ khớp một chỗ", "chuỗi mới"], ["dòng 1\ndòng 2", "dòng gộp"]],
  "Agent/Memory/inbox.md": [["", "\n### Dấu hiệu\n`2026-12` · vấp 1 · đã đo\n**Thấy:** … **Vì:** … **Làm:** …\n"]]
}
```

Đoạn nhiều dòng, nhiều `"` hay `\` thì viết chữ thô, không phải thoát ký tự nào:

```
=== Tools/a.py
<<<<
    pattern = "\\d+"
    return None
====
    return parse(line)
>>>>
<<<<
====
chữ nối vào cuối file
>>>>
```

Bỏ hay viết lại cả một đoạn dài thì không chép nó: phần cũ ghi dòng mở, một dòng `....`, dòng kết. Cả đoạn, kể cả hai mốc,
thành phần mới; giữ mốc nào thì viết lại nó ở phần mới:

```
=== docs/a.md
<<<<
## Mục viết lại
....
## Mục kế
====
## Mục viết lại
Nội dung mới.

## Mục kế
>>>>
```

Mốc đầu phải khớp đúng một chỗ; mốc cuối là chỗ gần nhất sau nó, ở đầu dòng. Mỗi mốc có thể chỉ là phần đầu của dòng: phần
còn lại của dòng mốc cuối ở lại sau chữ mới. JSON viết `[["mốc đầu", "mốc cuối"], "mới"]`, mốc cuối khớp cả giữa dòng. Chạy
`--dry-run` trước: mỗi đoạn in `thay n dòng, từ … tới …`.

Mốc đứng riêng một dòng, đúng bốn ký tự; nhiều khối dưới một `=== <đường dẫn>`, nhiều file trong một spec. Xuống dòng cuối
mỗi phần không tính vào phần đó: xoá trọn một dòng thì phần cũ kết bằng một dòng trống, phần mới để rỗng. Nội dung có dòng
trùng mốc thì dùng JSON.

Dạng thứ hai, bản vá: mỗi khối tự mang tên file, và thay đoạn thì dòng kế nằm ngoài đoạn nên không phải viết lại nó:

```
@@@ docs/a.md
chữ cũ, một hay nhiều dòng
===
chữ mới
@@@ docs/a.md :: ## Mục cần thay :: ## Mục kế
## Mục cần thay

Nội dung mới của cả mục.
@@@ tools/b.py ::     def _old( ::     def _next(
```

| Khối | Nghĩa |
|---|---|
| `@@@ <file>` | một cặp: chữ cũ, dòng `===`, chữ mới. Chữ cũ trống thì nối vào cuối file; chữ mới trống thì xoá trọn các dòng cũ |
| `@@@ <file> :: <đầu dòng mở> :: <đầu dòng kế>` | thay đoạn từ dòng mở (kể cả) tới dòng kế (không kể); thân trống thì xoá đoạn. Dòng mở phải khớp đúng một dòng, so cả thụt lề; dòng kế là dòng khớp đầu tiên sau nó, `END` là hết file. Dòng trống ngăn hai đoạn được giữ |

Dòng trống ở đầu và cuối mỗi phần bị bỏ. Chữ cần sửa có dòng mở đầu bằng `@@@ `, hoặc cặp có dòng đúng bằng `===`, thì dùng JSON.

| Tham số | Nghĩa |
|---|---|
| `apply <spec>` | áp spec, dạng nhận theo dòng đầu (`{` hay `[` là JSON, `@@@ ` là bản vá, còn lại là khối `=== `); trong JSON, chuỗi cũ rỗng thì nối chuỗi mới vào cuối file, thêm xuống dòng trước nếu file chưa kết bằng xuống dòng |
| `--root` | gốc của đường dẫn trong spec; mặc định thư mục hiện tại |
| `--dry-run` | soát và in như khi ghi, không ghi |

File lẫn CRLF và LF thì spec áp nguyên văn, kết quả ghi chú `file lẫn CRLF và LF`.

## Cách kiểm

`selftest` dựng file tạm: file CRLF nhận spec `\n` và giữ CRLF, cặp sau đếm trên kết quả cặp trước; nối cuối file thêm
xuống dòng và giữ BOM; một chuỗi vắng ở file thứ hai làm file thứ nhất không bị ghi; chuỗi khớp hai lần, file không UTF-8
báo lỗi; `--dry-run` không ghi. Đối chứng bằng `MutateCheck.md`: bỏ đổi CRLF, bỏ soát trước khi ghi, nhận chuỗi khớp
nhiều lần, bỏ xuống dòng khi nối, bỏ giữ BOM, `--dry-run` vẫn ghi — đỏ 6/6. Hai dạng chữ và chỗ ghi file: 28 ca bỏ bước ở
`Tools~/text_edit_cases.json`, đỏ 28/28; 11 spec JSON thật viết lại thành khối `=== ` đọc ra đúng cặp cũ (2026-12-25). Bản vá
`@@@ `: thay, xoá, nối trên file CRLF; dòng mở khớp hai dòng hay lệch thụt lề, dòng kế đứng trước, thiếu `===`, đầu khối
thiếu phần, chữ trước khối đầu đều dừng mà không ghi. Hai ca file bị giữ chỉ chạy trên Windows: `write_file(path, data, retries=40, delay=0.05)` mặc định chờ tối đa 2 s, riêng
`selftest` chạy 2 ca CLI thật qua tiến trình con, các ca còn lại chạy trong tiến trình và hai ca `mmap` dùng `retries=6, delay=0.01`
(ánh xạ 0,03 s thì ghi được sau khi nhả, giữ 5 s thì thoát 1) nên `selftest` xong dưới 0,7 s, 28 ca đối chứng xong dưới 5 s.
Từ gốc Horcrux:

```bash
python -X utf8 -I Editor/MutateCheck/Tools~/mutate_check.py run --root Editor/TextEdit/Tools~ --cases Editor/TextEdit/Tools~/text_edit_cases.json --workers 4 --show "^ĐỎ" -- {python} -X utf8 -I {root}/text_edit.py selftest
```
