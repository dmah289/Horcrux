# LocalizationImport — nhập bản dịch từ CSV, kiểm, sinh hằng số key

Code: `Editor/Localization/` · sửa ô: `Editor/Localization/Tools~/sheet_cells.py` · đọc CSV: `Runtime/Utilities/Common/DelimitedText.cs` (`ReadCsv`).

Chọn file CSV tải từ bảng tính → xem danh sách lỗi và cảnh báo → Nhập. Một lỗi chặn thì không file nào bị ghi.

## Ngữ cảnh đã chốt

| Mục | Chốt |
|---|---|
| Người dùng | developer, mỗi lần bảng dịch đổi |
| Đầu vào | CSV (dấu phẩy, UTF-8, ô có ngoặc kép). Cột `key`, cột ngôn ngữ dự phòng, `context` không bắt buộc, rồi mỗi ngôn ngữ một cột; thứ tự cột tự do |
| Đầu ra | `<thư mục chữ>/<mã>.txt`, class hằng số key, `<thư mục chữ>/stale.tsv` khi có bản dịch cũ |
| Ranh giới | không ghi lên bảng tính; không sửa câu trong ô; dự án giữ từ vựng (key nào là tên riêng, khung chữ, font) |
| Chỗ đặt | `Editor/Localization/`, assembly `com.horcrux.editor`; dự án khai lớp nối và menu |

**Cố ý KHÔNG làm**

| Không làm | Vì |
|---|---|
| Ghi phần dùng được khi còn lỗi chặn | một nửa bảng mới, một nửa bảng cũ thì không ai biết game đang chạy câu nào |
| Tự cắt khoảng trắng thừa, sửa ký tự lạ | câu là của người dịch; chỉ báo |
| Tải thẳng từ bảng tính | cần khoá truy cập và mạng; tải CSV bằng tay là một thao tác |
| Test "key trên prefab có trong bảng" | component giữ key nằm ngoài công cụ này; dự án tự viết, đọc ô key qua `SerializedObject` |

## Luồng dữ liệu

```
CSV ─► DelimitedText.ReadCsv ─► LocalizationSheet.Read ─► LocalizationSheetChecks.CheckTexts
                                 │ ô → dạng viết (\n)          LocalizationConstants.Check
                                 │ → project.TryRead           project.Check (tên, font, khung)
                                 ▼                             so với file đang có, stale.tsv
                          hỏng → Sheet = null                          │
                                                                       ▼
                              LocalizationImportPlan { Sheet, Issues, Files } ── có lỗi chặn → Files rỗng
                                                                       │ bấm Nhập: đọc và kiểm lại từ đầu
                                                                       ▼
                                                         LocalizationImport.Write ─► ImportAsset
```

`Files` chỉ chứa file có nội dung mới. Dòng xếp theo key nên đổi thứ tự dòng trên bảng tính không sinh diff.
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
| thừa khoảng trắng đầu cuối; ký tự không nhìn thấy | cảnh báo |
| câu chưa dịch (gộp theo ngôn ngữ) | cảnh báo |
| câu gốc đã đổi mà bản dịch chưa đổi | cảnh báo, nhắc lại ở mọi lần nhập |
| key hay câu đang có trong file mà bảng tính không còn | cảnh báo "nhập là mất" |
| bảng thiếu dòng của `ExpectedTexts`, hoặc câu gốc khác game | cảnh báo |
| cột không phải mã ngôn ngữ; ngôn ngữ chưa khai; ngôn ngữ đã khai mà không có cột | cảnh báo |
| `LocalizationSheetChecks.CheckDistinct`, dự án gọi cho nhóm key phải khác nhau | trùng (bỏ hoa thường, dấu gạch kèm xuống dòng, khoảng trắng): chặn; chỉ khác dấu: cảnh báo |

**Tham số khác câu gốc:** `context` nhắc tới `{1}` thì bản dịch được dùng `{1}` thay `{0}`; số lượng tham số vẫn phải bằng câu gốc.

**Câu gốc đã đổi:** `stale.tsv` giữ câu gốc mà bản dịch được dịch từ đó (`mã ⇥ key ⇥ câu gốc cũ`). Thiếu file này thì lần nhập sau
lấy câu gốc mới làm mốc và im lặng, nên commit nó cùng file chữ. Dòng tự mất khi bản dịch đổi hoặc câu gốc trở lại như cũ; bản
dịch vẫn đúng thì xoá dòng đó bằng tay.

## Trước khi chạy

1. Khai một lớp con của `ALocalizationImportProject` trong assembly Editor có tham chiếu `com.horcrux.editor` và assembly chứa hàm
   đọc file chữ của game. Thiếu tham chiếu hay thiếu một member bắt buộc → lỗi biên dịch.

| Member | Trả về | Sai thì |
|---|---|---|
| `FallbackCode` | mã ngôn ngữ dự phòng | báo chặn "thiếu cột", không nhập được |
| `LanguageCodes` | mọi mã game đọc | mã bị sót vẫn được ghi file, kèm cảnh báo "chưa khai trong game" |
| `TextFolder`, `ConstantsPath` | nơi ghi, dạng `Assets/…`; tên file hằng số là tên class | ngoài `Assets/` thì file được ghi mà Unity không nạp. `ConstantsPath` nằm trong assembly mà code gọi key không tham chiếu thì code đó không biên dịch |
| `ConstantsNamespace` | namespace của class hằng số | code gọi không thấy class |
| `TryRead(written, out text, out problem)` | gọi đúng hàm đọc file chữ của game | viết lại luật ở đây thì công cụ cho qua câu mà game bỏ |
| `HasConstant(key)` | false cho key ghép lúc chạy | mặc định true: mỗi key như vậy ra một hằng số không ai dùng |
| `ExpectedTexts` | key do nội dung game sinh ra, kèm câu gốc và ngữ cảnh | mặc định rỗng: bảng thiếu dòng mà không ai báo, *Chép dòng còn thiếu* chỉ chép key đang có trong file chữ |
| `Check(sheet, issues)` | phép kiểm cần nội dung dự án: khung chữ, font, tên trùng | mặc định không kiểm gì |

2. Khai một lớp con của `ALocalizationImportWindow` có `[MenuItem]` gọi `GetWindow<…>()`, và `CreateProject()` trả lớp ở bước 1.
   Thiếu `[MenuItem]` → không có đường mở cửa sổ.

## Thao tác

| Nút | Ra |
|---|---|
| **Chọn CSV…** | đọc, kiểm, hiện danh sách; lỗi chặn (đỏ) xếp trước |
| **Kiểm lại** | đọc lại file đang chọn |
| **Nhập** | sáng khi không có lỗi chặn và có file sẽ đổi; kiểm lại rồi ghi |
| **Chép dòng còn thiếu** | dòng bảng tính chưa có, đúng thứ tự cột của CSV, vào clipboard; dán dưới dòng cuối. Chưa chọn CSV thì chép mọi dòng kèm tiêu đề |

Câu mở đầu bằng dấu ngoặc kép, dấu `=` hay `+` thì bảng tính có thể hiểu khác khi dán: soát lại ô đó.

## Sửa ô từ dòng lệnh

Cho agent: lấy câu cần dịch, điền bản dịch vào CSV theo key. Thay chuỗi thẳng trên CSV dễ hỏng ở ô có dấu phẩy, ngoặc kép, xuống dòng.

```bash
T="<horcrux>/Editor/Localization/Tools~/sheet_cells.py"
python -X utf8 -I "$T" get <sheet.csv> --cols key,en,context [--missing fr] [--prefix menu.] > cells.tsv
python -X utf8 -I "$T" set <sheet.csv> <cells.tsv> [--dry-run]
python -X utf8 -I "$T" selftest
```

| Điều | Nghĩa |
|---|---|
| dạng TSV | dòng đầu là tên cột, cột đầu của `set` là `key`; xuống dòng trong ô viết `\n` |
| ô trống khi `set` | giữ nguyên ô đang có; xoá một bản dịch thì sửa trên bảng tính |
| key, cột lạ, dòng sai số ô | in `LỖI …`, không ghi gì, thoát 1 |
| dịch ngược mù | `get --cols key,fr,context`: người dịch ngược không thấy câu gốc |

**Nhập không mở cửa sổ** (eval ngoài Play): `var plan = LocalizationImport.CheckFile(csv, new <lớp nối>());` → đọc `plan.Issues.All`,
`plan.Issues.HasBlocking` → không chặn thì `LocalizationImport.Write(plan)`. `Write` nạp lại asset nên đặt timeout eval từ 120 s.

## Nghiệm thu

`Tests/EditMode/LocalizationImportTests.cs`: mỗi lỗi chặn một ca, đổi đúng một chỗ của một bảng sạch, khẳng định không file nào được tạo hay
đổi — cả khi chưa có file lẫn khi đã nhập trước đó. `DelimitedTextTests` › `ReadCsv_…` cho phần đọc ngoặc kép.
