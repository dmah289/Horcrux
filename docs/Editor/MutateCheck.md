Code: `Editor/MutateCheck/Tools~/mutate_check.py`

# MutateCheck — chứng minh từng bước của một phép kiểm có thể đỏ

Lượt đối chứng mà `workflow` › tra cứu › Nghiệm thu đòi ("mỗi bước có ít nhất một ca đỏ khi bước đó bị bỏ"): liệt kê các bước
dưới dạng thay thế văn bản, tool chạy lệnh kiểm trên một bản sao mới cho mỗi thay thế và báo ca nào phép kiểm không bắt được.

## Ngữ cảnh đã chốt

| Mục | Chốt |
|---|---|
| Người dùng | agent nghiệm thu script, tool hay phép kiểm vừa viết hoặc sửa, trước khi báo xong |
| Đầu vào | một thư mục, danh sách ca JSON, lệnh kiểm thoát khác 0 khi lỗi (thường là `selftest` của script) |
| Đầu ra | một dòng mỗi ca, rồi `đỏ k/n`; mã thoát `0` mọi ca đỏ · `1` có ca xanh · `2` không chạy được: file ca hỏng hay không đọc được, thiếu lệnh, lệnh không khởi động được, hoặc bản nguyên vẹn đã đỏ |
| Ranh giới | không sửa thư mục được đưa vào: `file` của ca là đường dẫn tương đối nằm trong đó; bản sao tạo ở thư mục tạm hệ thống và xoá cuối lượt. Có `--sealed` thì lệnh kiểm không gọi được chương trình ngoài thư mục Python, client HTTP đọc biến proxy không ra mạng |
| Chỗ đặt | `Editor/MutateCheck/Tools~/`; Python 3.10+, chỉ thư viện chuẩn; không có C# |

**Cố ý KHÔNG làm**

| Không làm | Vì |
|---|---|
| Tự sinh đột biến (xoá dòng, lật toán tử) | "bước" là đơn vị ý nghĩa do người viết đặt tên; đột biến mù tràn báo cáo bằng biến thể tương đương không ai phán được |
| Nhiều sửa trong một ca | mỗi đối chứng đã viết đều bỏ một bước bằng một thay thế; bước trải trên hai chỗ thì đặt tên bằng `old` lớn hơn |

**Quyết định trái trực giác**

| Chỗ | Vì |
|---|---|
| Bản sao mới cho mỗi ca, không sửa rồi khôi phục | khôi phục file có thể để bộ nhớ đệm bytecode của Python (khoá theo mtime và cỡ) đưa code đã đột biến cho ca sau |
| Quá giờ tính là đỏ, ghi nhãn `quá giờ` | bước bị bỏ đã đổi hành vi quan sát được; nhãn để người đọc phán treo có đúng là cú bắt họ muốn không |
| `--sealed` bịt bằng PATH và proxy, không bằng sandbox mạng | bản đột biến hay bỏ đúng chốt đứng giữa phép kiểm và dịch vụ ngoài: chốt mất thì lệnh kiểm đi tiếp tới lời gọi thật, tốn hạn mức. Lời gọi đó là một CLI trên PATH hay một client HTTP; hai biến môi trường chặn cả hai mà không cần quyền hệ thống. Socket thô và chương trình gọi bằng đường dẫn tuyệt đối vẫn đi qua |
| Chương trình đầu của lệnh cũng tìm theo PATH bịt | Windows tìm chương trình theo PATH của tiến trình cha, không theo môi trường truyền xuống; không tìm lại thì `git …` vẫn chạy dù PATH bịt không có nó |

## Luồng dữ liệu

```
cases.json ──► case_errors (sai một chỗ là bỏ cả file, thoát 2)
root ──copy──► bản nguyên vẹn ──chạy lệnh──► đỏ? → thoát 2 "NGUYÊN VẸN ĐÃ ĐỎ"
       └─copy mỗi ca──► thay old→new một lần ──chạy lệnh──► dòng ĐỎ | XANH ──► đỏ k/n, thoát 0 | 1
```

## Dùng

```bash
python -X utf8 -I "<horcrux>/Editor/MutateCheck/Tools~/mutate_check.py" run --root <thư mục> --cases <cases.json> [--timeout 300] [--sealed [--allow git]] -- <lệnh>...
python -X utf8 -I "<horcrux>/Editor/MutateCheck/Tools~/mutate_check.py" selftest
```

| Tham số | Nghĩa |
|---|---|
| `--root` | thư mục được chép cho mỗi lượt chạy; `file` của ca tính từ đó. Chọn thư mục nhỏ nhất lệnh cần: nó được chép một lần mỗi ca |
| `--cases` | `[{"name", "file", "old", "new"}]`, UTF-8 có hoặc không BOM; `file` tương đối, nằm trong `--root`, UTF-8; `old` xuất hiện đúng một lần, `new` khác `old`, tên không trùng. Xuống dòng đọc thành `\n`, nên `old` nhiều dòng khớp cả file CRLF; bản sao đột biến ghi bằng `\n` |
| `--timeout` | giây mỗi lượt, mặc định 300 |
| `--sealed` | lệnh kiểm chạy với PATH chỉ thư mục Python đang chạy tool và `HTTP_PROXY`, `HTTPS_PROXY`, `ALL_PROXY` trỏ `127.0.0.1:9` (bỏ `NO_PROXY`). Dùng khi code được kiểm có đường tới dịch vụ ngoài tính tiền hay tốn hạn mức |
| `--allow <tên>` | chỉ với `--sealed`, lặp được: thêm thư mục của chương trình đó (tìm trên PATH máy) vào PATH bịt, cho lệnh kiểm cần `git` hay công cụ cục bộ; không thấy chương trình thì thoát 2 |
| lệnh | sau `--`; `{root}` thành bản sao, `{python}` thành Python đang chạy tool; chạy với bản sao là thư mục hiện tại |

Ví dụ — hai bước của một script có `selftest`, nằm trong `tests_demo/`:

```json
[{"name": "bỏ kiểm rỗng", "file": "demo.py",
  "old": "    if not items:", "new": "    if False:"}]
```

```bash
python -X utf8 -I "<horcrux>/Editor/MutateCheck/Tools~/mutate_check.py" run --root tests_demo --cases cases.json -- {python} -X utf8 -P {root}/demo.py selftest
```

Lưu file ca trong repo, kèm lệnh chạy lại và kết quả ở tài liệu của script được kiểm (`workflow` › Nghiệm thu): ca chỉ
nằm ở thư mục tạm thì mất cùng phiên, lần sửa sau không đối chứng lại được. Sửa script thì chạy lại bộ ca: `old` không
còn hay bản nguyên vẹn đã đỏ (gốc chép thiếu file mới import) đều thoát 2, chỉ đúng chỗ bộ ca đã cũ so với code.

## Bẫy

| Bẫy | Hệ quả |
|---|---|
| Lệnh import từ đường dẫn tuyệt đối ngoài `{root}` | kiểm bản gốc, không phải bản sao: mọi ca về xanh; với module anh em, dùng đường dẫn tương đối theo script hoặc đặt chúng trong `--root` |
| Coi ca xanh là lỗi của tool | ca xanh là phát hiện: thêm phép kiểm bắt bước bị bỏ, hoặc nói vì sao bước không quan sát được rồi bỏ ca |
| `--allow` một chương trình nằm chung thư mục với dịch vụ ngoài | cả thư mục vào PATH bịt: trên Linux, macOS `git` ở `/usr/bin` cùng gần mọi chương trình, PATH bịt gần như mở; soát thư mục `which <tên>` trước |
| Bản nguyên vẹn đỏ dưới `--sealed` mà chạy thường thì xanh | lệnh kiểm cần một chương trình ngoài thư mục Python (`FileNotFoundError` ở dòng cuối): thêm `--allow` cho chương trình không tốn gì, không bỏ `--sealed` |

## Nghiệm thu

`selftest` 29 phép kiểm: bước có phủ thì đỏ · bước không phủ thì xanh, thoát 1 · ca không thấy đột biến của ca trước · `old`
nhiều dòng khớp file CRLF · treo thì đỏ và có nhãn · thư mục được đưa vào không đổi · mười một kiểu dữ liệu ca hỏng thoát 2
(đường dẫn tuyệt đối và `..`, file không phải UTF-8 trong số đó) · lệnh không khởi động được và bản nguyên vẹn đã đỏ thoát 2 ·
qua CLI: file ca có BOM, thiếu lệnh, file ca không đọc được · `--sealed`: một chương trình giả trên PATH máy gọi được khi
không bịt (đối chứng), không gọi được khi bịt, proxy https là cổng chết, `--allow` mở đúng thư mục chương trình và
báo chương trình không có, lệnh kiểm có trên PATH máy mà ngoài PATH bịt thoát 2, `--allow` thiếu `--sealed` thoát 2.
Đối chứng: tool chạy trên chính nó với 23 ca, mỗi ca một bước: 23/23 đỏ; tám ca bỏ từng bước của `--sealed`: 8/8 đỏ.
