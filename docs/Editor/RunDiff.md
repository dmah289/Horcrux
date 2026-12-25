Code: `Editor/RunDiff/Tools~/run_diff.py`

# RunDiff — hai lượt đo của cùng một tập, khác nhau ở đâu

Sửa code của một phép đo rồi chạy lại: ghép hàng của hai lượt theo khoá, đếm giá trị đổi, đổi dấu, mất, có lại; hàng có
đáp án thì nói lượt nào gần đáp án hơn.

## Ngữ cảnh đã chốt

| Mục | Chốt |
|---|---|
| Người dùng | agent vừa sửa một phép đo, một thuật toán, và còn giữ kết quả của code cũ (`workflow` › tra cứu › Đo trước–sau) |
| Đầu vào | hai file JSON (mảng object, hay object chứa mảng ở `--rows`) hoặc JSONL; khoá nhận ra một hàng; đường của giá trị |
| Ranh giới | chỉ đọc hai file; không chạy phép đo, không biết ý nghĩa của số |
| Chỗ đặt | `Editor/RunDiff/Tools~/`; Python 3.10+, chỉ thư viện chuẩn; không có C# |

**Quyết định trái trực giác**

| Chỗ | Vì |
|---|---|
| Hai hàng cùng khoá mà khác số thì từ chối, thoát 2 | lấy hàng sau đè hàng trước vẫn chạy và báo đổi giả (đo 2026-12: 82 báo đổi giả). Cùng khoá, cùng số thì gộp |
| Không ghép theo thứ tự hàng | lượt mới thêm hay bớt một hàng là mọi hàng sau lệch một bậc |
| Hàng mất số, có lại số đếm riêng, sai số chỉ tính trên hàng cả hai lượt có số | phép đo từ chối ca khó thì sai số trung bình của riêng nó tốt lên mà không đo đúng hơn |
| Đường không hàng nào có thì thoát 2 | gõ sai tên giá trị mà báo "không đổi" thì không ai biết |
| NaN tính là không ra số | mọi phép so với NaN đều sai, để nguyên thì thành "không đổi" |

## Dùng

```bash
python -X utf8 -I "<horcrux>/Editor/RunDiff/Tools~/run_diff.py" compare before.json after.json --key case,id --value got.1 --truth truth.1 --by case --noise 0.03
python -X utf8 -I "<horcrux>/Editor/RunDiff/Tools~/run_diff.py" compare before.jsonl after.jsonl --key id --value width --value height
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
| `--show <n>` | số hàng in ra mỗi loại, đổi nhiều nhất trước; mặc định 10 |

Mã thoát: 0 không gì đổi · 1 có giá trị đổi, mất, có lại, hoặc hàng chỉ một lượt có · 2 không so được.

## Đọc kết quả

- **`đáp án tự đổi ở n hàng`**: bước vừa sửa cũng tham gia dựng đáp án, nên hai sai số đo bằng hai thước. Dựng đáp án
  bằng đường không qua bước ấy rồi so lại.
- **`chỉ lượt cũ có` gần bằng số hàng**: khoá mang thứ đổi theo lượt chạy, chọn khoá khác.
- **`gần hơn` nhiều mà `có lại số` cũng nhiều**: hàng mới có số chưa được chấm ở dòng sai số; xem riêng các hàng ấy.

## Kiểm

Ca bỏ từng bước: `Editor/RunDiff/Tools~/run_diff_cases.json`, đỏ 17/17 (2026-12-25):

```bash
python -X utf8 -I "<horcrux>/Editor/MutateCheck/Tools~/mutate_check.py" run --root "<horcrux>/Editor/RunDiff/Tools~" --cases "<horcrux>/Editor/RunDiff/Tools~/run_diff_cases.json" --workers 5 --show "^FAIL" -- '{python}' -X utf8 -I '{root}/run_diff.py' selftest
```

Trên hai lượt đo thật, 2.524 hàng: số hàng có số, sai số, p90, số lần sai dấu khớp bảng so của chính công cụ đã đo ở 8 trên
9 nhóm; nhóm còn lại lệch một lần sai dấu vì công cụ ấy xét dấu theo luật khác cho nhóm đó.
