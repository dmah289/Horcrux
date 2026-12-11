# Plan — RemoteConfig: giữ giá trị Inspector làm `DefaultValue`

Bản tạm: category-jam `Assets/_CategoryJam/Scripts/Config/RemoteConfig/GameRemoteConfig.LevelDifficulty.cs` › `OnEnable`, `_defaultLevelDifficulty`. Phụ thuộc: không.
Kiểm (từ gốc dự án): `bash "Assets/Horcrux/Editor/CompileCheck/Tools~/verify.sh" --csproj com.horcrux.runtime.csproj --tests Horcrux.EditModeTests`.

## Kịch bản

| Tình huống | Hệ làm gì | Caller thấy |
|---|---|---|
| chưa apply lần nào (không provider, `allowFetching` tắt) | không chụp gì | `DefaultValue` là `Value`, cùng một object |
| remote parse được | chụp `value` rồi gán bản parse | `Value` là bản remote, `DefaultValue` là bản Inspector |
| remote hỏng, cache parse được | chụp `value` rồi gán bản cache | `Value` là bản cache, `DefaultValue` là bản Inspector |
| remote hỏng, cache hỏng | không gán, không chụp | `DefaultValue` là `Value` (bản Inspector) |
| `Initialize` lần hai, remote khác lần đầu | chụp đã có thì giữ | `DefaultValue` vẫn là bản Inspector, không phải bản remote lần đầu |
| nút **Import Json** trong Editor | gán thẳng `value`, không chụp | đó là sửa giá trị Inspector: `DefaultValue` đổi theo |

## Flow

```
BaseRemoteConfigCollection.OnRemoteConfigFetched()            BaseRemoteConfigCollection.cs
  └─ RemoteConfig<T>.ApplyRemoteValue(provider)              RemoteConfig.cs
       remote OK  ⇒ CaptureDefaultValue() → value = parsed
       cache OK   ⇒ CaptureDefaultValue() → value = cachedParsed
       CaptureDefaultValue: lần đầu → defaultValue = value, isDefaultValueCaptured = true
  └─ OnRemoteConfigsApplied()  (dự án override)
       đọc variable.Value và variable.DefaultValue → ghép, vá phần hỏng bằng mặc định
```

## GĐ1 — xong thì đọc được giá trị Inspector sau khi remote ghi đè

```
RemoteConfig<T>
+ defaultValue, isDefaultValueCaptured   [NonSerialized]
+ DefaultValue
+ CaptureDefaultValue()  ← hai nhánh gán của ApplyRemoteValue
```

`Runtime/Implementations/Foundations/RemoteConfigSystem/RemoteConfig.cs` › field. Đoạn cũ:

```csharp
        [SerializeField] private string firebaseKey;
        [SerializeField] private bool allowFetching = true;
        [SerializeField] private T value;
        [NonSerialized, ShowInInspector, ReadOnly] private bool fetched;
```

Đoạn mới:

```csharp
        [SerializeField] private string firebaseKey;
        [SerializeField] private bool allowFetching = true;
        [SerializeField] private T value;
        [NonSerialized, ShowInInspector, ReadOnly] private bool fetched;
        // The Inspector value, set aside the first time a fetched or cached value replaces it.
        [NonSerialized] private T defaultValue;
        [NonSerialized] private bool isDefaultValueCaptured;
```

`RemoteConfig.cs` › property `Value`. Đoạn cũ:

```csharp
        public T Value => value;
```

Đoạn mới:

```csharp
        public T Value => value;
        /// <summary>The value set in the Inspector, even after a fetched or cached value replaced <see cref="Value"/>.</summary>
        public T DefaultValue => isDefaultValueCaptured ? defaultValue : value;
```

`RemoteConfig.cs` › `ApplyRemoteValue`, nhánh remote. Đoạn cũ:

```csharp
            if (exists && !string.IsNullOrEmpty(fetchedVal) && TryParseValueFromString(fetchedVal, out T parsed))
            {
                value = parsed;
```

Đoạn mới:

```csharp
            if (exists && !string.IsNullOrEmpty(fetchedVal) && TryParseValueFromString(fetchedVal, out T parsed))
            {
                CaptureDefaultValue();
                value = parsed;
```

`RemoteConfig.cs` › `ApplyRemoteValue`, nhánh cache + hàm mới. Đoạn cũ:

```csharp
            if(!string.IsNullOrEmpty(prefsVal) && TryParseValueFromString(prefsVal, out T cachedParsed))
                value = cachedParsed;
            else
                Debug.LogError($"Can't find remote config prefs value for key {firebaseKey} -> Using default value set on Editor");
        }
```

Đoạn mới:

```csharp
            if(!string.IsNullOrEmpty(prefsVal) && TryParseValueFromString(prefsVal, out T cachedParsed))
            {
                CaptureDefaultValue();
                value = cachedParsed;
            }
            else
                Debug.LogError($"Can't find remote config prefs value for key {firebaseKey} -> Using default value set on Editor");
        }

        // Only the first replacement still holds the Inspector value: a second Initialize must not keep a fetched value as default.
        // Every apply assigns a freshly parsed object, so the reference is enough; nothing writes into the old one.
        private void CaptureDefaultValue()
        {
            if (isDefaultValueCaptured)
                return;

            defaultValue = value;
            isDefaultValueCaptured = true;
        }
```

`Tests/EditMode/RemoteConfigDefaultValueTests.cs` (agent), `RemoteConfig<List<int>>` value `[1]`:

| Case | Input | Kỳ vọng |
|---|---|---|
| chưa apply | không gọi `ApplyRemoteValue` | `DefaultValue` cùng object với `Value`, `[1]` |
| remote | provider trả `[2]` | `Value` `[2]`, `DefaultValue` `[1]` |
| cache | provider không có key, cache `[3]` | `Value` `[3]`, `DefaultValue` `[1]` |
| cả hai hỏng | provider trả `x`, cache trống | `Value` và `DefaultValue` `[1]`; `LogError` như cũ |
| apply hai lần | `[2]` rồi `[4]` | `Value` `[4]`, `DefaultValue` `[1]` |
| `allowFetching` tắt | provider trả `[2]` | `Value` và `DefaultValue` `[1]` |

## Chuyển dự án (agent)

- `RemoteConfigDefaultValueTests.cs` theo bảng trên.
- `RemoteConfigSystem.md`, `.html`: §1 thêm `T DefaultValue` · §2 `CaptureDefaultValue()` trước hai chỗ `value =` · §5
  `Initialize()` lần hai giữ bản chụp.
- category-jam `GameRemoteConfig.LevelDifficulty.cs`: `_defaultLevelDifficulty` → `levelDifficulty.DefaultValue`, xoá `OnEnable`.

## Không làm · Mở rộng sau

- Copy sâu: apply luôn gán object mới.
- Hiện `DefaultValue` trong Inspector: chưa ai cần.
