# Plan — `AppBackgroundEdge`: gộp Pause và Focus thành một trạng thái nền

Bản tạm: category-jam `Assets/_Game/Scripts/UI/Loading/LoadingController.cs` › `TrackBootLoadingBackground` (cờ `_isInBackground` gõ tay); hai bản Horcrux cùng cơ chế: `BootstrapService.HandleGoToBackground`, `SaveDriver.HandleOnGoToBackground`.
**Phụ thuộc:** không — gõ lúc nào cũng được, không chung file với Plan nào.
Kiểm: `bash "<horcrux>/Editor/CompileCheck/Tools~/verify.sh" --csproj com.horcrux.runtime.csproj,Horcrux.EditModeTests.csproj --tests Horcrux.EditModeTests`.

## Kịch bản

| Tình huống | Hệ làm gì | Host thấy |
|---|---|---|
| mở app: `Focus(true)` hoặc `Pause(false)` ở frame đầu | trạng thái đã là "không nền" → `TrySet(false)` trả `false` | không chạy việc "trở lại" nào |
| về Home: `Pause(true)` rồi `Focus(false)` (Android), hoặc ngược thứ tự (iOS) | tín hiệu tới trước lật sang nền, tín hiệu sau trả `false` | việc "xuống nền" chạy **một** lần |
| mở lại app: `Pause(false)` và `Focus(true)`, thứ tự nào cũng được | tín hiệu tới trước lật về, tín hiệu sau trả `false` | việc "trở lại" chạy **một** lần |
| máy chỉ bắn một trong hai tín hiệu | tín hiệu đó lật | vẫn đúng một lần — lý do phải nghe cả hai |
| hộp xin quyền, thanh thông báo (Android), Control Center (iOS): chỉ `Focus(false)` | lật sang nền | host coi là xuống nền; cần phân biệt hai ca thì không dùng lớp này |
| host chặn bằng điều kiện riêng (`!IsInitialized ||` đứng trước `TrySet`) | `TrySet` không được gọi, trạng thái không lật | lúc trở lại cũng không có "trở lại" mồ côi |

## Flow

```
Unity ──OnApplicationPause(isPaused)──┐
      ──OnApplicationFocus(hasFocus)──┤ (!hasFocus)
                                      ▼
host: BootstrapService · SaveDriver · consumer dự án
      └──TrySet(inBackground)──► AppBackgroundEdge (Runtime/Utilities/Common)
                                     IsInBackground đổi? ──true──► host chạy việc nền một lần
                                                        ──false─► host thoát
```

---

## GĐ1 — xong thì hai host Horcrux dùng chung một cạnh nền

```
BootstrapService.HandleGoToBackground ──TrySet+──┐
SaveDriver.HandleOnGoToBackground     ──TrySet+──┴──► AppBackgroundEdge+
```

**Call site 1** — `Runtime/Implementations/Foundations/Bootstrap/BootstrapService.cs`.

Thêm `using` dưới `using Horcrux.Runtime.Abstractions.Bootstrap;`:

```csharp
using Horcrux.Runtime.Abstractions.Bootstrap;
using Horcrux.Runtime.Utilities.Common;
```

Field, đoạn cũ:

```csharp
        private bool isPhaseRunning;
        private bool isInBackground;
```

Đoạn mới:

```csharp
        private readonly AppBackgroundEdge backgroundEdge = new();
        private bool isPhaseRunning;
```

› `HandleGoToBackground`, đoạn cũ:

```csharp
            if (!IsInitialized || inBackground == isInBackground)
                return;

            isInBackground = inBackground;
```

Đoạn mới (`IsInitialized` đứng trước để boot chưa xong thì không lật):

```csharp
            if (!IsInitialized || !backgroundEdge.TrySet(inBackground))
                return;
```

**Call site 2** — `Runtime/Implementations/Foundations/Persistence/SaveDriver.cs`.

Thêm `using` dưới `using Horcrux.Runtime.Abstractions.Persistence;`:

```csharp
using Horcrux.Runtime.Abstractions.Persistence;
using Horcrux.Runtime.Utilities.Common;
```

Field, đoạn cũ:

```csharp
        private bool inBackground;
```

Đoạn mới:

```csharp
        private readonly AppBackgroundEdge backgroundEdge = new();
```

› `Class Methods` › `HandleOnGoToBackground`, đoạn cũ:

```csharp
            if (isInBg == inBackground)
                return;
            
            inBackground = isInBg;
            if(inBackground)
                saveCollection.FlushAll();
```

Đoạn mới:

```csharp
            if (!backgroundEdge.TrySet(isInBg))
                return;

            if (isInBg)
                saveCollection.FlushAll();
```

**Phần được gọi** — file mới `Runtime/Utilities/Common/AppBackgroundEdge.cs`:

```csharp
namespace Horcrux.Runtime.Utilities.Common
{
    /// <summary>
    /// Folds OnApplicationPause and OnApplicationFocus into one background state. Unity fires both every trip;
    /// Pause is reliable on Android, Focus on iOS, so hosts feed both and act once.
    /// </summary>
    // Class, not struct: a struct in a readonly field flips a defensive copy, so every signal would act.
    public sealed class AppBackgroundEdge
    {
        public bool IsInBackground { get; private set; }

        /// <summary>True only when the state just flipped; the second signal of the same trip returns false.</summary>
        public bool TrySet(bool inBackground)
        {
            if (inBackground == IsInBackground)
                return false;

            IsInBackground = inBackground;
            return true;
        }
    }
}
```

`Tests/EditMode/AppBackgroundEdgeTests.cs` (agent):

| Input — chuỗi `TrySet` | Kỳ vọng — chuỗi trả về · `IsInBackground` cuối |
|---|---|
| `false` (mở app) | `false` · `false` |
| `true, true` (Pause rồi Focus cùng lượt) | `true, false` · `true` |
| `true, true, false, false` (một lượt nền trọn vẹn) | `true, false, true, false` · `false` |
| `true, false, true, false` (máy chỉ bắn một tín hiệu) | `true, true, true, true` · `false` |

---

## Chuyển dự án (agent)

| Chỗ | Đổi |
|---|---|
| category-jam `LoadingController.cs` | `_isInBackground` → field `AppBackgroundEdge`; `TrackBootLoadingBackground` chặn bằng `!_isBootLoadingTracked \|\| !edge.TrySet(inBackground)`; `HideLoading` đọc `edge.IsInBackground`. `duration` của `loading_screen` không đổi |
| `docs/Runtime/AppBackgroundEdge/` | `.md` + `.html` mới: hai tín hiệu, nền tảng nào tin tín hiệu nào, mất focus không xuống nền, cách host chặn trước `TrySet` |
| `docs/Runtime/Bootstrap/Bootstrap.md` › luồng nền, bảng quyết định (hàng gộp Pause và Focus) | trạng thái `isInBackground` → `AppBackgroundEdge`, trỏ tài liệu mới; giữ lý do vì sao hook chỉ một |
| `docs/Runtime/Persistence/Persistence.md` › bảng Flush | "cờ `inBackground` gộp focus + pause" → `AppBackgroundEdge` |
| Plan này | xoá cùng `.meta` |
| chơi thử | Debug.Log trong `OnGoToBackground` của một bước; về Home rồi mở lại trên Android và iOS → đúng một dòng `true`, một dòng `false` mỗi lượt. Cold start, về Home ~10 s lúc còn màn loading → `loading_screen end` trên DebugView không cộng ~10 s. Hỏng: hai dòng mỗi lượt, hoặc `duration` cộng thời gian nền |

## Không làm · Mở rộng sau

| | Phương án | Vì sao |
|---|---|---|
| bỏ | `struct` | field `readonly` gọi method trên bản sao phòng thủ: trạng thái không bao giờ lật, mỗi tín hiệu đều chạy việc nền — sai im lặng |
| bỏ | `MonoBehaviour` hay service tĩnh tự nghe Pause/Focus rồi phát sự kiện | phải tự `new GameObject` hoặc host kéo thêm vào mọi scene; magic method trên host là hai dòng |
| bỏ | `TryPause(bool)` / `TryFocus(bool)` thay cho `TrySet` | phép đảo `!hasFocus` là một ký tự ở host; thêm hai cửa cho cùng một trạng thái |
| bỏ | cờ phân biệt mất focus với xuống nền thật | chưa host nào cần; Unity không cho tín hiệu tin được để phân biệt trên cả hai nền tảng |
| sau | cộng dồn thời gian nằm nền (`BackgroundSeconds`) | khi có host thứ hai cần như `LoadingController`; nay chỉ một nên ở lại dự án |
