# Localization — chữ theo key, theo ngôn ngữ máy, đổi được lúc chạy

Code: `Runtime/Abstractions/Foundations/Localization/` · `Runtime/Implementations/Foundations/Localization/` · ô chọn key và công cụ nhập: `Editor/Localization/` · namespace `Horcrux.Runtime.Abstractions.Localization`, `Horcrux.Runtime.Implementations.Localization`.

**Phần chạy chờ gõ** theo `Plans/Horcrux_Localization_Plan.md`; tài liệu này viết theo API trong Plan. Công cụ nhập, hàm soát và skill dùng được ngay.

Mỗi câu chữ có một key. Game đọc ngôn ngữ của máy rồi hiện câu của ngôn ngữ đó; câu chưa dịch thì hiện tiếng dự phòng. Bảng chữ là một CSV trong repo,
công cụ Editor kiểm rồi ghi ra file chữ; lúc chạy game không cần mạng.

## Ngữ cảnh đã chốt

| Câu hỏi | Chốt |
|---|---|
| Nguồn chữ | một CSV trong repo, nhập trong Editor. Google Sheet chỉ là chỗ xem hay nhờ người sửa (`docs/Editor/LocalizationImport.md`) |
| Ngôn ngữ lúc mở game | ngôn ngữ máy nếu đã bật **Is Released**, không thì ngôn ngữ dự phòng |
| Người chơi tự chọn ngôn ngữ | hệ không lưu. Màn chọn và save là của game, gọi `SetLanguageAsync` (mục *Màn chọn ngôn ngữ*) |
| Câu thiếu | hiện tiếng dự phòng kèm `LogWarning`; không bao giờ chặn màn |
| Key lạ | hiện chính key kèm `LogError`, để lộ ra lúc test |
| Tên gửi ra ngoài | tracking, save, khoá tra cứu giữ tên gốc của game, không lấy từ bảng chữ |
| Dữ liệu nằm đâu | file chữ là `TextAsset` mà config trỏ thẳng: có sẵn ở `Awake`, màn đầu tiên đã đúng ngôn ngữ |

**Cố ý KHÔNG làm**

| Không làm | Vì |
|---|---|
| Tải bảng chữ lúc chạy | màn đầu tiên phải chờ mạng; sửa chữ đi cùng bản phát hành |
| Nạp font riêng theo ngôn ngữ | font cắt còn bộ chữ phổ thông thì đủ nhỏ để nằm sẵn. `SetLanguageAsync` bất đồng bộ nên thêm được mà không đổi nơi gọi |
| Quy tắc số nhiều | chưa có người dùng. Cho tới lúc đó viết câu đúng với mọi số (`Coins: {0}`) |
| Đổi `UniText.Text` từ component | ghi đè câu gõ sẵn và làm prefab bẩn; component chỉ đổi chữ lúc vẽ |

## Luồng dữ liệu

```
CSV trong repo ─► cửa sổ nhập (Editor) ─► <mã>.txt (key ⇥ chữ) · LocKeys.cs · font cắt
                                              │ TextAsset
                                              ▼
LocalizationConfig ── FindForDevice(Application.systemLanguage) · Find(mã)
      │
      ▼
LocalizationService.Awake ─► LocalizationTable.Parse ─► bảng hiện tại + bảng dự phòng
      ├─ Get(key) ◄── LocalizedText.TryResolve ◄── UniText lúc dựng lại chữ
      ├─ Get(key) · Get(key, args) · TryGet(key) ◄── code
      └─ LanguageChanged ─► LocalizedText.Refresh ─► UniText.SetDirty(Text)
                  ▲
SetLanguageAsync(mã) ◄── màn chọn ngôn ngữ, cheat
```

Thứ tự tra: bảng hiện tại → bảng dự phòng (`LogWarning`) → chính key (`LogError`). `TryGet` tới bước cuối thì trả `false`, không log.

## API

| Chữ ký | Dùng khi |
|---|---|
| `ILocalizationService.Service.Get(string key)` | lấy một câu trong code. Không bao giờ trả `null`; key `null` ra chuỗi rỗng |
| `Get(string key, params object[] args)` | câu có `{0}`, `{1}`. Bản dịch hỏng ngoặc thì trả câu chưa điền, `LogError`, không ném |
| `bool TryGet(string key, out string text)` | key ghép lúc chạy có thể chưa có trong bảng, như `item.<id>`: nơi gọi tự lùi về tên gốc của nội dung |
| `UniTask SetLanguageAsync(string languageCode, CancellationToken ct)` | đổi ngôn ngữ; nhận cả ngôn ngữ chưa phát hành. Mã lạ thì giữ nguyên, `LogError` |
| `event Action LanguageChanged` | chữ đặt bằng code cần đổi khi màn đang mở; lúc báo, `Get` đã trả ngôn ngữ mới |
| `string CurrentLanguage` | mã đang hiện |
| `LocalizationConfig.Languages`, `Find(mã)`, `FindForDevice(ngôn ngữ máy)` | dựng danh sách ở màn chọn ngôn ngữ; trở về ngôn ngữ máy |
| `[LocKey] string` | ô key trong component, ScriptableObject: danh sách tìm kiếm, câu dự phòng hiện bên dưới, đỏ khi key không có |
| `LocKeys.<Tên>` | key viết trong code, class do công cụ nhập sinh: gõ sai thì không biên dịch |

**Mỗi chữ một nơi quyết định:**

| Chữ | Đặt |
|---|---|
| cố định trên prefab | component **Localized Text** |
| theo dữ liệu (tên vật phẩm, lời giới thiệu) | ô `[LocKey]` trong config; code lấy câu theo key đó |
| có số, đổi theo tình huống | code gọi `Get(LocKeys.…, args)` |

## File chữ

Công cụ nhập ghi ra; sửa tay thì lần nhập sau ghi đè. Mỗi dòng `key`, một tab, câu chữ; UTF-8; dòng trống bỏ qua. `\n` là xuống dòng, `\\` là dấu `\`.
Dòng không có tab, `\` theo sau bởi ký tự khác, key lặp: `LogError` kèm số dòng, bỏ dòng đó, đọc tiếp các dòng sau. Key có tab mà câu trống là *chưa dịch*.

## Trước khi chạy

Dựng từ 0 theo thứ tự. Danh sách ngôn ngữ, font và cách gom key là quyết định của game: hỏi trước theo skill `localize`.

1. **Lớp nối công cụ nhập.** Khai lớp con của `ALocalizationImportProject` và của `ALocalizationImportWindow` trong assembly Editor của game, theo bảng ở
   `docs/Editor/LocalizationImport.md` › Trước khi chạy. `TryRead` gọi `LocalizationTable.Parse` trên một dòng:

   ```csharp
   public override bool TryRead(string written, out string text, out string problem)
   {
       var problems = new List<string>();
       LocalizationTable table = LocalizationTable.Parse("key\t" + written, problems);
       problem = string.Join("; ", problems);
       return table.TryGet("key", out text) && problems.Count == 0;
   }
   ```
   - Thiếu `[MenuItem]` → không có đường mở cửa sổ nhập.
2. **Bảng chữ.** Mở cửa sổ nhập › **Thêm dòng còn thiếu**: tạo CSV có dòng tiêu đề `key`, ngôn ngữ dự phòng, `context`, rồi mỗi ngôn ngữ một cột. Thêm dòng vào CSV,
   **Kiểm bảng gốc**, **Nhập**. Tên key dạng `menu.settings.title`.
   - Thêm câu thẳng vào file `.txt` mà không thêm vào CSV → lần nhập sau mất câu đó; công cụ cảnh báo "nhập là mất".
3. **Config.** Create › **Horcrux** › **Localization Config**. Mỗi ngôn ngữ một dòng trong **Languages**: **Code**, **System Languages**, **Text File**, **Is Released**. **Fallback Code** là một
   Code trong danh sách.
   - **Fallback Code** không có trong danh sách → `LogError` lúc boot, mọi chữ hiện tên key.
   - **Text File** trống → `LogError` "has no text file", mọi câu của ngôn ngữ đó hiện tiếng dự phòng; là ngôn ngữ dự phòng thì mọi chữ hiện tên key.
   - **System Languages** thiếu một giá trị → máy đặt ngôn ngữ đó hiện tiếng dự phòng, không log. Unity có ba giá trị cho tiếng Trung.
   - **Is Released** tắt → người chơi thấy tiếng dự phòng, không log; `SetLanguageAsync` vẫn chọn được.
4. **Service.** Scene đầu tiên, dưới object sống suốt phiên: thêm object con, Add **Localization Service**, kéo config vào ô **Config**.
   - **Config** trống → như Fallback Code sai.
   - Thiếu object, hoặc Play thẳng scene khác → `ILocalizationService.Service` ném `NullReferenceException` tại chỗ gọi; nhãn giữ câu gõ sẵn, trong Editor ném
     `MissingInitArgumentsException` sau vài giây, trên máy thật không log.
5. **Font.** Ngôn ngữ mà font chính không đủ chữ: `docs/Editor/LocalizationImport.md` › Font cắt.
   - Ô **Fallback Stack** của bộ font trống → ô vuông, không log.
   - Nhãn trỏ bộ font khác bộ khai ở `FontStackPath` → như trên, và không phép kiểm nào báo.
6. **Nhãn.** Trên object có UniText, Add **Localized Text**; ô **Text** tự trỏ UniText cùng object; bấm ô **Key**, gõ vài chữ của key hoặc của câu để tìm. Giữ câu gõ sẵn
   trong UniText để prefab xem trong Editor vẫn có chữ.
   - **Text** hoặc **Key** trống → `LogError` lúc `Awake`, nhãn giữ câu gõ sẵn ở mọi ngôn ngữ.
   - Key không có trong bảng → tên key hiện trên màn, `LogError`.
7. **Test của dự án.** Một class gọi các hàm soát ở `docs/Editor/LocalizationAudit.md`: `LocKeyAudit`, `LocalizationAudit`, `LabelFitAudit`. Viết trước khi gắn key hàng loạt.
   - Không có test → ô key trống, font thiếu chữ, chữ co nhỏ chỉ lộ trên màn của người chơi dùng đúng ngôn ngữ đó.

## Màn chọn ngôn ngữ

Hệ không giữ lựa chọn, nên game làm ba việc:

1. **Lưu mã người chơi chọn** vào save của game. Chuỗi rỗng là *theo máy*.
2. **Áp lại lúc mở game**, sau khi save đã nạp và trước khi màn đầu tiên hiện:

   ```csharp
   if (save.Language.Length > 0)
       await _localization.SetLanguageAsync(save.Language, ct);
   ```
3. **Đổi khi bấm:** lưu mã rồi gọi `SetLanguageAsync`. Chọn *theo máy* thì lưu chuỗi rỗng và gọi với `config.FindForDevice(Application.systemLanguage).Code`.

| Chỗ dễ sai | Làm |
|---|---|
| danh sách hiện cả ngôn ngữ đang dịch dở | lọc `config.Languages` theo `IsReleased` |
| tên ngôn ngữ bị dịch theo ngôn ngữ đang hiện: người lỡ chọn nhầm không tìm được đường về | mỗi ngôn ngữ ghi bằng chính nó (`Deutsch`, `日本語`), đặt ở ô của màn chọn, không đặt trong bảng chữ. Font có sẵn các chữ này khi đã khai bộ chữ phổ thông của ngôn ngữ đó |
| bản cập nhật bỏ một ngôn ngữ người chơi đã chọn | `SetLanguageAsync` giữ ngôn ngữ máy và `LogError`; muốn im lặng thì hỏi `config.Find` trước |
| màn đang mở còn chữ cũ | nhãn gắn **Localized Text** tự đổi. Chữ đặt bằng code phải đặt lại, theo mẫu dưới |

Chữ đặt bằng code trên màn có thể đang mở lúc đổi ngôn ngữ:

```csharp
// Công cụ nhập sinh từ bảng chữ; tên class theo tên file ở ConstantsPath của lớp nối.
public static class LocKeys { public const string ResultScore = "result_score"; }

private void OnEnable()
{
    _localization.LanguageChanged += ShowTexts;
    ShowTexts();
}

private void OnDisable() => _localization.LanguageChanged -= ShowTexts;

private void ShowTexts() => scoreLabel.Text = _localization.Get(LocKeys.ResultScore, _score);
```

## Bẫy

- **Chữ gán bằng code lên nhãn đã có `LocalizedText` không bao giờ hiện:** UniText hỏi `TryResolve` ở mỗi lần dựng chữ, câu trong bảng thắng.
- **Gọi `Get` trong `Awake` của scene đầu tiên có thể ra tên key:** service chưa chắc đã `Awake`. Gọi từ `Start`. Scene nạp sau không vướng.
- **Đổi tên key trong bảng** thì prefab, config còn giữ tên cũ: `LocKeys` lệch làm code không biên dịch, còn asset chỉ lộ ở test `LocKeyAudit`. Chạy test sau khi nhập.
- **Sửa câu gốc trong bảng không đổi câu gõ sẵn trong prefab.** Câu gõ sẵn chỉ hiện khi Play không qua scene đầu tiên.
- **Config dựng bằng code** (`new MyConfig()` khi thiếu asset) có ô key `null`: nhãn trống kèm `LogError`, màn vẫn mở.
- **Chữ chỉ có lúc chạy** (giá trong store, tên người chơi) không nằm trong bảng nên công cụ nhập không biết font cần ký tự nào: khai tay ở `LocalizationFont.Characters`.
- **Dấu ngắt ẩn U+00AD:** UniText xuống dòng ở đó mà không vẽ dấu gạch, đọc như viết sai. Gõ dấu gạch thật rồi xuống dòng trong ô.

## Kiểm thử

Bảng *input → kỳ vọng* của từng phần ở `Plans/Horcrux_Localization_Plan.md`. Đổi ngôn ngữ trong Play và soát chữ trên màn thật: `LocalizationProbe` (`docs/Editor/LocalizationAudit.md`).

## Mở rộng sau

Số nhiều: key đuôi `.one`, `.other`, chọn theo quy tắc của từng ngôn ngữ, khi có câu mà danh từ phải đổi theo số.
