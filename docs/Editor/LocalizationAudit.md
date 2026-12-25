# LocalizationAudit — chữ nào nằm trong build, ô key nào trỏ sai, câu nào font không vẽ được hay tràn khung

Code: `Editor/Localization/` — `TextInventory.cs`, `LocKeyAudit.cs`, `LocalizationAudit.cs`, `LabelFitAudit.cs`, `LocalizationProbe.cs`, `StorePrices.cs` (assembly `com.horcrux.editor`).

Mỗi công cụ trả lời một câu hỏi, xếp theo lúc cần tới:

| Câu hỏi | Công cụ | Chạy |
|---|---|---|
| Trước khi gắn key: build mang những chữ nào, nằm ở đâu, code nào ghi đè? | `TextInventory` | eval, một lần mỗi đợt |
| Sau khi gắn: ô key nào trống hay trỏ key không có trong bảng? | `LocKeyAudit` | test EditMode của dự án, mỗi lần chạy test |
| Sau khi nhập: câu nào, giá nào font trong build không vẽ được; font nào bị mang hai bản? | `LocalizationAudit` | như trên |
| Câu dịch nào nhỏ hơn hẳn câu gốc, tràn khung, ở nhãn nào? | `LabelFitAudit` | như trên; chữ do code đặt thì không thấy |
| Câu đang cân nhắc, chưa nhập, có vừa một nhãn biết trước không? | `PrefabAudit.FitProblems` | eval, *Thử câu chưa nhập* |
| Khung hay cỡ chữ của nhãn vừa đổi: câu nào nhỏ đi, chỗ ngắt nào nay bỏ được? | `TextFrameDiff` | eval, `docs/Editor/UIReskin.md` |
| Trên màn thật: chữ nào không đến từ bảng, chữ code ghép co tới đâu? | `LocalizationProbe` | script Play của dự án, khi thêm màn hay thêm ngôn ngữ |

Nhập, kiểm bản dịch: `LocalizationImport.md`. Lớp nối `ALocalizationImportProject` khai ở đó; `LocalizationAudit` và `LabelFitAudit` đọc file chữ, font qua chính lớp ấy.

## Ngữ cảnh đã chốt

| Mục | Chốt |
|---|---|
| Phạm vi kiểm kê | asset build mang theo: gốc của Player (`AssetBuildSize.PlayerRoots`) và mọi entry Addressables, cùng mọi thứ chúng kéo theo |
| Nhãn | `UniText`, `TMP_Text`, `UI.Text`, kể cả nhãn và object đang tắt |
| Ô chuỗi | field serialize của script nằm trong thư mục dự án truyền vào |
| Từ vựng dự án | attribute đánh dấu ô key, bảng chữ, thư mục quét đều đi qua tham số |

**Cố ý KHÔNG làm**

| Không làm | Vì |
|---|---|
| Tự phân loại chữ nào cần dịch | id, tên event, đường dẫn và câu người chơi đọc cùng là chuỗi; chỉ người đọc danh sách phân được |
| Lọc chữ của SDK, màn debug khỏi `labels.tsv` | prefab đó có trong build; cột `asset` đủ để bỏ qua |
| Tìm chữ ghép trong code, chữ vẽ trong ảnh | không nằm trong field nào; xem Tìm phần còn lại |

## `TextInventory` — kiểm kê

Chạy bằng eval, scene đang mở không đổi:

```csharp
return Horcrux.Editor.Localization.TextInventory.Write(
    "Temp/TextInventory", Horcrux.Editor.Localization.TextInventory.BuildRoots(), "Assets/MyGame", "Assets/MyModules");
```

Trả một dòng `<n> asset, <n> nhãn, <n> ô chuỗi → <thư mục>` và ghi hai file TSV có dòng tiêu đề. Trong chữ, xuống dòng ghi `\n`, tab ghi
`\t`, dấu `\` ghi `\\`.

**`labels.tsv`** — mỗi nhãn một dòng:

| Cột | Đọc để làm gì |
|---|---|
| `asset`, `object` | chỗ của nhãn |
| `label`, `text` | loại nhãn và chữ gõ sẵn |
| `shown` | `off` khi nhãn hoặc một object cha đang tắt: chữ này không thấy khi mở màn, nhưng code có thể bật |
| `referenced by` | `Script.field` giữ tham chiếu tới nhãn: nơi code có thể ghi đè chữ. Trống thì thường là nhãn cố định, gắn key ngay trên nhãn |
| `components` | component khác trên cùng object; đã có component giữ key thì nhãn này xong |
| `from prefab` | prefab gốc của nhãn khi nó nằm trong prefab lồng: sửa ở đó, không sửa ở từng nơi dùng |

**`fields.tsv`** — mỗi ô chuỗi có ít nhất một chữ cái một dòng: `asset`, `object`, `script`, `field`, `text`. Bỏ sẵn ô của chính Unity và
ô chứa GUID. Nội dung lớn (level, danh sách vật) chiếm phần lớn file: gom theo `script` + `field` trước, rồi chỉ đọc những cặp có chữ người
chơi thấy.

### Tìm phần còn lại

- **Chữ trong code:** grep chỗ ghi nhãn (`.Text =`, `.text =`, `SetText(`) và đối chiếu với cột `referenced by`: mỗi field ở đó có code ghi
  hay không, ghi chuỗi gì.
- **Chữ vẽ trong ảnh:** xem ảnh; không công cụ nào ở đây thấy.
- **Tham chiếu tới nhãn lấy lúc chạy** (`GetComponent`, `Find`) không hiện ở `referenced by`.

## `LocKeyAudit` — soát ô key

```csharp
var audit = new LocKeyAudit(typeof(MyKeyAttribute), key => table.TryGet(key, out _));
audit.CheckPrefabs("Assets/MyGame");
audit.CheckConfigs("Assets/MyGame");
audit.CheckScenes("Assets/MyGame");
Assert.That(audit.CheckedCount, Is.GreaterThan(0));
Assert.That(audit.Problems, Is.Empty, string.Join("\n", audit.Problems));
```

| Thành viên | Ghi chú |
|---|---|
| `LocKeyAudit(Type keyAttribute, Func<string, bool> hasKey)` | attribute trên field `string`, mảng hay `List<string>` |
| `CheckPrefabs`, `CheckConfigs`, `CheckScenes(params string[] folders)` | scene lấy theo thư mục, không theo Build Settings: scene nạp qua Addressables không có ở đó |
| `Check(object owner, string place)` | một object bất kỳ; `place` đứng đầu dòng lỗi |
| `CheckedCount` | số ô đã đọc, cộng dồn qua các lượt. **Luôn kiểm lớn hơn 0**, mỗi loại asset một test: sai attribute hay thư mục thì `Problems` cũng trống |
| `Problems` | mỗi ô trống hay trỏ key lạ một dòng: asset › object › component, field, giá trị |

Đọc cả field khai ở lớp cha và field nằm trong class, struct `[Serializable]`, mảng, `List<>` lồng nhau.

**Không thấy:**

- ô key trong object dựng bằng code (`new MyConfig()`), vì không nằm trong asset nào;
- ô key sau `[SerializeReference]`: duyệt theo kiểu khai của field, không theo kiểu thật;
- ô key nằm sau field mà kiểu chứa chính nó (nút cây chứa `List<nút>`): chỉ tầng đầu được đọc.

## `LocalizationAudit` — font trong build vẽ đủ chữ

Mỗi hàm trả danh sách dòng hỏng, rỗng là đạt. Mỗi hàm một test của dự án:

```csharp
Assert.That(LocalizationAudit.FindUndrawableTexts(new MyLocalizationProject()), Is.Empty);
```

| Hàm | Bắt | Vì sao công cụ nhập không đủ |
|---|---|---|
| `FindUndrawableCharacterSets(project)` | bộ chữ khai ở `LocalizationFont.Characters` mà asset font thiếu | asset font bị thay hay sửa ngoài công cụ |
| `FindUndrawableTexts(project)` | câu của mọi ngôn ngữ, cả bản viết hoa, có ký tự không font nào trong chuỗi **Fallback Stack** có | file chữ sửa tay; quên commit font vừa cắt lại |
| `FindUndrawablePrices(project)` | ký hiệu tiền và giá mẫu của `StorePrices` | giá chỉ có lúc chạy, không nằm trong bảng |
| `FindFontsInPlayer(project)` | font trong bundle mà scene của Player cũng trỏ tới: build mang hai bản | không lỗi nào báo, chỉ build nặng thêm |
| `FindUndrawablePlayerLabels(project, keyAttribute)` | nhãn có key ở scene trong Build Settings mà bộ font riêng của nó thiếu chữ | scene đó dùng bộ font nhỏ khai theo `Keys`: thêm nhãn mà quên khai key thì ra ô trống |

`FindUndrawablePlayerLabels` không thấy nhãn nào có key thì cũng ra một dòng hỏng, để test không xanh vì soát nhầm chỗ. Không khai
`FontStackPath` → `ArgumentException`.

`StorePrices.CurrencySigns` là dãy ký hiệu, `StorePrices.Samples` là 24 giá viết như store trả về. Giá viết bằng chữ Ả Rập không có trong mẫu.

## `LabelFitAudit` — câu dịch trong khung thật, không cần Play

```csharp
var audit = new LabelFitAudit(new MyLocalizationProject(), typeof(MyKeyAttribute), new Vector2(1080, 1920), 0.8f);
audit.CheckPrefabs("Assets/MyGame");
audit.CheckScenes("Assets/MyGame");
Assert.That(audit.MeasuredCount, Is.GreaterThan(0));
Assert.That(audit.Problems, Is.Empty, string.Join("\n", audit.Problems));
```

Với mỗi nhãn có key: đặt câu gốc, rồi câu của từng ngôn ngữ, vào đúng khung đó, để chính UniText co và ngắt dòng, so cỡ với câu gốc. Một key nằm ở nhiều
khung thì từng khung một kết quả: câu vừa ở popup rộng vẫn bị báo ở nút hẹp. Không lưu prefab hay scene nào; scene đang mở không đổi chữ.

| Thành viên | Ghi chú |
|---|---|
| tham số `screen` | cỡ canvas của màn **hẹp nhất** game hỗ trợ, theo đơn vị Canvas Scaler. Ngoài Play canvas không có màn hình nên khung kéo theo mép màn cần số này |
| tham số `minRatio` | câu dịch nhỏ hơn câu gốc quá tỉ lệ này thì báo |
| `MeasuredCount` | số nhãn đã đo. **Luôn kiểm lớn hơn 0** |
| `Problems` | `asset › nhãn · key · ngôn ngữ: chữ \| size 61% \| overflow \| missing č`. Cùng tên nhãn, cùng key, cùng kết quả thì chỉ ghi chỗ gặp đầu |
| `Unmeasured` | component có key mà không biết câu hiện ở nhãn nào: giữ nhiều key, hay trỏ nhiều nhãn. Các chỗ này soát bằng `LocalizationProbe` |

**Đọc kết quả:** `size` là chữ tự co, mắt nhìn ảnh không thấy được. `overflow` ở nhãn cỡ cố định chỉ nói chữ rộng hơn khung của nó, chưa chắc bị cắt hay đè
lên thứ khác: mở ảnh màn đó. Chỗ đã nhìn và nhận thì ghi vào danh sách cho phép của test, theo cả asset lẫn nhãn; ghi theo key thì khung hẹp mới của
key đó không bị báo.

**Không thấy:** câu có `{0}` được đo khi chưa điền số; chữ code đặt; key ghép lúc chạy.

### Thử câu chưa nhập

Đo vài câu ứng viên trong khung của một nhãn, kể cả nhãn do code đặt chữ, không cần Play hay sửa bảng:

```csharp
return Horcrux.Editor.UIReskin.PrefabAudit.FitProblems("Assets/MyGame/Popup.prefab", "panel/txt_info", "<câu gốc>",
    new[] { "<câu đang dùng>", "<ứng viên 1>", "<ứng viên 2>" }, 0.8f);
```

Câu đạt không ra dòng nào. Chọn giữa nhiều ứng viên cùng đạt thì cần số của mọi câu: `PrefabAudit.FitTexts` (`UIReskin.md`) trả cỡ, chữ từng dòng, từ có
bị bẻ không cho cả câu đạt; ứng viên có ký tự chưa nhập thì truyền thêm bộ font của `LocalizationFonts`.

Nhãn không tự co thì câu dài vẫn ghi `size 100%`: đọc `overflow`. Nhãn do code đặt: grep key trong code để tìm
field nhãn, rồi tìm field đó trên prefab.

## `LocalizationProbe` — chữ trên màn thật, trong Play

Cần runtime Localization của Horcrux đang chạy: công cụ đánh dấu mọi câu trong bộ nhớ bằng một ký tự không vẽ (`U+2060`), nên chữ nào trên màn
không mang dấu là chữ không đến từ bảng. Ảnh chụp cùng lượt vẫn là chữ người chơi thấy. Mở từng màn là việc của script dự án (`Probe.md` › Hợp đồng script):

```csharp
var probe = new LocalizationProbe(ILocalizationService.Service);
await probe.SwitchAsync("fr", ct);          // ngay khi service thức dậy
// … mở màn, chờ layout …
probe.Record("settings", "DebugPanel");     // bỏ chữ có đường dẫn chứa DebugPanel
probe.Save("runs/texts_fr.tsv");
```

| Thành viên | Ghi chú |
|---|---|
| `SwitchAsync(language, ct)` | đổi ngôn ngữ rồi đánh dấu. Gọi muộn thì chữ code gán một lần lúc vào màn không mang dấu, bị báo oan |
| `Record(screen, skipPaths)` | mọi UniText đang bật, kèm tỉ lệ co, tràn, ký tự thiếu. Tên màn phải giống nhau giữa các lượt ngôn ngữ |
| `Add(screen, path, text)` | một chữ không nằm trên nhãn đang hiện, như tiêu đề đọc từ config |
| `OutsideTable` | `chữ \| đường dẫn` của chữ không từ bảng; chỉ tính chữ có từ hai chữ cái liền nhau, nên số và đồng hồ không vào |
| `Save(tsv)` | một dòng mỗi chữ: màn, `bảng` hay `ngoài`, đường dẫn, chữ, vị trí trong cây, tỉ lệ co, tràn, ký tự thiếu. So bốn cột đầu của hai lượt để biết sửa code có đổi chữ người chơi thấy không |
| `CompareSizes(sourceTsv, translatedTsv, minRatio, out compared)` | so từng nhãn ở từng màn giữa lượt câu gốc và lượt một ngôn ngữ; chạy ngoài Play. Nhãn chỉ có ở một lượt thì không so: đọc `compared` để biết đã so bao nhiêu |

Màn script không mở thì không được soát: danh sách màn là của dự án, đối chiếu với `TextInventory`. Công cụ đọc `_fallback`, `_current`, `_texts`,
`LanguageChanged` của runtime bằng tên: đổi tên field thì sửa cùng lúc.

## Kiểm thử

`Tests/EditMode/TextInventoryTests.cs`: nhãn của prefab mà gốc chỉ kéo theo, nhãn đang tắt, prefab gốc của nhãn lồng, ô chuỗi theo thư mục
script, ô GUID và ô số bị bỏ. `Tests/EditMode/LocKeyAuditTests.cs`: ô key ở lớp cha, danh sách, object lồng, object `null`, kiểu chứa chính nó.
`Tests/EditMode/LocalizationAuditTests.cs`: ký tự thiếu ở bộ chữ, giá, câu và bản viết hoa; một key ở hai khung chỉ khung hẹp bị báo, cả khi nhãn tắt hay khung kéo theo
màn; ghép nhãn giữa hai lượt Play. Máy không có `arial.ttf` thì bỏ qua. `LocalizationProbe` trong Play kiểm bằng chạy thật.

## Mở rộng sau

- `LocKeyAttribute` vào runtime Horcrux (`Plans/Horcrux_Localization_Plan.md`) thì bỏ tham số `keyAttribute`.
