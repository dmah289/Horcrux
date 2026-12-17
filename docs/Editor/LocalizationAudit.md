# LocalizationAudit — chữ nào nằm trong build, ô key nào trỏ sai

Code: `Editor/Localization/TextInventory.cs`, `Editor/Localization/LocKeyAudit.cs` (assembly `com.horcrux.editor`).

Hai câu hỏi ở hai đầu của việc đưa chữ vào bảng dịch:

| Câu hỏi | Công cụ | Chạy |
|---|---|---|
| Trước khi gắn key: build mang những chữ nào, nằm ở đâu, code nào ghi đè? | `TextInventory` | eval, một lần mỗi đợt |
| Sau khi gắn: ô key nào trống hay trỏ key không có trong bảng? | `LocKeyAudit` | test EditMode của dự án, mỗi lần chạy test |

Chữ đang hiện trên màn mà không đến từ bảng: `Probe.md` › Tìm chữ viết cứng. Nhập, kiểm bản dịch: `LocalizationImport.md`.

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

## Kiểm thử

`Tests/EditMode/TextInventoryTests.cs`: nhãn của prefab mà gốc chỉ kéo theo, nhãn đang tắt, prefab gốc của nhãn lồng, ô chuỗi theo thư mục
script, ô GUID và ô số bị bỏ. `Tests/EditMode/LocKeyAuditTests.cs`: ô key ở lớp cha, danh sách, object lồng, object `null`, kiểu chứa chính nó.

## Mở rộng sau

- `LocKeyAttribute` vào runtime Horcrux (`Plans/Horcrux_Localization_Plan.md`) thì bỏ tham số `keyAttribute`.
