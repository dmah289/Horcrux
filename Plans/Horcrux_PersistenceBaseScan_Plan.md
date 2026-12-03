# Plan — Persistence: quét entry qua mọi bậc lớp cha

Phụ thuộc: không — gõ lúc nào cũng được, trước hay sau `Horcrux_FeatureIntro_Plan.md`, `Horcrux_Tutorial_Plan.md`, `Horcrux_Analytics_Plan.md` (Chuyển dự án nói phần chạm chúng).
Kiểm (từ gốc dự án): `bash "Assets/Horcrux/Editor/CompileCheck/Tools~/verify.sh" --csproj com.horcrux.runtime.csproj --tests Horcrux.EditModeTests`.

## Kịch bản

| Tình huống | Hệ làm gì | Caller/người chơi thấy |
|---|---|---|
| field `[MarkedPersistence]` `private` khai ở partial của `BasePersistenceDataCollection` hay ở lớp trung gian | `ScanEntries` thấy, `Setup`, nạp từ đĩa | entry chạy như field ở lớp con; trước đây bị bỏ im lặng, `Value` null, lần dùng đầu ném `NullReferenceException` |
| field `private` ấy đã có trong build cũ (bị bỏ) | lần boot đầu sau cập nhật: key chưa từng xuống đĩa → seed default, flush | dữ liệu bắt đầu lưu từ phiên này; không có gì cũ để mất |
| field `protected`, `protected internal` ở lớp cha (`lastSeenUtcSeconds`, `userSegmentState`) | thấy đúng một lần, ở bậc khai nó | như cũ |
| hai field cùng key, một ở con một ở cha | giữ field ở con, `LogError` nêu cả hai tên | như cũ: con quét trước |
| field `private` ở lớp cha có `Key` trống | `LogError` `has an empty key`, bỏ entry; `ValidateKeys` đếm vào số bị từ chối | lỗi đỏ lúc boot và khi bấm `ValidateKeys` |

## Flow

```
Initialize() / ValidateKeys()                                  BasePersistenceDataCollection(.Editor).cs
  └─ ScanEntries(into)                                         BasePersistenceDataCollection.cs
       └─ GetMarkedPersistenceFields()   (cache một lần mỗi instance)
            for type = GetType() → … → BasePersistenceDataCollection   (dừng trước ScriptableObject)
              type.GetFields(NonPublic | Instance | DeclaredOnly)
              lọc [MarkedPersistence] → danh sách, thứ tự con → cha
       └─ mỗi field: null? key trống? key trùng? → LogError, bỏ  |  hợp lệ → entries
```

## GĐ1 — xong thì khai field lưu `private` ở bất kỳ bậc nào

```
GetMarkedPersistenceFields
+ duyệt từng bậc từ type thật lên BasePersistenceDataCollection, DeclaredOnly
```

`Runtime/Abstractions/Foundations/Persistence/BasePersistenceDataCollection.cs` › `#region Class Methods` ›
`GetMarkedPersistenceFields`. Đoạn cũ:

```csharp
        private List<FieldInfo> GetMarkedPersistenceFields()
        {
            if (cachedMarkedPersistenceFields != null)
                return cachedMarkedPersistenceFields;
            
            FieldInfo[] allFields = GetType().GetFields(BindingFlags.NonPublic | BindingFlags.Instance);
            List<FieldInfo> markedPersistenceFields = new List<FieldInfo>(allFields.Length);

            for (int i = 0; i < allFields.Length; i++)
            {
                if(allFields[i].IsDefined(typeof(MarkedPersistence), false))
                    markedPersistenceFields.Add(allFields[i]);
            }
            return cachedMarkedPersistenceFields = markedPersistenceFields;
            
        }
```

Đoạn mới:

```csharp
        private List<FieldInfo> GetMarkedPersistenceFields()
        {
            if (cachedMarkedPersistenceFields != null)
                return cachedMarkedPersistenceFields;

            List<FieldInfo> markedPersistenceFields = new List<FieldInfo>();

            // Asked level by level: reflection on the derived type skips every base class's privates.
            // Derived first, so a duplicate key stays with the most derived field, as before.
            for (Type type = GetType(); type != typeof(ScriptableObject); type = type.BaseType)
            {
                // DeclaredOnly: without it, each level returns its bases' non-private fields a second time.
                FieldInfo[] declaredFields = type.GetFields(BindingFlags.NonPublic | BindingFlags.Instance | BindingFlags.DeclaredOnly);

                for (int i = 0; i < declaredFields.Length; i++)
                {
                    if (declaredFields[i].IsDefined(typeof(MarkedPersistence), false))
                        markedPersistenceFields.Add(declaredFields[i]);
                }
            }

            return cachedMarkedPersistenceFields = markedPersistenceFields;
        }
```

`Tests/EditMode/PersistenceBaseScanTests.cs` (agent; collection thử: lớp con `sealed` → lớp trung gian `abstract` mang
field `private` → `BasePersistenceDataCollection`):

| Case | Input | Kỳ vọng |
|---|---|---|
| private ở lớp cha | field `private` ở lớp trung gian, key điền; `Initialize()` | `Entries` chứa entry đó, `Value` = default, storage có key. Bản cũ: đỏ |
| không trùng | `Initialize()` | mỗi field `protected internal` của lớp gốc có đúng một entry trong `Entries` |
| key trùng con–cha | field con và field cha cùng key | `Entries` giữ entry của field con; `LogError` nêu cả hai tên |
| key trống ở cha | field `private` lớp trung gian để trống `Key`; `ValidateKeys()` | `LogError` `has an empty key`; báo 1 bị từ chối |
| phiên sau | ghi `Value`, `FlushAll()`, tạo instance mới, `Initialize()` | instance mới đọc ra giá trị vừa ghi |

## Chuyển dự án (agent)

- Viết `PersistenceBaseScanTests.cs` theo bảng trên; chạy cùng `PersistenceSeedingTests` — xanh cả hai.
- `docs/Runtime/Persistence/Persistence.md`, `.html`: bỏ hàng bẫy "Field entry `private` ở class base"; hàng
  `BasePersistenceDataCollection` ở Chữ ký: lý do `protected internal` chỉ còn "để hệ cùng assembly với tới"; mục quét field
  nói quét từng bậc lớp cha.
- Plan còn chờ gõ khai field lưu ở partial lớp gốc (`Horcrux_FeatureIntro_Plan.md`, `Horcrux_Tutorial_Plan.md`): field
  không có hệ nào khác đọc thẳng thì về `private`, xoá comment "Not private"; Plan đã gõ thì để nguyên, không đổi hành vi.
- `Agent/Memory/reuse-gate.md`: xoá khối "Field lưu chạy ở bản tạm lớp con, dời lên partial lớp gốc thì không lưu".

## Không làm · Mở rộng sau

- Quét cả field `public`: luật hiện tại giữ entry `private` để caller không gán đè tham chiếu entry; đổi là đổi hợp đồng khai báo.
- Kiểm field `private` trùng tên giữa con và cha: Unity đã từ chối serialize hai field cùng tên trong một cây kế thừa.
