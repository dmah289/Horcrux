# LocalizationImport — nhập bản dịch từ CSV, kiểm, sinh hằng số key, cắt font, kiểm mù bản dịch

Code: `Editor/Localization/` · sửa ô: `Editor/Localization/Tools~/sheet_cells.py` · đọc–ghi CSV: `Runtime/Utilities/Common/DelimitedText.cs` (`ReadCsv`, `FormatCsvRow`).

Bảng chữ của game là một file CSV nằm trong repo. Sửa bảng → **Kiểm bảng gốc** → đọc lỗi, cảnh báo và từng ô sẽ đổi → **Nhập**. Một lỗi chặn thì không file nào bị ghi.

## Ngữ cảnh đã chốt

| Mục | Chốt |
|---|---|
| Người dùng | developer, mỗi lần bảng dịch đổi |
| Bản gốc | một CSV trong repo (`SheetPath`), đi theo git. Google Sheet hay Excel chỉ là chỗ xem, sửa: bản sửa ở đó nhập vào thì thay CSV gốc |
| Đầu vào | CSV (dấu phẩy, UTF-8, ô có ngoặc kép). Cột `key`, cột ngôn ngữ dự phòng, `context` không bắt buộc, rồi mỗi ngôn ngữ một cột; thứ tự cột tự do |
| Đầu ra | `<thư mục chữ>/<mã>.txt`, class hằng số key, `<thư mục chữ>/stale.tsv` khi có bản dịch cũ, font cắt của từng nhóm ngôn ngữ (dự án có khai), và CSV gốc khi nhập từ file khác |
| Ranh giới | không ghi lên bảng tính; không sửa câu trong ô; dự án giữ từ vựng (key nào là tên riêng, khung chữ, ngôn ngữ nào dùng font nào) |
| Chỗ đặt | `Editor/Localization/`, assembly `com.horcrux.editor`; dự án khai lớp nối và menu |

**Cố ý KHÔNG làm**

| Không làm | Vì |
|---|---|
| Ghi phần dùng được khi còn lỗi chặn | một nửa bảng mới, một nửa bảng cũ thì không ai biết game đang chạy câu nào |
| Tự cắt khoảng trắng thừa, sửa ký tự lạ | câu là của người dịch; chỉ báo |
| Tải thẳng từ Google Sheet | cần khoá truy cập và mạng; tải CSV bằng tay là một thao tác |
| Tự kéo font mới vào bộ font của game | làm một lần khi thêm font; công cụ cảnh báo tới khi có |
| Nạp font riêng từng ngôn ngữ lúc chạy | font cắt còn bộ chữ phổ thông, nhỏ hơn font đầy đủ nhiều lần; tách khi số đo bộ nhớ, cỡ build đòi |
| Soát key trên prefab, config, scene | lúc nhập chỉ có bảng chữ; dự án viết test gọi `LocKeyAudit` (`LocalizationAudit.md`) |

## Luồng dữ liệu

```
CSV ─► DelimitedText.ReadCsv ─► LocalizationSheet.Read ─► LocalizationSheetChecks.CheckTexts
                                 │ ô → dạng viết (\n)          LocalizationConstants.Check
                                 │ → project.TryRead           LocalizationFonts.CheckGlyphs
                                 ▼                             project.Check (tên, khung)
                          hỏng → Sheet = null                  so với file đang có, CSV gốc, stale.tsv
                                                               LocalizationFonts.Cut
                                                                       ▼
                       LocalizationImportPlan { Sheet, Issues, Changes, Files, Fonts } ── có lỗi chặn → ba mục cuối rỗng
                                                                       │ bấm Nhập: đọc, kiểm lại từ đầu; danh sách ô khác lần xem thì dừng
                                                                       ▼
                                              LocalizationImport.Write: font trước, file chữ sau
```

`Changes` là từng ô sẽ đổi, *chữ đang có → chữ mới*: so với file chữ game đang dùng, và so với CSV gốc khi nhập từ file khác. Vế sau bắt ca một file
tải về từ trước kéo lùi câu đã sửa trong repo, kể cả câu chưa nhập lần nào.

`Files`, `Fonts` chỉ chứa thứ có nội dung mới; `ChangedPaths` là đường dẫn của cả hai. Dòng xếp theo key nên đổi thứ tự dòng trong bảng không sinh diff ở file chữ.
Câu trống không được ghi. Ngôn ngữ có cột mà chưa dịch câu nào: đã khai thì ra file rỗng, chưa khai thì không ra file.

## Các phép kiểm

| Kiểm | Mức |
|---|---|
| không mở được file, không phải UTF-8, ngoặc kép hỏng, không có dòng nào | chặn |
| thiếu cột `key` hay ngôn ngữ dự phòng; cột lặp | chặn |
| ô key trống, key lặp, key sai dạng `màn.phần.tên` | chặn |
| câu gốc trống; có chữ ngoài các cột của tiêu đề | chặn |
| tab, ký tự điều khiển; câu mà `TryRead` của dự án không đọc được | chặn |
| `{0}` hay thẻ khác câu gốc; `{` `}` lẻ | chặn |
| hai key ra cùng hằng số, hoặc trùng tên class | chặn |
| thừa khoảng trắng đầu cuối; ký tự không nhìn thấy, trừ U+2060 (giữ một từ trên một dòng) | cảnh báo |
| câu chưa dịch (gộp theo ngôn ngữ) | cảnh báo |
| ký tự mà font chính lẫn font của ngôn ngữ đó đều không có, so với file font đầy đủ | chặn |
| không thấy bộ font của game; không mở được file font đầy đủ của ngôn ngữ đang có câu | chặn |
| font đã khai, không có `keys`, mà chưa nằm trong chuỗi **Fallback Stack** của game | cảnh báo |
| ký tự khai trong `characters` của một font mà file font đầy đủ không có | cảnh báo |
| câu gốc đã đổi mà bản dịch chưa đổi | cảnh báo, nhắc lại ở mọi lần nhập |
| key hay câu đang có trong file chữ mà bảng không còn | cảnh báo "nhập là mất" |
| bảng thiếu dòng của `ExpectedTexts`, hoặc câu gốc khác game | cảnh báo |
| cột không phải mã ngôn ngữ; ngôn ngữ chưa khai; ngôn ngữ đã khai mà không có cột | cảnh báo |
| `LocalizationSheetChecks.CheckDistinct`, dự án gọi cho nhóm key phải khác nhau | trùng (bỏ hoa thường, dấu gạch kèm xuống dòng, khoảng trắng, U+2060): chặn; chỉ khác dấu: cảnh báo |

**Tham số khác câu gốc:** `context` nhắc tới `{1}` thì bản dịch được dùng `{1}` thay `{0}`; số lượng tham số vẫn phải bằng câu gốc.

**Câu gốc đã đổi:** `stale.tsv` giữ câu gốc mà bản dịch được dịch từ đó (`mã ⇥ key ⇥ câu gốc cũ`). Thiếu file này thì lần nhập sau
lấy câu gốc mới làm mốc và im lặng, nên commit nó cùng file chữ. Dòng tự mất khi bản dịch đổi hoặc câu gốc trở lại như cũ. Câu gốc chỉ
đổi chỗ xuống dòng (kể cả dấu gạch ngay trước chỗ ngắt) thì không tính là đổi. Đọc lại
mà bản dịch vẫn đúng thì bấm **Bản dịch vẫn đúng** cạnh cảnh báo; sửa câu gốc mà mọi ngôn ngữ vẫn đúng (sửa chính tả, đổi chữ hoa) thì gọi
`LocalizationImport.ConfirmTranslations(plan, project, key…)`: xác nhận mọi bản dịch cũ của các key đó trong `plan`, trả số bản đã xác nhận. Gọi sau
`Write` của chính `plan` đó; gọi trước thì `CheckFile` lại rồi mới `Write`, vì `Write` ghi `stale.tsv` theo lúc kiểm.
Không còn bản dịch cũ nào thì `stale.tsv` bị xoá: commit cả lần xoá.

## Trước khi chạy

1. Khai một lớp con của `ALocalizationImportProject` trong assembly Editor có tham chiếu `com.horcrux.editor` và assembly chứa hàm
   đọc file chữ của game. Thiếu tham chiếu hay thiếu một member bắt buộc → lỗi biên dịch.

| Member | Trả về | Sai thì |
|---|---|---|
| `FallbackCode` | mã ngôn ngữ dự phòng | báo chặn "thiếu cột", không nhập được |
| `LanguageCodes` | mọi mã game đọc | mã bị sót vẫn được ghi file, kèm cảnh báo "chưa khai trong game" |
| `SheetPath` | CSV gốc, tính từ gốc dự án; để ngoài `Assets/` thì Unity không nạp nó vào build | chưa có file thì **Kiểm bảng gốc** báo "không mở được file": bấm **Thêm dòng còn thiếu** để tạo. Nằm ngoài git thì không ai khác có bản gốc |
| `TextFolder`, `ConstantsPath` | nơi ghi, dạng `Assets/…`; tên file hằng số là tên class | ngoài `Assets/` thì file được ghi mà Unity không nạp. `ConstantsPath` nằm trong assembly mà code gọi key không tham chiếu thì code đó không biên dịch |
| `ConstantsNamespace` | namespace của class hằng số | code gọi không thấy class |
| `TryRead(written, out text, out problem)` | gọi đúng hàm đọc file chữ của game | viết lại luật ở đây thì công cụ cho qua câu mà game bỏ |
| `HasConstant(key)` | false cho key ghép lúc chạy | mặc định true: mỗi key như vậy ra một hằng số không ai dùng |
| `ExpectedTexts` | key do nội dung game sinh ra, kèm câu gốc và ngữ cảnh | mặc định rỗng: bảng thiếu dòng mà không ai báo, *Thêm dòng còn thiếu* chỉ thêm key đang có trong file chữ |
| `FontStackPath` | bộ font (`UniTextFontStack`) mà nhãn của game trỏ vào | mặc định null: không kiểm ký tự, không cắt font |
| `Fonts` | mỗi font cắt một `LocalizationFont`: asset trong build, file font đầy đủ ngoài build, các ngôn ngữ dùng nó (rỗng: font ký hiệu, chỉ giữ bộ chữ đã khai), bộ chữ luôn giữ | ngôn ngữ không thuộc font nào thì chỉ được dùng ký tự của font chính |
| `Check(sheet, fonts, issues)` | phép kiểm cần nội dung dự án: khung chữ, tên trùng. `fonts` là bộ font của game kèm file font đầy đủ phía sau, chỉ sống tới hết lời gọi; null khi không khai `FontStackPath` | mặc định không kiểm gì. Đo chữ bằng font trong build thay vì `fonts` thì ký tự chưa nhập đo ra ô trống |

2. Khai một lớp con của `ALocalizationImportWindow` có `[MenuItem]` gọi `GetWindow<…>()`, và `CreateProject()` trả lớp ở bước 1.
   Thiếu `[MenuItem]` → không có đường mở cửa sổ.
3. Khi có ngôn ngữ mà font chính không đủ ký tự: mục *Font cắt*.

## Thao tác

| Nút | Ra |
|---|---|
| **Kiểm bảng gốc** | đọc CSV gốc, hiện lỗi chặn (đỏ) trước, cảnh báo, rồi *N ô sẽ đổi, chữ đang có → chữ mới* |
| **Chọn CSV khác…** | như trên với một file ở nơi khác. Nhập thì file đó thay CSV gốc |
| **Nhập** | sáng khi không có lỗi chặn và có file sẽ đổi. Kiểm lại trước khi ghi; danh sách ô khác lần vừa xem thì không ghi mà hiện danh sách mới |
| **Thêm dòng còn thiếu** | ghi vào cuối CSV gốc các key game cần mà bảng chưa có. Chưa có CSV gốc thì tạo, đủ tiêu đề và mọi dòng |
| **Bản dịch vẫn đúng** | nằm cạnh mỗi cảnh báo câu gốc đã đổi: thôi cảnh báo, không đổi chữ nào |

**Nhờ người khác sửa trên Google Sheet:**

1. Đưa bảng lên: File › Import › Upload CSV gốc, bỏ tick "Convert text to numbers, dates, and formulas".
2. Sửa xong: mở đúng tab đó, File › Download › Comma-separated values.
3. **Chọn CSV khác…**, đọc danh sách ô. Ô không ai sửa mà vẫn hiện ở đây là ô repo đã mới hơn Sheet: nhập là kéo nó về câu cũ. Khi đó lấy riêng
   các ô cần bằng `sheet_cells.py` (mục *Sửa ô từ dòng lệnh*) rồi **Kiểm bảng gốc**.

## Font cắt

Font đầy đủ của tiếng Hàn, tiếng Nhật nặng vài MB. Mỗi lần nhập, công cụ tính lại font cắt từ file đầy đủ:

```
  Characters: bộ chữ phổ thông của ngôn ngữ, ký hiệu chỉ code hiện
+ ký tự các câu dùng và bản viết hoa của chúng, trừ ký tự font chính đã có
− ký tự file đầy đủ không có                     ─► UniTextFontEditorUtility.Subset ─► asset font, chỉ ghi khi dữ liệu khác
```

Câu mới chỉ dùng chữ trong `Characters` thì file font không đổi byte nào; có chữ hiếm hơn thì font được cắt lại, thêm đúng chữ đó. Asset đã có thì chỉ thay dữ liệu, GUID giữ nguyên.

`LocalizationCharacterSets` có sẵn ba bộ, cộng với nhau được; bộ nào cũng kèm ASCII và dấu câu thường gặp:

| Bộ | Gồm | Cỡ font cắt, đã nén (đo trên một font Noto và một font Nhật) |
|---|---|---|
| `Russian` | 33 chữ cái, hoa và thường | 0,04 MB |
| `Korean` | 2350 âm tiết của KS X 1001 | 0,24 MB |
| `Japanese` | kana, dấu câu của JIS X 0208, 2965 kanji bậc 1 | 1,0 MB |

Ngôn ngữ khác: thêm một hằng số vào class đó, lấy theo chuẩn của nước đó. `Characters` trống thì font chỉ có ký tự các câu dùng: nhỏ nhất, đổi ở gần như mọi lần nhập. Cân một bộ chữ trước khi khai: `LocalizationFonts.CompressedBytes(<font đầy đủ>, <các ký tự>)` trả số byte đã nén (eval ngoài Play).

**Thêm một font:**

1. Chép file font đầy đủ vào một thư mục tên kết thúc bằng `~` trong `Assets/`. Đặt ở thư mục thường → Unity nhập nó thành asset.
2. Thêm một `LocalizationFont` vào `Fonts`, `characters` là bộ chữ của các ngôn ngữ cộng ký tự không nằm trong bảng dịch mà game vẫn hiện, như ký hiệu tiền của giá trong store. Quên khai ký hiệu đó → ô vuông trên máy người chơi, công cụ không báo vì không câu nào chứa nó.
3. Nhập bảng dịch có ít nhất một câu của ngôn ngữ đó (font ký hiệu thì không cần câu nào): công cụ tạo asset font.
4. Tạo một **UniText Font Stack** chứa asset đó, kéo vào ô **Fallback Stack** của bộ font game. Thiếu → chữ của ngôn ngữ đó hiện ô vuông; công cụ cảnh báo ở mọi lần nhập.

**Ký hiệu tiền của giá trong store.** Giá do store trả lúc chạy, theo nước của người chơi, không theo ngôn ngữ của game. Mỗi ký hiệu khai ở font đậm nhất có nó, để nét gần với chữ số; ký hiệu không font nào có thì thêm một font ký hiệu: `LocalizationFont` với danh sách ngôn ngữ rỗng. Chưa biết font nào có thì khai cả dãy `StorePrices.CurrencySigns` rồi bấm **Kiểm bảng gốc**: cảnh báo liệt kê ký hiệu font đó thiếu. Kiểm hai việc: test gọi `LocalizationAudit.FindUndrawablePrices`, và đặt `StorePrices.Samples` (giá của 24 nước, có `Kč`, `zł`, khoảng trắng hẹp) lên đúng prefab nút giá bằng `FitProblems` (`docs/Editor/UIReskin.md`).

**Font riêng cho scene nằm trong Player.** Font vừa được scene trong Build Settings trỏ tới, vừa nằm trong bundle thì build mang hai bản. Scene boot thường chỉ có một hai câu, nên cho nó font riêng:

1. Thêm `LocalizationFont` thứ hai cùng file đầy đủ, asset khác tên, `keys` là các key scene đó hiện, `characters` bỏ trống. Font chỉ giữ ký tự của các câu ấy, cỡ vài KB.
2. Nhập bảng dịch, rồi tạo một **UniText Font Stack** riêng gồm font chính và các font nhỏ, **Fallback Stack** để trống; trỏ chữ trong scene đó vào bộ này. Fallback Stack trỏ bộ font lớn → font lớn lại vào Player.
3. Thêm chữ mới vào scene đó thì thêm key vào `keys`. Thiếu → ô vuông trên máy người chơi, công cụ không báo.

Hai test canh chỗ này: `LocalizationAudit.FindFontsInPlayer` và `FindUndrawablePlayerLabels` (`LocalizationAudit.md`).

Font đứng trước trong bộ được hỏi trước. Nhật và Hàn chung nhiều mã chữ Hán mà nét khác nhau: bảng tiếng Hàn có chữ Hán thì font Hàn đứng trước sẽ vẽ luôn chữ đó của tiếng Nhật.

## Sửa ô từ dòng lệnh

Cho agent: lấy câu cần dịch, điền bản dịch vào CSV theo key. Thay chuỗi thẳng trên CSV dễ hỏng ở ô có dấu phẩy, ngoặc kép, xuống dòng.

```bash
T="<horcrux>/Editor/Localization/Tools~/sheet_cells.py"
python -X utf8 -I "$T" get <sheet.csv> --cols key,en,context [--missing fr] [--prefix menu.] > cells.tsv
python -X utf8 -I "$T" set <sheet.csv> <cells.tsv> [--long] [--dry-run]
python -X utf8 -I "$T" diff <cũ.csv> <mới.csv> [--cols de,fr] [--prefix menu.] [--count]
python -X utf8 -I "$T" blind <sheet.csv> fr --out <tsv> [--prefix p] [--skip p] [--places <tsv>] [--shuffle 1]
python -X utf8 -I "$T" score <sheet.csv> fr <answers.tsv> --codes <tsv> --shuffle 1 [--prefix p] [--show en] [--notes] [--answered-only]
python -X utf8 -I "$T" selftest
```

| Điều | Nghĩa |
|---|---|
| dạng TSV | dòng đầu là tên cột, cột đầu của `set` là `key`; xuống dòng trong ô viết `\n` |
| `set --long` | không có dòng tiêu đề, mỗi dòng một ô `key ⇥ cột ⇥ chữ`: sửa lẻ vài ô ở nhiều ngôn ngữ |
| dấu cách đặc biệt, ký tự không nhìn thấy | `get`, `diff` in thành mã (`\u202F`, `\u00A0`), `set` đọc mã đó thành ký tự thật |
| ô trống khi `set` | giữ nguyên ô đang có; xoá một bản dịch thì sửa thẳng ô đó trong CSV |
| key, cột lạ, dòng sai số ô | in `LỖI …`, không ghi gì, thoát 1 |
| `diff --cols` | các cột được phép đổi. Cột khác đổi, thêm hay mất dòng → `NGOÀI PHẠM VI`, thoát 1. Dùng để soát một đợt dịch không chạm ngôn ngữ khác (bản cũ: `git show HEAD:<sheet.csv>`) |
| `blind`, `score` | mục *Kiểm mù* |

**Nhập không mở cửa sổ** (eval ngoài Play): `var project = new <lớp nối>(); var plan = LocalizationImport.CheckFile(project.SheetPath, project);` → đọc
`plan.Issues.All`, `plan.Changes` → `plan.Issues.HasBlocking` là false thì `LocalizationImport.Write(plan)`. `Write` nạp lại asset nên đặt timeout eval từ 120 s.

## Kiểm mù

Người kiểm (agent hay người) không thấy câu gốc, để lỗi dịch lộ ra thay vì được đọc theo ý người dịch. Hai dạng:

| Dạng | Phát | Người kiểm trả | Trượt khi |
|---|---|---|---|
| **Dịch ngược** — câu, nút | `blind --places <key ⇥ chỗ hiện>`: `U01 ⇥ chỗ hiện ⇥ chữ` | câu dịch ngược, người chơi sẽ làm gì, vấn đề | người chơi làm khác ý câu gốc; khác cách nói thì không |
| **Ghép với vật** — tên của thứ có hình | `blind --prefix <nhóm tên> --shuffle <seed>`: `số ⇥ tên`, kèm tờ ảnh mang mã của `code_sheets.py` | `mã ⇥ số chọn ⇥ số khác cũng hợp ⇥ ghi chú` | `score` báo ghép sai, hay hợp hơn một tên |

**Câu chưa nhập:** chép CSV gốc ra chỗ khác, `set` câu ứng viên vào bản chép, `blind <bản chép> <mã> --prefix <nhóm key>`. Mỗi câu một người: thấy hai câu
của cùng một chỗ thì câu này giải thích câu kia.

**Câu đứng cạnh hình trên màn:** người kiểm nộp câu trả lời theo chữ trước, rồi mới nhận ảnh màn có câu đó và trả lời lại. Chỉ phát ảnh thì hình nói thay câu;
không phát thì không biết người chơi thật có hiểu không.

**Tờ ảnh mang mã** — mỗi hàng một vật, mã thay cho tên, thứ tự xáo cố định:

```bash
python -X utf8 -I "<horcrux>/Editor/Localization/Tools~/code_sheets.py" <images.tsv> --out <thư mục phát> --codes <tsv> [--only k1,k2]
```

`images.tsv`: `key ⇥ ảnh ⇥ ảnh…`, dự án xuất từ dữ liệu của mình. `--codes` là đáp án: ghi ra ngoài thư mục phát. Cần Pillow (`pip install Pillow`).

`--codes` của `score` chính là file đó, `mã ⇥ key`. `score` tính lại thứ tự xáo từ seed, nên chấm bằng đúng bảng, `--prefix` và seed lúc phát; thêm, bớt key thì
thứ tự khác. Chấm xong mới sửa bảng: sửa chữ không đổi thứ tự.

| Làm lượt kiểm mất giá trị | Làm |
|---|---|
| key, câu gốc, cột `context` có trong tài liệu phát: cả ba nói sẵn nghĩa | chỉ dùng `blind`; chỗ hiện viết trung tính (*nút trong popup*), không tả công dụng |
| danh sách câu nằm cạnh danh sách tên: câu hướng dẫn nhắc tên | phát phần sau khi phần trước đã nộp, hoặc mỗi phần một agent. Chỉ dặn thứ tự trong brief thì hai trong năm agent vẫn thấy hay mở file sau trước |
| dùng lại người đã kiểm | lượt sau agent mới, seed mới |
| chỉ kiểm lại tên vừa sửa | kèm các tên dễ lẫn với nó: sửa một tên có thể làm nó trùng ý tên khác |
| agent chạy trong repo, tự mở bảng dịch | brief nêu đúng các file được mở và nói vì sao mở file khác thì hỏng phép kiểm |

## Nghiệm thu

`Tests/EditMode/LocalizationImportTests.cs`: mỗi lỗi chặn một ca, đổi đúng một chỗ của một bảng sạch, khẳng định không file nào được tạo hay
đổi — cả khi chưa có file lẫn khi đã nhập trước đó. `DelimitedTextTests` › `ReadCsv_…` cho phần đọc ngoặc kép. Nhóm *Fonts* cắt thật từ `arial.ttf` của máy:
font được tạo, font có `keys` chỉ giữ chữ của các key đó, font không ngôn ngữ nào chỉ giữ ký tự đã khai, ký tự file đầy đủ không có thì cảnh báo, đọc lại từ đĩa vẫn đủ ký tự, cắt lại khi câu đổi, không đổi khi có lỗi chặn; máy không có `arial.ttf` thì bỏ qua. `sheet_cells.py selftest`, `code_sheets.py selftest` cho hai script.

Công cụ chỉ canh lúc nhập, không canh người sửa tay file chữ hay asset font: dự án viết test gọi các hàm của `LocalizationAudit` (`LocalizationAudit.md`).
