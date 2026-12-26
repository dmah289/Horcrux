Code: `Editor/MutateCheck/Tools~/mutate_check.py`

# MutateCheck — chứng minh từng bước của một phép kiểm có thể đỏ

Lượt đối chứng mà `workflow` › tra cứu › Nghiệm thu đòi ("mỗi bước có ít nhất một ca đỏ khi bước đó bị bỏ"): liệt kê các bước
dưới dạng thay thế văn bản, tool chạy lệnh kiểm trên một bản sao mới cho mỗi thay thế và báo ca nào phép kiểm không bắt được.
`revert` tự sinh ca cho phép kiểm đỏ-trước của một đợt sửa: mỗi hàm Python đã đổi so với một commit là một ca trả hàm đó về
bản cũ.

## Ngữ cảnh đã chốt

| Mục | Chốt |
|---|---|
| Người dùng | agent nghiệm thu script, tool hay phép kiểm vừa viết hoặc sửa, trước khi báo xong |
| Đầu vào | một thư mục, danh sách ca JSON (hoặc với `revert`: thư mục trong một repo git và commit giữ bản chưa sửa), lệnh kiểm thoát khác 0 khi lỗi (thường là `selftest` của script) |
| Đầu ra | một dòng mỗi ca `ĐỎ \| <tên> \| <lý do>` hoặc `XANH (ca này không bắt được bước bị bỏ) \| <tên> \| <lý do>`, theo thứ tự ca trong file, rồi `đỏ k/n`, thêm `· <m> ca đỏ vì ném lỗi` khi có (Bẫy). Lý do: dòng cuối stdout của lệnh kiểm, kèm `· stderr: <dòng cuối stderr>` khi stderr có chữ; chỉ có stderr thì là dòng cuối của nó; không in gì thì `mã thoát <n>`; với `--show` là các dòng khớp. Mã thoát `0` mọi ca đỏ · `1` có ca xanh · `2` không chạy được: file ca hỏng hay không đọc được, thiếu lệnh, lệnh không khởi động được, hoặc bản nguyên vẹn đã đỏ |
| Ranh giới | không sửa thư mục được đưa vào: `file` của ca là đường dẫn tương đối nằm trong đó; bản sao tạo ở thư mục tạm hệ thống và xoá cuối lượt; lệnh kiểm nhận `TMP`, `TEMP`, `TMPDIR` là một thư mục trống riêng của ca, xoá khi ca xong, nên bản đột biến chết giữa chừng không để rác lại máy. Có `--sealed` thì lệnh kiểm không gọi được chương trình ngoài thư mục Python, client HTTP đọc biến proxy không ra mạng |
| Chỗ đặt | `Editor/MutateCheck/Tools~/`; Python 3.10+, chỉ thư viện chuẩn; không có C# |

**Cố ý KHÔNG làm**

| Không làm | Vì |
|---|---|
| Tự sinh đột biến (xoá dòng, lật toán tử) | "bước" là đơn vị ý nghĩa do người viết đặt tên; đột biến mù tràn báo cáo bằng biến thể tương đương không ai phán được |
| Nhiều sửa trong một ca | mỗi đối chứng đã viết đều bỏ một bước bằng một thay thế; bước trải trên hai chỗ thì đặt tên bằng `old` lớn hơn |
| `revert` trả mọi hàm đã sửa về cùng một lượt | một lượt đỏ chỉ chứng minh *ít nhất một* bản sửa có ca kiểm (đã đo: trả cả năm hàm đã sửa của một module cùng lúc thì đỏ vì `TypeError` chữ ký; trả từng hàm thì 2 trong 5 bản sửa không ca nào bắt) |
| `revert` cho hằng, lệnh cấp module, hàm lồng | đơn vị là hàm cấp module và method của class cấp module; sửa nằm chỗ khác thì viết ca tay cho `run` |

**Quyết định trái trực giác**

| Chỗ | Vì |
|---|---|
| Bản sao mới cho mỗi ca, không sửa rồi khôi phục | khôi phục file có thể để bộ nhớ đệm bytecode của Python (khoá theo mtime và cỡ) đưa code đã đột biến cho ca sau |
| Quá giờ tính là đỏ, ghi nhãn `quá giờ` | bước bị bỏ đã đổi hành vi quan sát được; nhãn để người đọc phán treo có đúng là cú bắt họ muốn không |
| `--sealed` bịt bằng PATH và proxy, không bằng sandbox mạng | bản đột biến hay bỏ đúng chốt đứng giữa phép kiểm và dịch vụ ngoài: chốt mất thì lệnh kiểm đi tiếp tới lời gọi thật, tốn hạn mức. Lời gọi đó là một CLI trên PATH hay một client HTTP; hai biến môi trường chặn cả hai mà không cần quyền hệ thống. Socket thô và chương trình gọi bằng đường dẫn tuyệt đối vẫn đi qua |
| Lý do đọc stdout và stderr riêng, không lấy dòng cuối của hai luồng nối lại | lệnh kiểm in cùng một cảnh báo ra stderr ở mọi lượt thì dòng cuối nối lại giống nhau ở mọi ca, phải chạy lại từng ca trên bản sao tay mới biết ca đỏ vì đâu (đã đo: bốn ca, bốn lý do trùng nhau). Dòng cuối stderr vẫn in kèm vì traceback không bắt chỉ nằm ở đó |
| Bản nguyên vẹn đỏ thì in output của lệnh kiểm, không chỉ dòng lý do | lệnh kiểm đỏ chập chờn chạy lại thường xanh; chỉ có dòng cuối thì không biết phép nào đã đỏ |
| `--workers` mặc định 1 | lệnh kiểm dùng chung thứ ngoài `{root}` (cổng, khoá, cache ghi ở chỗ cố định) thì chạy cùng lúc cho kết quả sai; người gọi biết lệnh của mình mới bật |
| Chương trình đầu của lệnh cũng tìm theo PATH bịt | Windows tìm chương trình theo PATH của tiến trình cha, không theo môi trường truyền xuống; không tìm lại thì `git …` vẫn chạy dù PATH bịt không có nó |

## Luồng dữ liệu

```
revert: git diff --name-only <base> ─► mỗi file: cây cú pháp hàm cũ ≠ mới ─► ca {old: hàm mới, new: hàm ở base}
cases.json ──► case_errors (sai một chỗ là bỏ cả file, thoát 2)
root ──copy──► bản nguyên vẹn ──chạy lệnh──► đỏ? → thoát 2 "NGUYÊN VẸN ĐÃ ĐỎ" + 40 dòng cuối mỗi luồng của lệnh kiểm
       └─copy mỗi ca──► thay old→new một lần ──chạy lệnh──► dòng ĐỎ | XANH ──► đỏ k/n, thoát 0 | 1
          (--workers n: n ca cùng lúc, mỗi ca một bản sao; in theo thứ tự ca sau khi mọi ca xong)
```

## Dùng

```bash
python -X utf8 -I "<horcrux>/Editor/MutateCheck/Tools~/mutate_check.py" run --root <thư mục> --cases <cases.json> [--only <tên>]... [--timeout 300] [--sealed [--allow git]] [--show <regex>] [--workers <n>] -- <lệnh>...
python -X utf8 -I "<horcrux>/Editor/MutateCheck/Tools~/mutate_check.py" revert --root <thư mục trong repo> [--base HEAD] [--file <f>]... [--only <tên>]... [--emit <cases.json>] [--timeout 300] [--sealed [--allow git]] [--show <regex>] [--workers <n>] -- <lệnh>...
python -X utf8 -I "<horcrux>/Editor/MutateCheck/Tools~/mutate_check.py" selftest
```

| Tham số | Nghĩa |
|---|---|
| `--root` | thư mục được chép cho mỗi lượt chạy; `file` của ca tính từ đó. Chọn thư mục nhỏ nhất lệnh cần: nó được chép một lần mỗi ca |
| `--cases` | `[{"name", "file", "old", "new"}]`, UTF-8 có hoặc không BOM; `file` tương đối, nằm trong `--root`, UTF-8; `old` xuất hiện đúng một lần, `new` khác `old`, tên không trùng. Xuống dòng đọc thành `\n`, nên `old` nhiều dòng khớp cả file CRLF; bản sao đột biến ghi bằng `\n` |
| `--only <tên>` | lặp được: chỉ chạy ca tên này (với `revert`, tên là `<file>:<hàm>` hay `<file>:<Class>.<method>`); tên không có thì thoát 2, không thành `đỏ 0/0` |
| `--base` | `revert`: commit giữ bản chưa sửa, mặc định `HEAD` (sửa chưa commit). Đợt sửa đã commit thì dựng worktree ở commit đó (`git worktree add --detach`) và lấy `<commit>~1` |
| `--file <f>` | `revert`, lặp được: chỉ file này, tính từ `--root`; mỗi file thường có lệnh kiểm riêng |
| `--emit <file>` | `revert`: ghi ca ra JSON cho `run` rồi dừng, để bỏ ca hay sửa tên |
| `--timeout` | giây mỗi lượt, mặc định 300 |
| `--sealed` | lệnh kiểm chạy với PATH chỉ thư mục Python đang chạy tool và `HTTP_PROXY`, `HTTPS_PROXY`, `ALL_PROXY` trỏ `127.0.0.1:9` (bỏ `NO_PROXY`). Dùng khi code được kiểm có đường tới dịch vụ ngoài tính tiền hay tốn hạn mức |
| `--allow <tên>` | chỉ với `--sealed`, lặp được: thêm thư mục của chương trình đó (tìm trên PATH máy) vào PATH bịt, cho lệnh kiểm cần `git` hay công cụ cục bộ; không thấy chương trình thì thoát 2. `git` của Git cho Windows kèm thư mục giữ `sh` của nó (`bash`, `sh`, `git`): `git clone` tự gọi `sh`, thiếu thì git sập `0xC0000005` (3221225477) với stderr trống, còn `git init`, `git worktree add` vẫn chạy (đo 2026-12, git 2.55) |
| `--show <regex>` | cột lý do thành các dòng output khớp regex (tìm trong từng dòng, stdout trước rồi stderr), nối bằng ` ¦ `, tối đa 5 dòng rồi `(+n dòng khớp)`. Đưa mẫu của dòng báo lỗi mà lệnh kiểm in (`^HỎNG`, `^FAIL`) để mỗi ca đỏ nêu đúng phép kiểm đã bắt nó. Ca không dòng nào khớp ghi `không dòng nào khớp --show · <lý do mặc định>`. Regex hỏng thì thoát 2 |
| `--workers <n>` | số ca chạy cùng lúc, mặc định 1; mỗi ca vẫn một bản sao riêng, báo cáo in theo thứ tự ca sau khi mọi ca xong. Nhỏ hơn 1 thì thoát 2. Chỉ bật khi lệnh kiểm chạy song song được với chính nó (Bẫy) |
| lệnh | sau `--`; `{root}` thành bản sao, `{python}` thành Python đang chạy tool; chạy với bản sao là thư mục hiện tại |

### Bộ ca của `Agent/`

Mọi lần sửa phép chấm trong `Agent/Tools~/` (`agent_hooks`, `check_agent`, `context_audit`, `agent_evals`): thêm ca bỏ bước vừa
thêm vào `<script>_cases.json`, chạy từ gốc Horcrux; `--only <tên>` để chỉ chạy ca vừa thêm. `file` của ca tính từ `Agent/`.

```bash
python -X utf8 -I Editor/MutateCheck/Tools~/mutate_check.py run --root Agent --cases Agent/Tools~/<script>_cases.json --workers 4 --show "^SAI|^FAIL|^selftest" -- {python} -X utf8 -I {root}/Tools~/<script>.py selftest
```

`check_agent.py all` in `CA ĐỐI CHỨNG LỆCH` khi `old` của một ca không còn đúng một lần trong code: sửa ca theo code mới, không xoá
ca để hết đỏ.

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
còn hay bản nguyên vẹn đã đỏ (gốc chép thiếu file mới import) đều thoát 2, chỉ đúng chỗ bộ ca đã cũ so với code. Repo có
lệnh soát trước commit thì để nó chạy lại những ca có `file` nằm trong commit, trong một hạn giây; bộ quá hạn thì in tên.
Dặn bằng chữ không giữ được: một ca chuyển xanh đã qua cổng commit và nằm đó 11 ngày (đo 2026-12).

Ví dụ `revert` — đợt sửa chưa commit của một script, rồi một đợt đã commit ở `abc123`:

```bash
python -X utf8 -I "<horcrux>/Editor/MutateCheck/Tools~/mutate_check.py" revert --root Tools~ --file delivery/export.py --sealed --allow git -- {python} -X utf8 -P {root}/delivery/export.py selftest
git worktree add --detach <tạm>/wt abc123
python -X utf8 -I "<horcrux>/Editor/MutateCheck/Tools~/mutate_check.py" revert --root <tạm>/wt/Tools~ --base abc123~1 --file delivery/export.py -- {python} -X utf8 -P {root}/delivery/export.py selftest
```

## Bẫy

| Bẫy | Hệ quả |
|---|---|
| Lệnh import từ đường dẫn tuyệt đối ngoài `{root}` | kiểm bản gốc, không phải bản sao: mọi ca về xanh; với module anh em, dùng đường dẫn tương đối theo script hoặc đặt chúng trong `--root` |
| Bản nguyên vẹn đỏ trên bản sao mà chạy tại chỗ thì xanh | lệnh kiểm dựa vào thứ nằm ngoài `--root` (bản sao giữ tên thư mục được chép, thư mục cha thì không): đưa `--root` lên thư mục cha, hoặc dựng một thư mục tạm chứa đủ thứ lệnh cần rồi trỏ `--root` vào đó. Đỏ chập chờn giữa các lượt là phép kiểm đo thời gian trong lệnh kiểm: chạy lại một worker |
| Coi ca xanh là lỗi của tool | ca xanh là phát hiện: thêm phép kiểm bắt bước bị bỏ, hoặc nói vì sao bước không quan sát được rồi bỏ ca |
| Ca cũ chuyển xanh sau khi thêm một phép kiểm ở cửa chung | phép kiểm mới đã chặn trước, phép kiểm cũ của ca không còn quyết điều gì; selftest vẫn xanh vì nó hỏi thứ xấu có bị chặn không, không hỏi ai chặn. Thêm phép kiểm ở cửa chung thì chạy lại ca của mọi file đứng sau cửa; ca chuyển xanh: xoá phép kiểm cũ, hoặc đổi ca sang đầu vào chỉ nó chặn. Chiều ngược lại không ca nào báo: đầu vào thử của phép kiểm mới cũng bị phép kiểm cũ chặn thì phép kiểm mới chưa được kiểm; thêm phép kiểm thì thêm luôn ca bỏ chính nó (đo 2026-12: hai trần chiều cao 12% và 6%, đầu vào thử của mỗi trần đều bị cả hai chặn) |
| `--allow` một chương trình nằm chung thư mục với dịch vụ ngoài | cả thư mục vào PATH bịt: trên Linux, macOS `git` ở `/usr/bin` cùng gần mọi chương trình, PATH bịt gần như mở; soát thư mục `which <tên>` trước |
| Ca đỏ mang nhãn `ném lỗi` (dòng tổng đếm riêng) | stderr của lệnh kiểm có traceback mà exception không phải `AssertionError`: nó chết giữa chừng, phép kiểm sau chỗ đó không chạy, nên đỏ này chưa cho biết phép kiểm nào bắt bước bị bỏ. Đọc exception: phép kiểm lấy phần tử theo chỉ số (`ran[0]`) thì so lát cắt hay `any(…)`; dữ liệu giả thiếu dáng của thật (repo giả mà `HEAD` chưa có cha) thì sửa cho giống, vì trên dữ liệu thật bước bị bỏ sẽ lọt êm; code thật sự ném khi thiếu bước đó thì để nguyên |
| `revert` đỏ vì `TypeError` ở phần `stderr:` của lý do | hàm đổi chữ ký: bản cũ trả về làm caller mới gãy, đỏ không chứng minh ca kiểm nào bắt bản sửa. Đọc cột lý do của mỗi ca đỏ; ca như vậy viết tay cho `run`, bỏ riêng phần sửa trong thân hàm |
| Mọi ca đỏ cùng một lý do | lý do mặc định là dòng tổng kết của lệnh kiểm, không phải dòng báo lỗi: chạy lại với `--show <mẫu dòng báo lỗi>`. Vẫn trùng thì các ca đỏ vì cùng một phép kiểm: phép kiểm đó canh nhiều bước, hoặc các ca bỏ cùng một bước |
| Ca đỏ ghi `không dòng nào khớp --show` | lệnh kiểm chết trước khi in dòng báo lỗi (traceback, quá giờ ghi `quá giờ <n> s`): đỏ này không chứng minh phép kiểm nào bắt bước bị bỏ, đọc phần lý do mặc định đi kèm |
| `--workers` với lệnh kiểm dùng chung thứ ngoài `{root}` | cổng, khoá, cache ghi ở chỗ cố định: các ca giẫm nhau, đỏ hay xanh sai. Chạy một ca nghi ngờ lại với `--only <tên>` (một worker) để đối chiếu |
| `--workers` lớn hơn số nhân rảnh, hoặc lệnh kiểm tự sinh nhiều tiến trình | mỗi lượt chậm đi, ca sát `--timeout` thành `quá giờ` và tính là đỏ; phép kiểm đo thời gian trong lệnh kiểm đỏ giả. Tăng `--timeout` hoặc giảm worker; bản sao của mọi ca nằm trên đĩa tới cuối lượt |
| `revert` xanh ở hàm chỉ đổi cách viết | đúng: bản cũ cùng hành vi. Nói vì sao trong báo cáo; ca xanh ở hàm có sửa hành vi thì thiếu ca kiểm |
| Bản nguyên vẹn đỏ dưới `--sealed` mà chạy thường thì xanh | lệnh kiểm cần một chương trình ngoài thư mục Python (`FileNotFoundError` ở dòng cuối): thêm `--allow` cho chương trình không tốn gì, không bỏ `--sealed` |

## Nghiệm thu

`selftest` 59 phép kiểm: bản sao mang tên thư mục được chép · bước có phủ thì đỏ · bước không phủ thì xanh, thoát 1 · ca
không thấy đột biến của ca trước · mỗi ca một thư mục tạm riêng, mất cùng lượt chạy · `old`
nhiều dòng khớp file CRLF · treo thì đỏ và có nhãn · thư mục được đưa vào không đổi · mười một kiểu dữ liệu ca hỏng thoát 2
(đường dẫn tuyệt đối và `..`, file không phải UTF-8 trong số đó) · lệnh không khởi động được và bản nguyên vẹn đã đỏ thoát 2, bản sau in cả dòng báo lỗi nằm giữa output ·
qua CLI: file ca có BOM, thiếu lệnh, file ca không đọc được · `--sealed`: một chương trình giả trên PATH máy gọi được khi
không bịt (đối chứng), không gọi được khi bịt, proxy https là cổng chết, `--allow` mở đúng thư mục chương trình và
báo chương trình không có, `--allow git` chạy được `git clone`, lệnh kiểm có trên PATH máy mà ngoài PATH bịt thoát 2, `--allow` thiếu `--sealed` thoát 2 · `revert` trên một repo git tạm: hàm sửa có ca kiểm thì đỏ (kể cả method và decorator thêm
vào), hàm chỉ đổi cách viết thì xanh, chú thích không thành ca, file test và hàm kiểm (`selftest` ở bất kỳ đâu trong tên, `test` ở đầu, `main`) không thành ca, hàm mới vào ghi
chú, `--file` lọc, `--only` chọn đúng ca và báo tên không có, base không có thoát 2 kèm lỗi git · cột lý do: chỉ stdout,
chỉ stderr, cả hai, không in gì; một lệnh kiểm in cùng cảnh báo ra stderr ở mọi lượt vẫn cho mỗi ca một lý do riêng ·
`--show`: dòng khớp ở cả hai luồng, quá 5 dòng thì đếm, không dòng nào khớp thì nói rõ, regex hỏng thoát 2 · nhãn `ném lỗi`:
có ở ca đỏ vì exception, không có ở ca phép kiểm tự báo (cả bằng `assert`) hay ca xanh có in traceback · `--workers`:
hai ca chỉ đỏ khi thật sự chạy cùng lúc (đối chứng: một worker thì cả hai xanh), báo cáo theo thứ tự ca dù ca sau xong
trước, `--workers 0` thoát 2.
Đối chứng: tool chạy trên chính nó với 23 ca, mỗi ca một bước: 23/23 đỏ; tám ca bỏ từng bước của `--sealed`: 8/8 đỏ; mười một
ca bỏ từng bước của `revert` và `--only` (`Tools~/revert_cases.json`): 11/11 đỏ (2026-12-09). Hai mươi ca bỏ từng bước
của cột lý do, output bản nguyên vẹn, `--show`, nhãn `ném lỗi`, `--workers` và `--allow git` (`Tools~/report_cases.json`): 20/20 đỏ, và
`revert_cases.json` chạy lại 11/11 đỏ (2026-12-26). Chạy lại, từ gốc Horcrux (bốn worker: 20 ca hết khoảng 2 phút):

```bash
python -X utf8 -I Editor/MutateCheck/Tools~/mutate_check.py run --root Editor/MutateCheck/Tools~ --cases Editor/MutateCheck/Tools~/report_cases.json --workers 4 --show "^HỎNG" -- {python} -X utf8 -I {root}/mutate_check.py selftest
```
