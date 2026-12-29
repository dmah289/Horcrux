# CompileCheck — một lệnh kiểm sau mỗi task

`verify.sh` chạy các phép kiểm mà mọi task code đều cần, theo thứ tự rẻ tới đắt, và in một dòng kết quả kèm số giây cho mỗi
bước: bản tạm lệch Plan (`plan_drift.py`, chỉ cảnh báo) → Unity recompile trong Editor đang mở (Editor không mở thì build các csproj Unity sinh bằng `dotnet` hoặc MSBuild) →
lời gọi Unity CLI sai tên trong script `Tools~` (`cli_check.py`, chỉ cảnh báo) → test EditMode **bị chạm bởi file đổi từ lượt test trước** (`affected_tests.py`; `--all-tests` thì cả assembly). Mã thoát 1 khi một bước hỏng, nên
dùng được làm điều kiện commit.

## Ngữ cảnh đã chốt

| Mục | Chốt |
|---|---|
| Người dùng | agent sau mỗi task sửa code, trước khi báo xong hay commit; quy trình ở `Agent/Skills/compile-check/SKILL.md` |
| Đầu vào | csproj ở gốc project do Unity sinh (gitignore) · Editor đang mở project (`unity status` ra `ready`) · tên assembly test EditMode |
| Ranh giới | tool chỉ **chạy và tóm tắt**; sửa lỗi là việc đọc code sau đó. Không chạy PlayMode: PlayMode cần Play và chiếm Editor, developer chạy trong Test Runner |
| Chỗ đặt | `Editor/CompileCheck/Tools~/verify.sh`: thư mục đuôi `~` Unity không import. Không có C# |
| Công cụ anh em | `affected_tests.py` — chọn test bị chạm, verify.sh gọi (mục Chọn test) · `run_editmode.py` — gửi lượt test, canh tiến độ, huỷ lượt treo, chỉ nhận kết quả đủ, verify.sh gọi (mục Chạy test) · `plan_check.py` — kiểm code của Plan trước khi giao (mục cùng tên) · `define_check.py` — biên dịch khối bọc define nền tảng không thuộc target đang mở (mục cùng tên) · `plan_drift.py` — bản tạm đổi mà Plan không đổi, verify.sh gọi đầu mỗi lượt (mục cùng tên) · `cli_check.py` — script `Tools~` gọi lệnh, cờ Unity CLI không còn có, verify.sh gọi sau recompile (mục cùng tên) · `find_builder.py` — chọn builder C# dùng chung cho `verify.sh` và `plan_check.py` · `run_bash.py` — tìm và gọi Git Bash khi shell là PowerShell không có `bash` trên PATH |

**Cố ý KHÔNG làm**

| Không làm | Vì |
|---|---|
| Chạy Unity batchmode khi Editor đóng | Editor đang mở giữ khoá project; batchmode mất 1–2 phút khởi động cho mỗi lần kiểm, recompile trong Editor mất vài giây |
| Tự tìm csproj và assembly test | mỗi dự án một bộ tên; đoán sai thì kiểm thiếu mà vẫn báo OK |
| Vá đường dẫn csproj sau khi `git mv` | Editor đang mở tự sinh lại csproj; lỗi "file not found" của builder sau khi dời file là lỗi tạm, bước recompile mới là sự thật |
| Chọn test bằng graph dựng sẵn (graphify) | graph cũ đi sau mỗi lần sửa, cập nhật mất ~23 s; graph gắn partial class về một file nên đổi file partial kia ra 0 test (đo: đổi một partial của lớp config, test đọc chính lớp đó không được chọn) |
| Chạy nhiều lớp trong một lượt `test run` | bộ lọc `testName` của Unity CLI nhận một chuỗi con; mỗi lớp một lượt |

**Quyết định trái trực giác**

| Chỗ | Vì |
|---|---|
| Editor mở thì bỏ build csproj ở đường xanh, chỉ build khi recompile LỖI (`--build` ép build) | recompile đã chứng minh biên dịch; build lặp lại việc đó tốn 20–40 s trong mỗi lượt verify 50–130 s (đo 2026-11 trên 12 phiên). Builder vẫn đáng ở đường lỗi: báo đủ mọi lỗi của một assembly trong một lần, Unity dừng ở assembly đầu tiên hỏng |
| Đọc JSON của Unity CLI bằng `raw_decode`, không `json.load` | CLI in thêm một dòng hint của plugin sau JSON; `json.load` ném "Extra data" |
| Lỗi build lọc bằng `sort -u` | MSBuild in mỗi lỗi hai lần (một của compiler, một của tổng kết) |
| Gọi thẳng `script recompile` (không gọi `AssetDatabase.Refresh` qua `script eval` trước đó) | `RecompileCommand.Recompile` của `com.unity.pipeline` tự gọi `AssetDatabase.Refresh()` và ghi `Temp/pipeline_recompile_status.json` trước khi domain reload cắt kết nối; gọi `Refresh()` đồng bộ trong `script eval` làm domain reload huỷ chính request eval đang mở, treo hết `--timeout 300` (5 phút) và khiến `script recompile` sau đó trả `up_to_date`, bỏ sót exception lúc nạp lại domain. Khi truyền `--build`, build csproj chạy *sau* `script recompile` để csproj đã được Editor sinh lại |
| Editor đang bận (import sau pull) thì chờ tới `--ready-wait`, không báo `FAIL unity` | import vài chục file mất vài phút, lệnh gửi lúc đó timeout; không Editor nào mở project thì không chờ |
| `unity status` trống mà có cửa sổ `Opening project...`, hay tiêu đề chứa `(busy for 27s)`, `(busy for 02:09)`, thì cũng chờ tới `--ready-wait` | Editor đang nạp project, hay luồng chính tự bận (gặp ngay sau merge mang file C# về), thì status trống y như không có Editor nhưng tự xong; hộp thoại chờ bấm không có hậu tố đó và không tự xong nên báo ngay. Không thấy cửa sổ bận thì hỏi lại status một lần trước khi kết luận: Editor có thể vừa hết bận giữa hai lần hỏi (2026-12) |
| Ghi tên test fail vào `Library/HorcruxVerify/<assembly>.fail`; fail mới ghi `+tên<tab>lượt` và giữ nhãn `(mới, sau lượt <giờ> @<commit>)` tới khi pass; lượt ghi kèm là lượt cuối chưa thấy nó fail | fail có sẵn trước task chỉ phân biệt được với fail task gây ra bằng tên, không bằng số; ghi đè thẳng thì lượt chạy lại thứ hai coi fail mới là có sẵn. `Library` không vào git, mỗi máy một mốc; xoá file để đặt lại mốc |
| Ghi tên mọi test từng chạy vào `<assembly>.seen`; test fail chưa từng chạy mà tên hàm có ở HEAD (`git grep --recurse-submodules`) mang nhãn `(chưa có mốc)`, không chặn | tool chỉ chạy lớp bị chạm nên test có sẵn hay chạy lần đầu: dữ liệu commit trước đó làm nó đỏ thì nhãn `(mới)` chặn hook tới khi developer sửa dữ liệu. Test task vừa viết không có ở HEAD nên vẫn là `(mới)`, kể cả `TestCase` thêm vào hàm cũ: file chứa lớp test đang khác HEAD thì không tính là có ở HEAD; test từng chạy qua rồi fail là `(mới)`. Giá: task làm đỏ một test có sẵn chưa từng chạy trên máy này cũng ra `(chưa có mốc)` — đọc message trước khi báo |
| Ghi `Library/HorcruxVerify/last-ok` khi OK, hoặc khi chỉ còn fail có sẵn (dòng cuối `verify: OK (n fail có sẵn: <assembly>; 0 fail mới)`, mã 0); mọi lượt chạy tới cuối, kể cả FAIL, ghi `last-run` | hook Stop của Agent (`Agent/Tools~/agent_hooks.py`) so mtime file `.cs` agent sửa với mốc mới hơn trong hai mốc để chặn báo xong khi **chưa chạy** kiểm. Lượt FAIL đã cho agent kết quả để báo; chỉ tính lượt xanh thì fail ngoài task (dữ liệu asset) làm hook ép chạy lại mọi lượt dừng (đo 2026-11: 35 lần chặn trong 6 phiên). Hook chỉ tính file Unity compile: dưới `Assets/`, `Packages/`, ngoài thư mục đuôi `~`. Script probe trong `docs/` không vào assembly nào, verify không kiểm được; chạy nó bằng `playrun.sh` |
| Lúc chạy ghi `Library/HorcruxVerify/running` (`<pid Windows> <giờ bắt đầu>`), xoá khi thoát kể cả FAIL hay bị ngắt | verify chạy nền mà agent dừng lượt để chờ thì hook Stop từng chặn vì chưa có mốc, ép agent trả lời giữa lúc chờ. Hook để qua khi tiến trình trong dấu còn sống và bắt đầu sau mọi file `.cs` bị nhắc; file sửa sau giờ bắt đầu vẫn bị chặn, kèm câu "đang chạy nền nhưng … không phủ". Bị giết kiểu `taskkill /F` thì dấu còn lại nhưng pid chết, hook bỏ qua dấu |
| Đợi `unity status` ra `ready` (tối đa 60 s) giữa recompile và test | recompile xong còn domain reload, Pipeline ngắt vài giây; `test run` gửi lúc đó trả `EDITOR_NOT_RUNNING` |
| Đọc exception mới trong console sau domain reload, chỉ in, không tính FAIL | `OnEnable` của cửa sổ đang mở và `InitializeOnLoad` chạy lúc reload: ném ở đó thì biên dịch và test vẫn xanh. Không tính FAIL vì console là chung, có cả lỗi của tool khác |
| Lượt mất hay thiếu kết quả thì chờ Editor về `ready` rồi gửi lại đúng một lần | domain reload vì file đổi giữa lượt, kết nối rớt: lượt sau thường đủ. Hai lượt liền vẫn thiếu thì báo CHƯA kiểm; chỉ khi không về `ready` mới báo Editor mất |

## Luồng dữ liệu

```
--project   ──► unity status: ready | bận, hoặc trống mà cửa sổ tự bận → chờ tới --ready-wait | không Editor ──► (ready) chụp tested-at.next + cursor console
--csproj a,b ──► (không Editor) chọn builder (MSBUILD › dotnet › MSBuild Rider/VS) ──► build -v q -clp:ErrorsOnly
(ready?)    ──► script recompile (tự AssetDatabase.Refresh + sinh lại csproj) ──► poll recompile_status tới completed|up_to_date ──► errors[] (--build hoặc recompile LỖI → build csproj)
(completed)  ──► chờ ready ──► console get --since <cursor đầu lượt> ──► in exception mới (không đổi mã thoát)
(ready lại)  ──► cli_check.py (lượt thường truyền --if-changed tested-at; --all-tests luôn chạy): lời gọi Unity CLI trong Tools~ ↔ danh mục lệnh của Editor ──► in lời gọi sai tên (không đổi mã thoát)
--tests X,Y ──► affected_tests.py: file đổi từ tested-at → lớp test bị chạm theo assembly (0 lớp → bỏ bước test)
                ──► mỗi lớp (≤ min(6, max(2, tổng_lớp // 4))) một test run --filter_type testName | vượt trần, --all-tests → --filter_type assembly
                ──► run_editmode.py: chờ Editor hết lượt khác → gửi không chờ → hỏi kết quả, canh tiến độ tới hết --timeout
                ──► (mất, thiếu kết quả? Editor ready → gửi lại một lần | mất Editor → FAIL unity)
                ──► gộp Results ──► so tên với Library/HorcruxVerify/X.fail trong phạm vi lớp vừa chạy, ghi lượt này
                ──► không fail mới → tested-at.next (chụp trước Refresh) thành tested-at ──► "verify: OK (n s)" | còn fail từ lượt trước: "verify: OK (m fail có sẵn …)", mã 0
                ──► fail mới, hay bước khác hỏng ──► "verify: FAIL build recompile tests"
```

## Chọn test — `affected_tests.py`

```
tested-at (HEAD mỗi repo + hash từng file khác HEAD, ở lượt test trước) ──► file có nội dung khác mốc, mọi repo
  .asmdef .asmref csc.rsp manifest ProjectSettings ──► cả assembly
  .cs        ──► tên type ngoài cùng + extension method (bản hiện tại và bản ở mốc) + lớp cha, interface của project
  asset YAML ──► .cs của object có dòng đổi (m_Script guid) ; test nhắc tên file asset
  ──► file nhắc tên đó, thấy được assembly và namespace ──► lặp tới khi hết ──► lớp test trong tập + lớp mang fail mới "+"
```

**Quyết định trái trực giác**

| Chỗ | Vì |
|---|---|
| Dò theo tên trên code hiện tại, không parse C# | 0,8 s cho ~1700 file, không cần graph hay Roslyn; thừa test thì chỉ tốn giây, thiếu test mới là hỏng — thứ dò tên bắt thừa |
| Chỉ lan theo **type ngoài cùng** của file | type lồng gọi qua tên type ngoài; lan theo type lồng thì lớp `Init` lồng trong mọi Initializer kéo cả project (đo: một file lá chạm 212 file thay vì 32) |
| Extension method chỉ lan sang file nhắc **type nhận** (`this R`) khi R là type của project | tên extension hay chung chung; giá trị kiểu R có được là nhờ một type đã trong tập |
| Lớp cha, interface chỉ lan từ **file đổi**, không lan tiếp | nơi gọi qua interface (DI, kéo thả) không nhắc lớp con; lan ở mọi tầng thì base chung của project kéo cả project (327 file thay vì 32) |
| Cùng assembly hoặc reference trực tiếp, rồi namespace (cùng, lồng, `using`, ghi đầy đủ) | tên trùng ở assembly không tham chiếu được (Horcrux không thấy dự án) hay namespace không mở được thì không phải phụ thuộc |
| Lớp mang fail mới (`+` trong `.fail`) luôn chạy lại | code trả về đúng bản mốc thì diff rỗng mà nhãn fail mới treo mãi |
| Vượt trần `min(6, max(2, tổng_lớp // 4))` lớp trong một assembly thì chạy cả assembly | mỗi lượt `test run` tốn ~6 s dựng danh sách test: assembly nhỏ giữ trần 2 lớp (496 test chạy cả 23 s = ba lượt một lớp), assembly lớn (≥ 24 lớp fixture) cho chạy riêng tới 6 lớp để khỏi nạp cả trăm lớp khi chỉ chạm 3–6 lớp |
| Assembly test EditMode bị chạm mà `--tests` thiếu thì tự thêm | danh sách tay hay thiếu assembly tool, test thiết kế; bỏ sót là bỏ test đang đỏ |
| Mốc ghi **nội dung đã test**, kể cả phần chưa commit: dòng `<repo><tab><commit>`, rồi `<repo><tab><hash hoặc -><tab><file>` cho từng file khác commit (`-` là đã xoá) | verify chạy trước commit nên phần vừa test luôn chưa commit. Mốc chỉ ghi commit thì commit xong, mọi file đã test lại bị coi là đổi: một task chạm vài file phải chạy cả ba assembly (đo 2026-12: 39 file thay vì 4) |
| Chụp mốc trước `AssetDatabase.Refresh`, đặt vào chỗ sau khi test xong | file sửa trong lúc test chưa chắc đã vào lượt test; chụp sau thì nó bị coi là đã test |
| Mốc `tested-at` chỉ dời khi lượt test không có fail mới | fail mới chưa sửa thì lượt sau vẫn xét lại đủ file từ mốc cũ |
| Chưa có mốc thì chạy cả assembly | lượt đầu trên máy, hoặc commit mốc đã mất sau rebase |

**Chỗ dò tên không thấy** — chạy `--all-tests` khi đụng: gọi qua reflection, chuỗi tên type, `SerializeReference` theo chuỗi ·
test duyệt mọi asset của một loại mà không nhắc tên file · đổi hành vi của type được dùng qua interface ở tầng thứ hai trở đi.
Trước merge, release thì luôn `--all-tests`.

## Chạy test — `run_editmode.py`

```
test_state.cs: còn lượt nào đang chạy? ──► chờ hết (tối đa --timeout) ──► test run --async_tests true (trả về ngay)
  ──► mỗi 2 s: test status ──► completed → đủ test? → --out | error, cancelled, không có lượt nào → mã 3
  ──► mỗi 10 s: test_state.cs → "<lượt đang chạy> <test đã xong>"
        số test tăng, hoặc Editor im lặng → chờ tiếp tới --timeout
        số test đứng yên --stall giây     → test_cancel.cs, chờ Editor xác nhận, test cancel → mã 3
        không còn lượt nào mà vẫn không có kết quả → mã 3
```

Mã thoát: 0 đủ kết quả · 1 hỏng, chạy lại ngay cũng vậy · 3 lượt mất hay thiếu kết quả, verify.sh gửi lại một lần.

| Chỗ | Vì |
|---|---|
| Gửi không chờ (`--async_tests`), không để `test run` đứng chờ | Editor chạy lệnh CLI lần lượt sau một khoá, kể cả lệnh không cần luồng chính. `test run` đứng chờ giữ khoá tới hết lượt: mọi lệnh hỏi tiến độ và lệnh huỷ xếp hàng, hết hạn sau 10 s (đo 2026-12, `com.unity.pipeline` 0.9.0-exp.1) |
| Canh số test đã xong, không canh thời gian | lượt chậm và lượt treo giống nhau ở đồng hồ. Cả assembly chạy 22 s lúc máy rảnh, hơn 150 s lúc máy bận; lượt treo thật từng đứng đủ 600 s (đo 2026-11) |
| Huỷ bằng `TestRunnerApi.CancelTestRun` (`test_cancel.cs`), rồi mới `test cancel` | hạn giờ của `test run` và lệnh `test cancel` chỉ bỏ nơi nhận kết quả, lượt trong Editor vẫn chạy. `test cancel` vẫn cần để dọn file trạng thái, không thì `test status` trả `running` mãi |
| Không gửi khi còn lượt đang chạy | hai lượt chen nhau; nơi nhận của lượt sau nhận phần đuôi của lượt trước rồi báo xong |
| Số kết quả ít hơn `summary.total` thì bỏ cả lượt | lượt chen nhau trả `success` với một phần kết quả: 92 trên 430 test, in ra `92/92 pass` |
| Editor im lặng không phải treo | một test dài giữ luồng chính, lệnh hỏi hết hạn. Quá `--stall` thì in một dòng nhắc nhìn hộp thoại rồi chờ tiếp tới `--timeout` |

`test_state.cs`, `test_cancel.cs` đọc `TestJobDataHolder` của Test Framework 1.6.0 bằng reflection. Bản khác đổi tên thì
`test_state.cs` báo lỗi, tool coi là không biết: không kết luận treo, chỉ còn canh `--timeout`. Hai file đó
chạy bằng `script eval --file`; `com.unity.pipeline` trước 1.0 thì tool lùi về `script eval_file`. Unity CLI kiểu mới
(`--filter-type`, mỗi test một dòng) chạy ở kiểu đứng chờ: không canh được tiến độ, không biết kết quả thiếu; chưa thử kiểu
không chờ (`--async-tests`) trên bản đó.

## Lệnh

```bash
bash "<horcrux>/Editor/CompileCheck/Tools~/verify.sh" --csproj <A.csproj,B.csproj> --tests <TestAsm1,TestAsm2> [--all-tests] [--project <path>] [--no-unity] [--no-tests] [--timeout 600] [--stall 60] [--ready-wait 600]
# Trên Windows PowerShell không có `bash` trên PATH (chạy ngoài sandbox trên harness có sandbox Windows vì MSYS2 và Unity Pipeline bị chặn):
python -X utf8 -I "<horcrux>/Editor/CompileCheck/Tools~/run_bash.py" "<horcrux>/Editor/CompileCheck/Tools~/verify.sh" --csproj <A.csproj,B.csproj> --tests <TestAsm1,TestAsm2>
```

| Cờ | Nghĩa |
|---|---|
| `--csproj` | danh sách csproj cách nhau dấu phẩy, đường dẫn tính từ `--project`; build khi không có Editor, hoặc khi recompile LỖI để in đủ lỗi; bỏ trống thì không build |
| `--build` | build csproj cả khi Editor mở và recompile xanh |
| `--tests` | assembly test EditMode (tên trong `.asmdef`); chạy lớp bị chạm, cộng assembly test bị chạm mà danh sách thiếu; bỏ trống thì bỏ bước test |
| `--all-tests` | chạy cả các assembly trong `--tests`, không chọn: trước merge, release, hoặc khi đụng chỗ dò tên không thấy |
| `--project` | gốc project Unity; mặc định thư mục hiện tại |
| `--no-unity` | chỉ build csproj, cho máy không mở Editor |
| `--no-tests` | dừng sau recompile |
| `--timeout` | giây chờ mỗi lượt test, và chờ lượt test của phiên khác trước đó; hết hạn thì huỷ lượt trong Editor và báo hỏng; mặc định 600 |
| `--stall` | giây số test đã xong đứng yên trong khi Editor vẫn trả lời thì coi là treo: huỷ, gửi lại một lần; mặc định 60. Tăng khi có test một mình chạy lâu hơn mà vẫn nhả luồng chính (`[UnityTest]`) |
| `--ready-wait` | giây chờ Editor đang bận về `ready` trước bước Unity; mặc định 600 |
| `--print-builder` | in builder sẽ dùng (`dotnet` hoặc đường dẫn Windows của `MSBuild.exe`) rồi thoát, không kiểm gì; không có builder thì mã 1. `plan_check.py` gọi cờ này |
| `--selftest` | chạy phần chờ Editor và câu báo không ready trên trạng thái, danh sách cửa sổ giả; không chạm Editor, không ghi mốc; mã 1 khi một ca sai |
| `UNITY_CLI` | biến môi trường ép đường dẫn `unity.exe`; mặc định `unity` trên PATH |
| `MSBUILD` | biến môi trường ép đường dẫn `MSBuild.exe`; không đặt thì dùng `dotnet` trên PATH, thiếu nữa thì MSBuild mới nhất của Rider hay Visual Studio trong `Program Files` ổ c–h |

Tên csproj và assembly test của dự án ghi trong file hướng dẫn agent của dự án (`AGENTS.md`, được `CLAUDE.md` nhập), để Plan và task chỉ chép một
dòng; chưa có thì lấy từ `.asmdef` trong `Assets/` và csproj cùng tên ở gốc. Task chạm Horcrux thêm
`com.horcrux.runtime.csproj,com.horcrux.editor.csproj` và `Horcrux.EditModeTests`. Hạn giờ của lệnh gọi phải dài hơn
`--timeout`; ngắn hơn thì chạy nền.

Thời gian (đo 2026-11): Refresh 3 s · recompile 1–20 s · chọn test 1–3 s · mỗi lượt `test run` ~6 s cộng thời gian test ·
build (chỉ khi không Editor hay recompile LỖI) 3 s mỗi csproj khi đã build trước đó, 25–30 s lần đầu.

## Đọc kết quả

| Thấy gì | Nghĩa là | Soi tiếp ở đâu |
|---|---|---|
| `build X: không có file` | Unity chưa sinh csproj cho assembly đó | mở Editor, Edit > Preferences > External Tools > Regenerate project files |
| `build: không có dotnet …` | máy không có builder nào tool tìm được | đặt `MSBUILD=<đường dẫn MSBuild.exe>` rồi chạy lại |
| `build X: LỖI` kèm `CS2001` | csproj trỏ file đã dời | lỗi tạm sau `git mv`; chờ Editor sinh lại rồi chạy lại, bước recompile quyết |
| `build X: LỖI` kèm `CS2001` cho cả một thư mục không còn trên đĩa, chạy lại vẫn vậy | csproj cũ: asmdef đã xoá hay đổi tên, Unity không xoá csproj của nó ở gốc | không có `.asmdef` nào tên X thì bỏ X khỏi `--csproj`; lấy tên từ `.asmdef`, không từ danh sách csproj ở gốc |
| `build X: LỖI (mã thoát n, …)` | builder hỏng mà không in lỗi biên dịch | đọc 20 dòng output in kèm |
| `build X: ok` nhưng `recompile: LỖI` | assembly không có trong `--csproj` (asmdef mới, test) hoặc define khác | đọc `errors` in ra; csproj thiếu assembly mới thì thêm tên vào `--csproj` |
| `recompile: không xong sau 180 s` | Editor treo ở dialog, hoặc đang import | nhìn Editor; Unity bận import asset nặng thì chạy lại |
| `console: n exception lúc nạp lại domain` | code chạy lúc reload ném lỗi; mỗi dòng kèm khung trên cùng của stack trace. Chỉ thấy lỗi của cửa sổ **đang mở** lúc đó | file vừa sửa thì sửa tiếp; hay gặp: field private của `EditorWindow` sống qua reload còn element thì không |
| `tests X: Editor đang chạy một lượt test khác, chờ tối đa n s` | phiên khác đang test, hoặc lượt trước mất kết nối mà vẫn chạy; `rảnh sau n s` là đã gửi được | hết hạn thì in `CHƯA chạy test`: hỏi phiên kia, hoặc nhìn Test Runner |
| `tests X: Editor không trả lời …` | lệnh khác đang chạy, một test dài, hoặc hộp thoại chờ bấm (scene chưa lưu thì Test Runner hỏi lưu) | nhìn Editor; tool vẫn chờ tới `--timeout` |
| `tests X: lượt treo, đứng ở n test đã xong suốt m s; đã huỷ` | Editor trả lời mà không test nào xong thêm; lượt đã dừng thật, tool gửi lại một lần | gặp lại ở cùng số test: test kế tiếp trong assembly là chỗ kẹt |
| `tests X: chưa xong sau n s, đã huỷ lượt` | hết `--timeout` mà test vẫn đang tiến, hoặc hộp thoại giữ Editor suốt lượt | dòng `cửa sổ` in kèm có hộp thoại thì bấm; không có thì tăng `--timeout` |
| `… Editor không nhận lệnh huỷ`, `Editor không xác nhận đã huỷ lượt` | lượt cũ còn trong Editor, gửi thêm là chen nhau; lượt chỉ chậm thì vẫn tự chạy tới hết | hỏi `test status` trước: `completed` và số kết quả bằng `summary.total` là lượt đã xong muộn, kết quả đọc được, chạy lại với `--timeout` dài hơn để có mốc OK (đo 2026-12: hạn 600 s, lượt xong ở 693 s, đủ 437 kết quả). Vẫn `running` mà số test đứng yên thì khởi động lại Editor rồi chạy lại |
| `tests X: lượt test mất kết quả sau n s (…)`, `lượt test dừng giữa chừng, không có kết quả` | domain reload hay kết nối rớt cắt lượt; trong ngoặc là câu trả lời thô của CLI | `gửi lại lượt test` in ngay sau; kết quả sau dòng đó là của lượt gửi lại |
| `tests X: Editor báo xong n test mà chỉ trả kết quả của m, bỏ lượt này` | hai lượt test chen nhau, thường do người khác bấm chạy test giữa lượt | tool gửi lại một lần |
| `tests X: hai lượt liền không có kết quả đủ, CHƯA kiểm` | hai lần liền rơi vào các dòng trên | đọc lý do hai lượt ở trên; đây là chưa kiểm, không phải test đỏ |
| `tests X: 0 test chạy` | ai đó bấm Play giữa lượt test (Console: `This cannot be used during play mode`), hoặc assembly không có test; mốc fail giữ nguyên | dừng Play, chờ người đang chơi xong rồi chạy lại |
| `tests X: Editor ngắt giữa lượt test (…) và không về ready` | Editor đóng, crash, hoặc kẹt quá `--ready-wait` lúc test chạy | mở lại Editor rồi chạy lại; `verify: FAIL unity`, không phải lỗi test |
| `tests X: n/m pass, k fail` | tên test fail và dòng đầu message in ngay dưới; `(mới, sau lượt <giờ> @<commit>)` là fail xuất hiện sau lượt đó và chưa pass lại, có thể từ task trước, `(chưa có mốc)` là test có sẵn lần đầu chạy đã fail, `hết fail` là fail lượt trước đã qua | mở test `(mới…)` trước: commit trong nhãn cũ hơn đầu task thì tìm nguyên nhân bằng `git log <commit>..` trên file test đọc, trước khi ngờ phần mình sửa; `(chưa có mốc)` thì tìm commit đặt dữ liệu rồi báo developer; dòng `so với lượt <giờ> @<commit>` cho biết mốc — mốc không ở bản trước task thì chạy một lần trên bản đó |
| `… — n lớp bị chạm (s)` sau dòng pass | chỉ chạy các lớp đó; so fail chỉ trong các lớp đó | dòng `tests: n file đổi từ mốc, m file code bị chạm` ngay trên cho biết phạm vi |
| `lớp không trả kết quả nào: X` dưới dòng pass | lớp X được chọn mà không test nào của nó có trong kết quả | X là lớp helper ngoài cùng trong file test (không có `[Test]`) thì bỏ qua; X có test thì lượt chạy của nó đã mất: chạy lại với `--all-tests` và báo lỗi tool |
| `tests: không test nào bị chạm, bỏ bước test` | file đổi không chạm lớp test nào (chữ, prefab không có script được test, tài liệu) | nghi sót thì chạy lại với `--all-tests` |
| `tests: không lớp nào bị chạm, bỏ qua: X` | assembly khác có lớp bị chạm, X trong `--tests` thì không: X **chưa chạy** test nào lượt này | file vừa sửa thuộc hệ mà X kiểm (cửa sổ Editor chỉ gọi lõi đã test, chỗ dò tên không thấy) thì chạy riêng lớp của hệ đó hoặc `--all-tests` |
| `tests: không có --tests, CHƯA chạy test nào` | lệnh gọi thiếu `--tests`; `verify: OK` của lượt này chỉ nói biên dịch sạch | chạy lại bằng lệnh verify đầy đủ của dự án |
| `tests: tự thêm assembly test bị chạm: X` | X có lớp bị chạm mà `--tests` thiếu | thêm X vào lệnh của dự án |
| `tests: đổi cấu hình biên dịch (<file> chưa commit · <file> từ mốc <ngày> @<commit>, n commit) → chạy cả assembly` | file asmdef, manifest, `ProjectSettings` khác mốc. *chưa commit*: cây làm việc (task, Editor ghi define) · *từ mốc*: commit vào từ lượt test trước, kể cả của người khác; mốc cũ nhiều ngày thì lượt này chạy mọi assembly, có thể vài phút | báo developer ngay phạm vi và lý do; `git status` sạch không có nghĩa file không đổi, tool so với mốc chứ không với HEAD |
| `tests: chưa có mốc lượt test trước → chạy cả assembly` | lượt đầu trên máy, hoặc `Library/HorcruxVerify/tested-at` đã xoá, hoặc commit mốc mất sau rebase | bình thường; lượt sau chỉ chạy lớp bị chạm |
| `unity: Editor đang <state>, chờ ready` rồi `vẫn <state> sau n s` | Editor kẹt ở hộp thoại, hoặc import lâu hơn `--ready-wait` | nhìn Editor; import nặng thì tăng `--ready-wait`; dòng `cửa sổ: <tiêu đề>` in kèm liệt kê cửa sổ đang hiện của Editor |
| `unity: Editor chưa mở project` | không Editor nào mở project này | mở Editor, hoặc `--no-unity` (không Refresh được nên csproj có thể cũ) |
| `plan_drift: Plans/<Plan> — bản tạm đổi, Plan không đổi: <file>` và dòng cuối `… · cảnh báo: n Plan lệch bản tạm` | file mà dòng `Bản tạm:` của Plan nêu đã khác HEAD, Plan thì không; mã thoát verify không đổi | mục `plan_drift.py` |
| `cli_check: <script>:<dòng>: không có lệnh …`, `… không có cờ …` và dòng cuối `… · cảnh báo: n lời gọi Unity CLI sai tên` | script `Tools~` gọi lệnh, cờ mà CLI hay gói điều khiển Editor đang cài không có; mã thoát verify không đổi | mục `cli_check.py` |
| `unity: Editor không trả lời, đang tự bận (<tiêu đề>), chờ ready` rồi `vẫn tự bận sau n s (<tiêu đề>)` | Editor đang nạp project (`Opening project...`) hay luồng chính bận (`Running managed callbacks (busy for 02:09)...`) lâu hơn `--ready-wait`; không có gì để bấm | chờ xong rồi chạy lại, hoặc tăng `--ready-wait`; dòng `build … LỖI` thiếu type của file vừa merge về in kèm lượt đó là lỗi tạm |
| `unity: Editor đang mở project nhưng không trả lời CLI` kèm dòng `cửa sổ: <tiêu đề>` | có `Unity.exe` mở project nhưng `unity status` trả trống: luồng chính đang kẹt ở hộp thoại modal (vd "Missing Signature" sau khi thêm package `.tgz` không ký) | dòng `cửa sổ` không phải cửa sổ chính là hộp thoại đang chờ; developer bấm rồi chạy lại, không sửa `manifest.json` để né hộp thoại bảo mật. Danh sách lấy bằng `editor_windows.ps1` (cần PowerShell; không có thì chỉ báo `chưa mở`) |

## Đã sai một lần

- Máy không có `dotnet`: lệnh build chỉ in "command not found", bước lọc dòng `error CS` không thấy gì nên báo `build: ok` trên code
  đang lỗi. Bài học: chọn builder trước, không có thì FAIL; mã thoát khác 0 cũng là LỖI, không chỉ dòng `error CS`.
- Glob `/?/Program Files` trong Git Bash không khớp ổ đĩa nào (`/` không liệt kê ổ): tìm MSBuild phải duyệt từng chữ ổ.
- Vá csproj bằng tay sau `git mv` rồi kết luận lỗi đường dẫn là lỗi thật: Editor đang mở sinh lại csproj, bản vá bị ghi đè hoặc thừa.
- Chạy batchmode `-runTests` khi Editor đang mở project: khoá `Temp/UnityLockfile`, lệnh treo tới timeout không một dòng lỗi.
- `test run` trả "socket hang up" bị báo `không đọc được kết quả` như test hỏng; lần chạy lại treo không một dòng vì lệnh gọi pipe qua `tail`. Bài học: lỗi kết nối hỏi lại trạng thái Editor; người gọi đọc output thẳng.
- Unity CLI bản mới đổi câu quá hạn từ `timed out` sang `did not complete within`: nhánh so chữ không vào, lượt quá hạn báo như
  test hỏng. Bài học: đọc `status` và mã lỗi. Chỗ còn so chữ là `no parameter --filter_type`: nâng CLI thì soát nó.
- Lượt test quá 150 s bị coi là treo rồi gửi lại: hạn giờ không dừng lượt trong Editor, hai lượt chen nhau, lượt sau báo
  `92/92 pass` trong khi Editor chạy 430 test. Bài học: chỉ gửi khi Editor đã rảnh, huỷ bằng lệnh dừng thật, so số kết quả
  với tổng.
- Phép canh treo hỏi tiến độ trong lúc `test run` đứng chờ: selftest xanh vì Editor giả trả lời ngay, còn trên Editor thật
  mọi câu hỏi hết hạn, phép canh chưa bao giờ có tác dụng. Bài học: Editor giả giữ hàng lệnh như Editor thật; phép canh
  mới phải thấy nó nhả số trên Editor thật một lần.
- Chạy Unity với `-nographics` để test: test của package PrimeTween fail vì shader, không liên quan code dự án.
- Chạy cả assembly mỗi task dù task chỉ đổi chữ: lượt test là phần chậm nhất và hay bị domain reload cắt phải chạy lại.
  Bài học: chọn test theo file đổi, task không chạm test nào thì bỏ bước test.
- Lượt verify chạy cả assembly vì `ProjectSettings.asset` "đổi" trong khi `git status` sạch, agent giải thích là Editor ghi lại
  y nguyên; thật ra mốc cũ 5 ngày, 18 commit sau đó có commit đổi file này. Bài học: dòng note in mốc và nguồn đổi
  (`chưa commit` hay `từ mốc`); kiểm bằng `git diff --stat <mốc> -- <file>` trước khi giải thích.
- Trả code về đúng bản mốc sau một fail mới: diff rỗng, lớp đó không được chạy lại, nhãn `(mới)` treo mà verify báo OK.
  Bài học: lớp mang fail mới luôn nằm trong lựa chọn.
- Hai lớp bị chạm trong một assembly: lệnh `unity` trong vòng `while read` đọc mất stdin của vòng, lớp thứ hai không
  chạy, dòng pass chỉ đếm lớp đầu, `verify: OK` (đo 2026-12: lượt đối chứng đỏ báo 2/2 xanh, lớp mang hai test đỏ không chạy).
  Bài học: lệnh ngoài trong vòng đọc dòng nhận `< /dev/null`; lớp được chọn mà không trả kết quả thì in tên.

## Nghiệm thu

**Mã thoát, mốc `last-ok`, dòng cuối** kiểm không cần Editor: `verify_test.py` chạy `verify.sh` thật với một Unity CLI giả
trên tám project tạm — thêm lượt thiếu kết quả (gửi lại một lần, assembly sau vẫn chạy), file sửa giữa lượt test (vẫn còn
phải test); khoảng 20 giây. **Gửi, canh, huỷ lượt test:** `run_editmode_test.py` với một Editor giả chạy theo đồng hồ giả,
giữ hàng lệnh như Editor thật; 7 giây. **Chọn test và mốc:** `affected_tests.py --selftest` (gồm `affected_tests_test.py` trên repo git tạm có submodule và các ca trần gộp lớp theo cỡ assembly).
Sửa file nào thì chạy selftest cùng tên và các ca bỏ bước của nó (`<tên>_cases.json`, mọi ca phải đỏ: 11, 36, 11 ca,
2026-12-27), từ gốc Horcrux, `<tên>` là `verify`, `run_editmode`, `affected_tests` (riêng `affected_tests` chạy `{root}/affected_tests.py --selftest`):

```bash
python -X utf8 -I Editor/CompileCheck/Tools~/<tên>_test.py
python -X utf8 -I Editor/CompileCheck/Tools~/affected_tests.py --selftest
python -X utf8 -I Editor/MutateCheck/Tools~/mutate_check.py run --root Editor/CompileCheck/Tools~ --cases Editor/CompileCheck/Tools~/<tên>_cases.json --workers 5 --show "^FAIL" -- {python} -X utf8 -I {root}/<tên>_test.py
```

Editor giả chỉ đúng tới chỗ ta biết về Editor thật: đổi cách nói chuyện với CLI thì chạy thêm trên Editor thật một lượt đủ
assembly, một lượt huỷ giữa chừng, rồi một lượt ngay sau đó phải đủ kết quả.

Chạy trên project có lỗi cố ý ở một file: `build` in đúng một dòng lỗi, `recompile: LỖI` in cùng lỗi, mã thoát 1. Sửa lỗi, chạy lại:
mọi bước ok, `verify: OK`, mã thoát 0. Chạy `--no-unity` khi Editor đóng: chỉ có dòng build, mã thoát theo build. Máy không builder (hoặc `MSBUILD` trỏ sai): `verify: FAIL build`,
mã thoát 1. `MSBUILD` trỏ lệnh thoát 1 không in gì (`/usr/bin/false`): `build X: LỖI (mã thoát 1, …)`.
`--print-builder` in đường dẫn MSBuild, mã 0; `MSBUILD=/nope`: `build: MSBuild không có ở /nope`, mã 1.

Chọn test (đo 2026-11, project ~1700 file .cs, assembly test 496 test): đổi một chuỗi trong MonoBehaviour không có test →
`không test nào bị chạm`, cả lệnh 12 s · đổi dấu trong một hàm thuần có lớp test → chỉ lớp đó chạy, fail `(mới)` (9 s) ·
trả code về → lớp đó chạy lại, `hết fail` · đổi asset config mà một test so với spec → chọn đúng test đỏ, cộng assembly
test thiết kế `--tests` thiếu · `--all-tests` ra cùng kết quả với cách cũ (492/496, 23 s).
Nhãn của `TestCase` mới trong hàm có sẵn (đo 2026-12): bỏ tên ca khỏi `.seen`, làm đỏ code nó canh → `(mới)` ở cả hai lượt liền; trả
code → `hết fail`. Chỉ tìm tên hàm ở HEAD thì ca đó ra `(chưa có mốc)` rồi lượt sau thành có sẵn.
Dòng `console:` (đo 2026-12): mở một cửa sổ UI Toolkit có cờ "đã dựng" không `[NonSerialized]`, nạp lại domain → in
`NullReferenceException` kèm `OnEnable` của nó, trong khi biên dịch và test xanh; đặt mốc sau lỗi đó → không in gì; sửa cờ, để
cửa sổ mở, chạy lại → không in gì.
Phần chờ Editor (đo 2026-12): `verify.sh --selftest` 14/14; chín bản đột biến (không nhận `(busy for`, không nhận
`Opening project`, chỉ nhận dạng `mm:ss`, bỏ mỗi chỗ hỏi lại status, vòng chờ không xem cửa sổ, bỏ thời gian chờ thêm, bỏ câu
báo tự bận, coi hộp thoại như chưa mở) đều đỏ.

---

## `plan_check.py` — kiểm code của Plan trước khi giao

Code trong Plan là code developer gõ nguyên, nên phải qua compiler; code runtime Horcrux lại là phần developer gõ, agent không
ghi tạm vào `Assets/`. Tool kiểm hai điều trên file mẫu agent viết ở scratchpad: **mỗi khối ` ```csharp ` của Plan nằm nguyên
văn trong một file mẫu**, và **file mẫu build được trong assembly sẽ gọi nó**; kèm in tỷ lệ **văn xuôi** của Plan
(`tham khảo ≤ 20%`, bỏ khối fence, dòng bảng, heading, chia tổng ký tự — chỉ báo tham khảo, không đổi mã thoát). Mã thoát 1 khi khối lệch hoặc build hỏng; chỉ `--plan` thì chỉ đo văn xuôi.

```bash
python -X utf8 -I "<horcrux>/Editor/CompileCheck/Tools~/plan_check.py" --plan <Plan.md> --csproj <A.csproj> \
  [--sample <mẫu.cs> ...] [--replace <file trong csproj>=<mẫu.cs> ...] [--match <file thật> ...] [--project <gốc>] \
  [--template <khuôn.md>]
python -X utf8 -I "<horcrux>/Editor/CompileCheck/Tools~/plan_check.py" --plan <Plan.md> --type <thư mục ra> [--csproj <A.csproj>]
python -X utf8 -I "<horcrux>/Editor/CompileCheck/Tools~/plan_check.py" --selftest
```

| Cờ | Nghĩa |
|---|---|
| `--plan` | Plan cần kiểm; mọi khối ` ```csharp ` / ` ```cs ` phải nằm nguyên văn (bỏ qua kiểu xuống dòng) trong một file mẫu hoặc file `--match` |
| `--sample` | file mẫu mới: so khối và thêm vào csproj khi build |
| `--replace` | thay một `<Compile Include>` đang có (đường dẫn như trong csproj, `/` hay `\`) bằng file mẫu — bản tạm của dự án đổi sang bản Plan cùng tên type |
| `--match` | chỉ so khối, không build — file thật chứa "đoạn cũ" của chỗ Plan viết cũ → mới |
| `--csproj` | csproj ở gốc project của assembly gọi code Plan; bỏ trống thì chỉ so khối |
| `--template` | khuôn Plan: mỗi dòng chỉ có `@@<tên file không đuôi>@@` thành trọn file mẫu cùng tên trong `--sample`, `--replace`, `--match`; ghi đè `--plan` rồi kiểm như thường. Một chỗ không có mẫu, trùng nhiều mẫu, hay khuôn không chỗ giữ nào thì mã 2, không ghi gì |

Plan nhiều giai đoạn: mỗi giai đoạn một bộ file mẫu, một lần chạy. **Plan dựa trên Plan khác chưa gõ:** chép khối file
mới của Plan kia ra file mẫu (`awk 'NR>=a && NR<=b'` quanh khối, bỏ hai dòng fence) và thêm bằng `--sample`. Asmdef mới
chưa có csproj thì build mẫu trong consumer (`Assembly-CSharp`): chứng minh code compile, **không** chứng minh danh sách
reference của asmdef — báo "chưa kiểm", compile lại sau khi developer gõ.

**Plan từ bản tạm** — đường `reuse-gate` ưu tiên tiến độ, code runtime trong Plan là bản tạm đổi namespace. Mẫu dựng
bằng một lệnh mỗi file (`sed 's/^namespace <dự án>/namespace <Horcrux>/' <bản tạm>.cs > <scratchpad>/<Tên>.cs`), Plan
viết dạng khuôn với khối file mới là ` ```csharp ` / `@@<Tên>@@` / ` ``` `, rồi `--template` mỗi lần bản tạm đổi: Plan
không trôi khỏi bản tạm, không chép tay khối nào. Văn sửa ở khuôn — sửa thẳng Plan thì lần chạy sau mất. Khối là đoạn
trích (chỗ chèn vào file có sẵn) thì viết nguyên văn trong khuôn; tool vẫn so nó như mọi khối. Khuôn sống trong một việc
(scratchpad); việc sau sửa Plan thì dựng khuôn mới từ Plan hiện tại, thay mỗi khối trọn file bằng chỗ giữ.

**Gõ thử — `--type`.** So khối chỉ chứng minh từng khối có thật, không chứng minh người gõ lần lượt ra được code đó: thiếu
một bước xoá, neo khớp hai chỗ hay bước đặt trước chỗ nó cần đều lọt. `--type` bắt đầu từ thư mục trống, làm từng dòng lệnh
từ trên xuống, ghi code của mỗi mốc ra một thư mục con (`03`, `03_1`), có `--csproj` thì build từng mốc. Dùng khi mọi file
của Plan do Plan tạo ra, viết bằng năm dòng lệnh, mỗi dòng (trừ Xoá) kèm một khối ngay dưới:

| Dòng lệnh | Khối | Làm |
|---|---|---|
| `` **Tạo** `X.cs` `` | `csharp` | file mới |
| `` **Thêm** `X.cs` › sau `neo` `` · `` › trước `neo` `` | `csharp` | chèn cạnh dòng mở đầu bằng neo; neo dạng `hàm F`, `struct S`, `class C` thì cạnh cả member |
| `` **Viết lại** `X.cs` › `hàm F` `` | `csharp` | thay member, kể cả comment và attribute trên nó |
| `` **Sửa** `X.cs` `` | `diff` | mỗi đoạn (ngăn bằng `@@`) khớp đúng một chỗ, không tính thụt lề |
| `` **Xoá** `X.cs` › `hàm F` `` | không | xoá member |

Sau dòng lệnh thêm được ` — lý do`. Mốc là heading `GĐ<n>`, `Chặng <n>` và tiểu bước `### <n>.<m>`; code giống mốc trước
thì không tính là mốc. Thư mục ra phải trống. Không đo văn xuôi. Code trong thư mục ra chép được vào dự án để chạy thật từng mốc.

**Quyết định trái trực giác**

| Chỗ | Vì |
|---|---|
| Bản chép csproj đặt **cạnh bản gốc** (`PlanCheck.<tên>.csproj`, xoá sau khi build), không ở scratchpad | đường dẫn tương đối trong csproj giữ đúng; viết lại đường dẫn bằng regex từng hỏng vì `\U`, `\b` của đường dẫn Windows. Csproj ở gốc bị gitignore |
| Output và obj về `Temp/PlanCheck/` | không ghi đè dll của assembly thật trong `Temp/Bin/Debug/` mà Editor và `verify.sh` dùng |
| `-p:BuildProjectReferences=false` | chỉ build assembly đang kiểm; dll project tham chiếu lấy từ lần `verify.sh` trước — thiếu thì `CS0006`, tool nhắc chạy `verify.sh` |
| Builder lấy từ `find_builder.py` (`verify.sh --print-builder` cũng gọi nó) | luật chọn builder chỉ một bản, `plan_check.py` chạy thuần Python trong Windows sandbox không cần Git Bash |
| So khối là **chuỗi con** của file mẫu, không so cả file | một khối có thể là cả file mới, hay một đoạn chèn vào file đã có |
| Code Horcrux mẫu build trong assembly consumer (`Assembly-CSharp`…) hoặc trong bản chép `com.horcrux.runtime.csproj` | consumer chứng minh call site gọi được; `com.horcrux.runtime` chứng minh file Horcrux không lén dùng type dự án |

| Thấy gì | Nghĩa là |
|---|---|
| `khối dòng N: khớp <thư mục>/<file>` | khối ở dòng N của Plan nằm nguyên văn trong file đó |
| `khối dòng N: LỆCH — <file> khớp k dòng đầu, lệch ở dòng m` + hai dòng `Plan:` / `mẫu :` | Plan và mẫu trôi nhau; chép nguyên khối từ mẫu sang Plan |
| `LỆCH — dòng đầu không có trong file mẫu nào` | thiếu `--sample`/`--match`, hoặc dòng đầu của khối đã đổi |
| `build …: --replace: csproj không có <Compile Include="…" />` | đường dẫn bên trái `--replace` không khớp dòng nào trong csproj |
| `build … + file mẫu: LỖI` + dòng `error CS` | file mẫu không compile trong assembly đó |
| `khuôn: @@Tên@@ không có file mẫu cùng tên` · `trùng nhiều file` | tên chỗ giữ phải trùng đúng một file mẫu không đuôi; hai file cùng tên ở hai thư mục thì đổi tên một file |
| `gõ thử: KẸT — dòng N: … khớp k chỗ` | `k = 0`: neo hay đoạn diff không có ở mốc đó, bước trước thiếu hoặc sai thứ tự · `k > 1`: người đọc không biết chỗ nào, chọn neo dài hơn |
| `gõ thử: KẸT — … khối code không có dòng lệnh` | người đọc không biết gõ khối đó vào đâu; khối chỉ để minh hoạ thì dùng fence không ghi `csharp` |
| `văn xuôi: N% (tham khảo ≤ 20%)` | chỉ báo tham khảo, không làm FAIL; cao thì cân nhắc dời lý do vào comment code, bảng, khối Không làm, hoặc cắt |

**Nghiệm thu** (chạy trên một Plan có một khối file mới, consumer `Assembly-CSharp`): khớp nguyên → `plan_check: OK` · sửa một
ký tự trong khối của Plan → `LỆCH` đúng dòng, mã 1 · mẫu gọi API không có → `error CS0117`, mã 1 · `--replace` sai đường dẫn
→ báo không có `<Compile Include>`, mã 1 · mẫu khai type trùng bản tạm thêm bằng `--sample` → `CS0101`; cùng mẫu qua
`--replace` → build ok — chứng minh bản tạm đã rút khỏi build · Plan không có khối C# → `FAIL khối` · sau mọi lượt không
còn `PlanCheck.*.csproj` ở gốc. Văn xuôi: Plan 23 905 ký tự ra 13.8%, khớp đếm tay · Plan một đoạn văn dài cạnh
một khối ngắn → > 20%, in `(tham khảo ≤ 20%)` và vẫn `plan_check: OK`, mã 0 (khối lệch vẫn `FAIL khối`, mã 1). Khuôn (2026-12): khuôn dựng từ một Plan bốn file mới cùng bốn mẫu đổi
namespace từ bản tạm → Plan ghi ra giống hệt từng byte Plan đã duyệt, build `com.horcrux.runtime` ok · chỗ giữ không có
mẫu, trùng hai mẫu, khuôn không chỗ giữ, `--template` trùng `--plan` → mã 2, Plan không bị ghi · `@@Tên@@` giữa câu giữ
nguyên. Gõ thử (2026-12): tài liệu 12 chặng, 2359 dòng → 31 mốc trùng từng byte với bản đã chạy thật trong Unity, build 31/31 ok
trong 41 s · bỏ một bước Thêm, sai neo → `KẸT` đúng dòng, mã 1 · gọi API không có → `error CS0103`, mã 1 · `--selftest` 17/17.

---

## `plan_drift.py` — bản tạm đổi mà Plan không đổi

Plan trong `Plans/` tả code runtime developer sẽ gõ vào Horcrux; trong lúc chờ, dự án chạy **bản tạm** mà dòng `Bản tạm:`
của Plan nêu. Sửa bản tạm thì Plan phải sửa cùng lượt, mà code không trỏ ngược về Plan nên không gì nhắc. Tool lấy file đổi
của dự án và của Horcrux (cây làm việc so với HEAD mỗi repo, gồm file đã stage và chưa track), rồi với mỗi Plan có file bản
tạm nằm trong đó mà chính Plan không nằm trong đó thì in một dòng. `verify.sh` gọi đầu mỗi lượt khi `Plans/` có `*.md` (không có Plan nào thì `verify.sh` bỏ qua và `plan_drift.py` cũng thoát 0 ngay), in khi có Plan lệch và gắn
số Plan vào dòng cuối; mã thoát của verify không đổi. Hook Stop buộc chạy verify sau mỗi lần agent sửa `.cs`, nên cảnh báo
tới agent trước khi báo xong.

```bash
python -X utf8 -I "<horcrux>/Editor/CompileCheck/Tools~/plan_drift.py" [--project <gốc>] [--base <git-ref>]
python -X utf8 -I "<horcrux>/Editor/CompileCheck/Tools~/plan_drift.py" --selftest
```

| Cờ | Nghĩa |
|---|---|
| `--project` | gốc project; mặc định thư mục hiện tại |
| `--base` | so cây làm việc với ref của dự án — soát một nhánh, một đợt commit; Horcrux so với commit submodule mà ref đó ghi. Bỏ trống thì mỗi repo so với HEAD của nó |
| `--selftest` | các ca dò dòng `Bản tạm:` trên dữ liệu dựng sẵn, không đọc git; mã 1 khi một ca sai |

Mã thoát: 0 không Plan nào lệch · 1 có Plan lệch · 2 lỗi git (verify chỉ in dòng lỗi).

**Gặp cảnh báo:** đọc Plan — còn tả bản cũ thì sửa Plan cùng lượt; thiết kế mới không còn mang đi được thì hỏi developer
giữ hay bỏ Plan; thay đổi không chạm phần Plan tả (caller đổi chỗ không
liên quan, sửa comment) thì nêu ở báo cáo. Cảnh báo lặp lại ở mỗi lượt verify tới khi file được commit hay Plan đổi.

**Dò dòng `Bản tạm:`**

| Chỗ | Vì |
|---|---|
| Mọi đường dẫn trong `` ` `` trên dòng, so theo **đuôi ở ranh giới thư mục** (`Scripts/X.cs`, `X.cs` khớp `Assets/<…>/Scripts/X.cs`, không khớp `MyX.cs`) | Plan hay viết đường dẫn rút gọn |
| Chỉ file code (`.cs`, `.shader`, `.hlsl`, `.cginc`, `.compute`) | bản tạm là code runtime; scene, prefab, tài liệu trên cùng dòng là chỗ wire hay ghi chú, sửa chúng không làm Plan cũ |
| Caller, test nêu trên dòng cũng tính | Plan nêu chúng vì khối Chuyển dự án sửa chúng; caller đổi thì khối đó có thể cũ. Giá: kêu cả khi caller đổi chỗ không liên quan |
| Thư mục (`…/Core/`) chỉ tính khi dòng không nêu file code nào | có file thì thư mục là ngữ cảnh của các file sau nó; tính cả thư mục thì mọi file anh em cũng kêu |
| `{A,B}X.cs` được bung · dòng `Bản tạm: không…` bỏ qua · chữ "Bản tạm" giữa thân Plan không phải dòng khai | cách viết đang có trong `Plans/` |
| Không lọc theo tên dự án đứng sau `Bản tạm:` | tên thư mục đổi theo worktree, lọc sai là im lặng bỏ sót; đuôi đường dẫn đủ hẹp |
| Plan "đổi" là có trong diff, không xét nội dung | sửa Plan là tín hiệu agent đã đối chiếu; tool không đọc được Plan có tả đúng không |

**Nghiệm thu** (2026-12): `--selftest` 14/14; ba bản đột biến — bỏ điều kiện "Plan đổi thì im", bỏ ranh giới đuôi, tính
thư mục ngữ cảnh — mỗi bản đỏ đúng một ca. Repo tạm có Plan giả nêu `Scripts/Director/X.cs`: sạch → OK · sửa file khác →
OK · sửa X → kêu, mã 1, dòng cuối verify `· cảnh báo: 1 Plan lệch bản tạm` · sửa cả Plan → OK · `--base HEAD~1` sau
commit cả hai → OK; trả Plan về bản base → kêu. Ca thật trên dự án chủ: một bản tạm và test của nó
đang sửa, Plan của nó chưa đổi → kêu đúng Plan đó cùng hai file; cả lệnh 0,4 s trên 37 Plan.

---

## `cli_check.py` — script gọi lệnh, cờ Unity CLI không còn có

Gói điều khiển Editor lên bản mới thì đổi tên lệnh, cờ (`script eval_file` thành `script eval --file`, `--enable` thành
`--enabled`). Script gọi tên cũ mà bỏ output, không xem mã thoát thì vẫn chạy hết và cho kết quả sai. Tool đọc mọi lời gọi
trong script `Tools~/*.sh`, `Tools~/*.py` git theo dõi (kể cả submodule), đối chiếu với danh mục lệnh kèm cờ mà Editor đang
mở trả về (`unity cmd --json --detail full`) và cờ của chính CLI (`unity <lệnh con> --help`). `verify.sh` gọi sau recompile, khi Editor đã
ready lại (lượt thường truyền `--if-changed tested-at` để bỏ qua khi không có script `Tools~` hay manifest gói nào đổi từ mốc hoặc đang sửa chưa commit; `--all-tests` luôn chạy); in khi có lời gọi sai, gắn số vào dòng cuối, không đổi mã thoát: hỏng vì nâng gói, không phải do task đang kiểm.

```bash
python -X utf8 -I "<horcrux>/Editor/CompileCheck/Tools~/cli_check.py" [--project <gốc>] [--file <script> ...] [--if-changed <tested-at>]
python -X utf8 -I "<horcrux>/Editor/CompileCheck/Tools~/cli_check.py" --selftest
```

| Cờ | Nghĩa |
|---|---|
| `--project` | gốc project đang mở trong Editor; mặc định thư mục hiện tại |
| `--file` | chỉ xét các script này, kể cả script git chưa theo dõi |
| `--if-changed` | chỉ chạy khi chưa có file mốc này, hoặc có `Tools~/*.{py,sh}` hay `Packages/{manifest,packages-lock}.json` đổi từ mốc / đang sửa chưa commit |
| `--selftest` | các ca trên script và danh mục dựng sẵn, không gọi CLI; mã 1 khi một ca sai |

Mã thoát: 0 mọi lời gọi có thật · 1 có lời gọi sai tên · 2 không lấy được danh mục (Editor không trả lời).

**Gặp cảnh báo:** sửa lời gọi theo tên gần nhất, cờ đang có mà dòng báo nêu. Lời gọi cố ý dùng tên cũ để đỡ máy còn gói bản trước thì
đặt comment `unity-cli: bản cũ` ở cùng dòng, hay một dòng comment ngay trên. Nâng CLI hay gói thì chạy tool này trước tiên.

**Đọc được và không đọc được**

| Dạng lời gọi | Đọc |
|---|---|
| `unity …`, `"$U" …` với `U` gán từ `UNITY_CLI` hay đường dẫn `unity.exe`; hàm bọc một dòng `f() { "$U" cmd … "$@"; }` và mọi chỗ gọi `f` | có |
| Python: danh sách `[cli, 'cmd', …]`, cộng `x += […]` trong cùng hàm; danh sách mở bằng `*self.base`; hàm bọc `def f(self, *command)` có `[…, *command]` và mọi chỗ gọi `f` | có |
| Tên lệnh là biến, tính lúc chạy | không; đếm vào "tên tính lúc chạy" ở dòng tổng |
| Danh sách đối số Python ghép qua nhiều hàm theo cách khác; giá trị của cờ; hình dạng kết quả, câu báo của CLI | không |

Mã thoát của `unity cmd` (đo 2026-12, CLI 1.3.0, gói 1.0.1): **13** sai tên lệnh (`REMOTE_COMMAND_NOT_FOUND`) · **2** sai tên cờ
(`INVALID_COMMAND_ARGS`).

**Nghiệm thu** (2026-12): `--selftest` 23/23, 20 bản đột biến đều đỏ; bốn bản của phần đọc `*self.base` và hàm bọc nằm ở `Tools~/cli_check_cases.json`. Ca thật: `playrun.sh` trước khi sửa theo gói 1.0 → 13 dòng (9 `eval_file`,
4 `--enable`), trùng từng dòng với grep; bản hiện tại → OK, 34 lời gọi ở 5 script, 6 nhánh bản cũ. Cả lệnh 2–3 s.

---

## `define_check.py` — biên dịch cho nền tảng khác, hay mã ở worktree khác

Unity chỉ đặt define của target đang mở, nên khối `#if UNITY_IOS` không được `verify.sh` kiểm khi target là Android, và
ngược lại; đổi target để kiểm thì phải import lại cả project. Tool đọc csproj Unity sinh cho assembly, bỏ define của nền
tảng di động hiện tại, thêm bộ define của nền tảng đích và DLL module của nó trong `PlaybackEngines/`, rồi biên dịch bằng
`NetCoreRuntime/dotnet.exe` + `DotNetSdkRoslyn/csc.dll` đi kèm bản Unity. Không cần Editor, MSBuild hay dotnet SDK; mỗi
assembly khoảng 2 s. Mã thoát 1 khi một assembly lỗi.

`--source` trả lời câu khác bằng cùng cách: mã ở một thư mục ngoài project (worktree đang merge, bản `git archive`) có biên
dịch được trong project này không, trước khi checkout nó ở project chính. Nhiều assembly trong một lệnh thì tool tự xếp
assembly được tham chiếu trước, assembly sau dùng DLL vừa dựng.

```bash
python -X utf8 -I "<horcrux>/Editor/CompileCheck/Tools~/define_check.py" --platform ios|android \
  --csproj <A.csproj,B.csproj> [--define SYMBOL ...] [--project <gốc>]
python -X utf8 -I "<horcrux>/Editor/CompileCheck/Tools~/define_check.py" --csproj <A.csproj,B.csproj> \
  --source <thư mục trong project>=<worktree> [--platform ios|android] [--project <gốc>]
python -X utf8 -I "<horcrux>/Editor/CompileCheck/Tools~/define_check_test.py"
```

| Cờ | Nghĩa |
|---|---|
| `--source` | lấy mã của thư mục đó từ chỗ khác, lặp cờ được. File thuộc assembly nào xét theo `.asmdef` gần nhất ở cây mới, không theo csproj: csproj chưa biết file phía kia thêm và còn ghi file phía kia đã xoá |
| `--platform` | bắt buộc khi không có `--source`; bỏ trống thì giữ define của target đang mở. Nền tảng đích: `ios` thêm `UNITY_IOS`, `UNITY_IPHONE`, `PLATFORM_IOS` và `iOSSupport/UnityEditor.*.dll`; `android` thêm `UNITY_ANDROID`, `UNITY_ANDROID_API`, `PLATFORM_ANDROID` và `AndroidPlayer/UnityEditor.*.dll` |
| `--csproj` | csproj ở gốc project (lặp cờ hoặc phẩy); assembly chứa file có khối bọc define nền tảng |
| `--define` | scripting define chỉ nền tảng đích có (Player Settings của iOS khác Android) |

Đọc kết quả: `define_check <asm> [ios]: OK (n file, s)` · `LỖI k` kèm từng dòng `error CS…` (tối đa 40) · `chưa cài module
iOSSupport` khi máy thiếu Build Support của nền tảng đó.

**Giới hạn**

| Không kiểm | Vì |
|---|---|
| define phụ của nền tảng (`ENABLE_*`, `PLATFORM_SUPPORTS_*`) | chỉ tên nền tảng được đổi; code rẽ nhánh theo define phụ thì thêm bằng `--define` |
| assembly **không liệt kê** ở `--csproj` | DLL của nó lấy từ `Library/ScriptAssemblies/`, Unity biên dịch theo target và mã đang mở. Liệt kê đủ assembly có khối bọc, hay có mã ở `--source`; lỗi `CS0246` trỏ type của assembly khác là dấu hiệu này |
| `.asmdef` đổi tham chiếu, define, hay assembly mới ở cây `--source` | tham chiếu và define lấy từ csproj đang có; `.asmref` không được đọc. Kiểm bằng `verify.sh` sau khi checkout |
| code native (Swift, Objective-C, Java) | chỉ C#; native kiểm khi build Xcode hay Gradle |

**Nghiệm thu** (Unity 6000.0.73f1): năm assembly của một dự án, target Android → `OK` cả năm dưới `--platform ios` · thêm vào
bản chép csproj một file `#if UNITY_IOS` gọi hàm không có của `PlistDocument` → `--platform ios` ra `LỖI 1 … CS1061`, mã 1;
`--platform android` ra `OK` — chứng minh define được đổi thật.

`--source` (Unity 6000.0, 2026-12-25), trên cây gộp của một merge thật: ba assembly `OK`, 5,8 s, khớp `dotnet build` trên bản
chép csproj (18 s). Thêm vào cây đó một file mới có lỗi → đỏ ở assembly chứa nó; đổi tên một type runtime mà không sửa Editor
→ runtime `OK`, Editor đỏ. `Tools~/define_check_test.py` 5/5; ca bỏ bước ở `Tools~/define_check_cases.json`, 7/7 đỏ.
