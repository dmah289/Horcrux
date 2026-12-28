Code: `Editor/RunDiff/Tools~/run_diff.py`

# RunDiff — hai lượt đo của cùng một tập, khác nhau ở đâu

- **`compare`** — sửa code của một phép đo rồi chạy lại: ghép hàng của hai lượt theo khoá, đếm giá trị đổi, đổi dấu, mất,
  có lại; hàng có đáp án thì nói lượt nào gần đáp án hơn.
- **`tree`** — đổi chỗ chứa, format hay code mà kết quả phải giữ nguyên: so mọi giá trị của hai JSON dạng bất kỳ, hay của
  hai thư mục kết quả, không cần khai khoá.
- **`files`** — sửa thẳng trên một thư mục lớn, không giữ được bản cũ: băm mọi file trước và sau, rồi `compare` nói loại file
  nào đổi byte, file nào mất, thêm.
- **`records`** — file dữ liệu nằm trong git (JSON, JSONL giữ một mảng bản ghi): giữa hai commit, hay giữa một commit và đĩa,
  bản ghi nào đổi ở khoá nào, thêm, bớt, và tổng của mọi file. Số lượng ghi vào lời commit, báo cáo lấy ở dòng tổng, không đếm
  bằng trí nhớ.

## Ngữ cảnh đã chốt

| Mục | Chốt |
|---|---|
| Người dùng | agent vừa sửa một phép đo, một thuật toán, và còn giữ kết quả của code cũ (`workflow` › tra cứu › Đo trước–sau) |
| Đầu vào | `compare`: hai file JSON (mảng object, hay object chứa mảng ở `--rows`) hoặc JSONL; khoá nhận ra một hàng; đường của giá trị. `tree`: hai file `.json`, `.jsonl`, hay hai thư mục chứa chúng. `files`: một thư mục, file loại nào cũng được. `records`: một hay nhiều file trong git, đường của id |
| Ranh giới | chỉ đọc, trừ file kết quả của `files`; không chạy phép đo, không biết ý nghĩa của số |
| Chỗ đặt | `Editor/RunDiff/Tools~/`; Python 3.11+, chỉ thư viện chuẩn; không có C# |

**Quyết định trái trực giác**

| Chỗ | Vì |
|---|---|
| Hai hàng cùng khoá mà khác số thì từ chối, thoát 2 | lấy hàng sau đè hàng trước vẫn chạy và báo đổi giả (đo 2026-12: 82 báo đổi giả). Cùng khoá, cùng số thì gộp |
| Không ghép theo thứ tự hàng | lượt mới thêm hay bớt một hàng là mọi hàng sau lệch một bậc |
| Hàng mất số, có lại số đếm riêng, sai số chỉ tính trên hàng cả hai lượt có số | phép đo từ chối ca khó thì sai số trung bình của riêng nó tốt lên mà không đo đúng hơn |
| Đường không hàng nào có thì thoát 2 | gõ sai tên giá trị mà báo "không đổi" thì không ai biết |
| NaN tính là không ra số | mọi phép so với NaN đều sai, để nguyên thì thành "không đổi" |
| `tree`: mảng lệch số phần tử thì đếm phần tử bớt, thêm, không so từng cặp | một phần tử chèn ở đầu làm mọi cặp sau nó khác nhau. Cần biết hàng nào đổi thì `compare --key` |
| `tree`: khoá không phải một tên (`a/b-c`, `2026-12`) gộp thành `{}` | object dùng làm bảng tra thì khoá là dữ liệu: không gộp, 23.109 chỗ khác của một lượt đo thật thành 4.241 nhóm; gộp còn 48 |
| `records`: id thiếu hay trùng thì thoát 2, không tự lùi về số thứ tự | chèn một bản ghi ở đầu là mọi bản ghi sau thành "đổi". Mảng không mang id thì người gọi tự chọn `--key "#"`, khi biết mảng không chèn |
| `records`: file chưa có ở một lượt là mọi bản ghi thêm, hay bớt; commit không có thì thoát 2 | hai việc đều làm `git show` lỗi; gộp một thì gõ sai tên commit ra "thêm hết" |
| `tree`: `1.0` bằng `1`, còn `true` khác `1`, thiếu khoá khác `null` | hai thư viện ghi cùng một số hai kiểu; hai cặp kia thì bên đọc chạy khác nhau |

## Dùng

```bash
python -X utf8 -I "<horcrux>/Editor/RunDiff/Tools~/run_diff.py" compare before.json after.json --key case,id --value got.1 --truth truth.1 --by case --noise 0.03
python -X utf8 -I "<horcrux>/Editor/RunDiff/Tools~/run_diff.py" compare before.jsonl after.jsonl --key id --value width --value height
python -X utf8 -I "<horcrux>/Editor/RunDiff/Tools~/run_diff.py" tree before/ after/ --show 10
python -X utf8 -I "<horcrux>/Editor/RunDiff/Tools~/run_diff.py" files data/ before.jsonl --skip cache --skip .git
python -X utf8 -I "<horcrux>/Editor/RunDiff/Tools~/run_diff.py" compare before.jsonl after.jsonl --key path --value sha256 --by kind
python -X utf8 -I "<horcrux>/Editor/RunDiff/Tools~/run_diff.py" records data/a.json data/b.json --rows items --key id --value text
python -X utf8 -I "<horcrux>/Editor/RunDiff/Tools~/run_diff.py" records data/a.json --rows sets.-1.boxes --key "#" --from <commit>~1 --to <commit>
python -X utf8 -I "<horcrux>/Editor/RunDiff/Tools~/run_diff.py" selftest
```

| Tham số | Nghĩa |
|---|---|
| `--key a,b` | các đường cùng nhận ra một hàng. Lấy nội dung của hàng; số thứ tự sinh lúc chạy thì đổi giữa hai lượt |
| `--value <đường>` | giá trị cần so, lặp lại được; `got.1` là phần tử 1 của mảng `got`. Không phải số (chữ, mảng) thì khác là đổi |
| `--truth <đường>` | đáp án trong cùng hàng: thêm sai số trung bình, p90, số lần sai dấu, số hàng gần hơn và xa hơn |
| `--by a,b` | mỗi nhóm một khối dòng; nhóm lấy ở lượt cũ |
| `--rows <đường>` | nơi mảng hàng nằm khi file là một object |
| `--noise <số>` | mức nhiễu của phép đo: đổi không quá mức này đếm riêng, không làm mã thoát thành 1; đáp án không quá mức này thì không xét dấu |
| `files <thư mục> <ra.jsonl>` | mỗi file một hàng `path`, `kind` (đuôi, chữ thường), `bytes`, `sha256`. File ra phải nằm ngoài thư mục đang băm |
| `--skip <đường>` | file hay thư mục không băm, tính từ thư mục gốc, lặp lại được; hai lượt phải cùng `--skip` |
| `records --from`, `--to` | commit của lượt cũ (mặc định `HEAD`), của lượt mới (bỏ trống: file trên đĩa). `--value` in cũ → mới của đường ấy; `--show` cắt số bản ghi in ra, mặc định in hết |
| `--show <n>` | số hàng in ra mỗi loại (`tree`: số nhóm đường mỗi file), đổi nhiều nhất trước; mặc định 10 |

Mã thoát: 0 không gì đổi · 1 có giá trị đổi, mất, có lại, hoặc hàng, file chỉ một lượt có · 2 không so được.

## Đọc kết quả

- **`đáp án tự đổi ở n hàng`**: bước vừa sửa cũng tham gia dựng đáp án, nên hai sai số đo bằng hai thước. Dựng đáp án
  bằng đường không qua bước ấy rồi so lại.
- **`chỉ lượt cũ có` gần bằng số hàng**: khoá mang thứ đổi theo lượt chạy, chọn khoá khác.
- **`tree`, `thêm {}.rows[].size ×12: .a/b-c.rows[3].size: …`**: loại khác, đường đã gộp, số chỗ, rồi chỗ đầu tiên với đường
  thật. Các loại: `mất`, `thêm` khoá · `đổi` giá trị · `thứ tự` (mảng cùng phần tử, đổi chỗ) · `độ dài`.
- **`tree` ra 0 chỗ khác**: làm hỏng thử một giá trị ở bản chép rồi so lại, để biết hai đầu vào không phải cùng một file.
- **`gần hơn` nhiều mà `có lại số` cũng nhiều**: hàng mới có số chưa được chấm ở dòng sai số; xem riêng các hàng ấy.

## Kiểm

Ca bỏ từng bước: `Editor/RunDiff/Tools~/run_diff_cases.json`, đỏ 52/52 (2026-12-27):

```bash
python -X utf8 -I "<horcrux>/Editor/MutateCheck/Tools~/mutate_check.py" run --root "<horcrux>/Editor/RunDiff/Tools~" --cases "<horcrux>/Editor/RunDiff/Tools~/run_diff_cases.json" --workers 5 --show "^FAIL" -- '{python}' -X utf8 -I '{root}/run_diff.py' selftest
```

Trên hai lượt đo thật, 2.524 hàng: số hàng có số, sai số, p90, số lần sai dấu khớp bảng so của chính công cụ đã đo ở 8 trên
9 nhóm; nhóm còn lại lệch một lần sai dấu vì công cụ ấy xét dấu theo luật khác cho nhóm đó.

`tree` trên hai lượt thật của 8 file, 399.249 giá trị: cùng kết quả với script so viết tay; làm hỏng ngẫu nhiên một giá trị
84 lần (đổi, thành `null`, xoá) thì cả 84 lần báo đúng một chỗ khác. 750.000 giá trị mỗi bên mất 3 giây.

`records` trên năm file thật giữa hai commit: 37 bản ghi đổi, 3 thêm, và 57 phần tử đổi của năm mảng không id, khớp hai script
so viết tay của lượt ấy; bốn phiên khác cũng đã tự viết cùng script.

`files` trên một kho thật 10.840 file, 3,4 GB: 2,5 giây, trùng mọi sha và cỡ với script băm viết tay. Hai lượt băm trước và sau
một lần chuyển kho đưa vào `compare`: cùng kết quả với script so viết tay (171 file đổi, 197 file mất, 0 thêm).
