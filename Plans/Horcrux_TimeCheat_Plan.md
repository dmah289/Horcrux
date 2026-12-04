# Plan — Cheat Time: QA dời giờ game qua `ITimeService`, vào Horcrux `Foundations/Time` và `Vendors/SRDebugger`

Bản tạm: không. Cheat cũ của category-jam (`Assets/_Core/Extension/DateTimeExtension.cs` › `OverrideTime`) bị thay ở Chuyển dự án.
**Phụ thuộc:** `Horcrux_DebugOptionsCategory_Plan.md` gõ trước — panel dựng trên `DebugOptionsCategory` và asmdef `com.horcrux.srdebugger` của Plan đó.
Kiểm (từ gốc dự án): `bash "<horcrux>/Editor/CompileCheck/Tools~/verify.sh" --csproj com.horcrux.runtime.csproj,com.horcrux.srdebugger.csproj,Assembly-CSharp.csproj --tests Horcrux.EditModeTests,Horcrux.Vendors.SRDebugger.Tests`.

## Kịch bản

| Tình huống | Hệ làm gì | QA thấy |
|---|---|---|
| mở SRDebugger › Options › Cheat Time | dựng bốn hàng đọc; panel đang mở thì báo lại mỗi giây thật | Game Time UTC, Game Time Local, Device Time UTC chạy từng giây; Offset `0` |
| gõ `3600` › Shift Game Time | offset += 3600, ghi save, flush ngay | Game Time +1 giờ, Offset `+01:00:00`, ô Shift trống |
| gõ tiếp `1d2h30m` › Shift Game Time | cộng vào offset đang có, không vào giờ thật | Offset `+1d 03:30:00` |
| gõ `-90` › Shift Game Time | offset −90 | Game Time lùi 1 phút 30 giây |
| +1 Second · -1 Second | offset ±1 | giây của Game Time nhảy ±1 |
| sau mọi lần dời | không làm gì thêm | Game Time trôi tiếp từ mốc mới |
| Reset To Device Time | offset = 0, flush | Game Time = Device Time, Offset `0` |
| dời tới 1 ngày rồi Reset | mốc chống lùi chỉ giữ giờ thiết bị | Game Time về giờ thiết bị và vẫn trôi, không đứng chờ 1 ngày |
| dời lùi | offset cộng sau mốc chống lùi | Game Time lùi đúng số gõ |
| người chơi chỉnh lùi đồng hồ máy | mốc chống lùi giữ như cũ | Game Time không lùi |
| gõ sai (`1x`, `1d30`, `1d1d`, `1.5h`, `--5`, trống) › Shift Game Time | `LogError` `[Cheat Time] "<chữ gõ>" is not a shift: type seconds (3600, -90) or units d h m s (1d2h30m).`, không ghi | Console đỏ, ô giữ chữ gõ |
| dời ra ngoài 1970..9999 | `LogError` `[TimeService]: Shifting by <n> s leaves 1970..9999; not applied.`, không ghi | Console đỏ, ô giữ chữ gõ, Offset đứng |
| bấm lệnh trước khi save nạp | `LogError` `[TimeService]: The time cheat lives in the save, which is not loaded yet.`, không ghi | Console đỏ |
| caller đọc giờ trước khi save nạp | trả giờ thiết bị, chưa cộng offset | giờ thật tới khi save nạp |
| dời rồi kill app, mở lại | offset đã flush, nạp cùng save | Game Time lệch như trước khi kill |
| panel đóng | vòng mỗi giây bỏ qua báo lại | — |

## Flow

```
  QA › SRDebugger › Options › Cheat Time       Vendors/SRDebugger/TimeCheatDebugOptions.cs        Foundations/Time/TimeService.Debug.cs              save collection
  ├─ gõ ô Shift ──► _typedShift
  ├─ Shift Game Time ──► DurationText.TryParseSeconds ──sai──► LogError, giữ chữ
  │                                  └─đúng──► ITimeCheat.TryAddCheatOffset(s) ──► save chưa nạp? LogError
  │                                                                            ├─► now + s ngoài 1970..9999? LogError
  │                                                                            └─► cheatOffsetSeconds += s; FlushNow ──────► PlayerPrefs, cùng save
  ├─ +1 Second / -1 Second ──► TryAddCheatOffset(±1)
  ├─ Reset To Device Time ──► ResetCheatOffset ──► cheatOffsetSeconds = 0; FlushNow
  └─ mỗi lệnh, và mỗi giây khi panel mở ──► DebugOptionsCategory.RefreshRows ──► hàng đọc UtcNowUnix, CheatOffsetSeconds, DurationText.FormatSigned

  mọi caller giờ game ──► ITimeService.UtcNowUnix (TimeService.cs) = max(device, lastSeenUtcSeconds) + cheatOffsetSeconds     save chưa nạp: device
                                                                    └─ lastSeenUtcSeconds ← device khi device ≥ mốc + 60
```

## Thuật toán

```
now    = max(device, guard) + offset          guard ← device khi device ≥ guard + 60;  save chưa nạp: now = device
shift  : 0 ≤ now + s ≤ 253402300799 (9999-12-31 23:59:59 UTC)  ⇔  ¬(s > Max − now ∨ s < −now)  → offset += s
reset  : offset = 0
```

- `guard` chỉ nhận giờ thiết bị: cộng offset vào guard thì dời tới rồi Reset làm giờ game đứng tới khi đồng hồ thật đuổi kịp.
- So bằng khoảng cách tới biên: `now + s` tự nó tràn `long` khi `s` lớn.

Cú pháp ô Shift (bỏ dấu cách, không phân biệt hoa thường):

```
text := sign? ( digits | (digits unit)+ )      sign := + | -     unit := d | h | m | s, mỗi unit tối đa một lần, thứ tự tuỳ
```

Từ chối: số trần sau unit (`1d30`) · unit lặp (`1d1d`) · unit không số · ký tự lạ (`1.5h`) · dấu thứ hai (`--5`, `1d-2h`) · tràn `long`.
Bản mẫu Python, so với bộ đoán regex trên mọi chuỗi ≤ 5 ký tự của `019dhmsD-+ x`: 271 453 chuỗi, 0 lệch; đối chứng bỏ dấu, bỏ kiểm unit lặp, nhận số trần sau unit đỏ 1 060, 882, 5 076 chuỗi.

## GĐ1 — xong thì QA đọc giờ game, giờ thiết bị, offset; dời ±1 giây và về giờ thật

```
+ TimeCheatDebugOptions ──► DebugOptionsCategory · ITimeService.UtcNowUnix · ITimeCheat · DurationText.FormatSigned
+ ITimeCheat ◄── TimeService (+ partial TimeService.Debug.cs) ──► + cheatOffsetSeconds (BasePersistenceDataCollection.TimeService.cs)
  TimeService.UtcNowUnix ──► + cộng cheatOffsetSeconds
```

| Member | Caller |
|---|---|
| `ITimeCheat.CheatOffsetSeconds` | hàng Offset |
| `ITimeCheat.TryAddCheatOffset` | +1 Second, -1 Second |
| `ITimeCheat.ResetCheatOffset` | Reset To Device Time |
| `BasePersistenceDataCollection.CheatOffsetSeconds` | `UtcNowUnix`, `TimeService.Debug` |
| `DurationText.FormatSigned` | hàng Offset, test |

`Vendors/SRDebugger/TimeCheatDebugOptions.cs` — file mới:

```csharp
using System;
using System.Globalization;
using System.Threading;
using Cysharp.Threading.Tasks;
using Horcrux.Runtime.Abstractions.Time;
using Sisus.Init;

namespace Horcrux.Vendors.SRDebugger
{
    /// <summary>
    /// SRDebugger category "Cheat Time": shows game and device time, shifts game time through ITimeCheat. Game time keeps
    /// flowing after every shift.
    /// </summary>
    public sealed class TimeCheatDebugOptions : MonoBehaviour<ITimeService, ITimeCheat>
    {
        private const string Category = "Cheat Time";
        private const string TimeFormat = "yyyy-MM-dd HH:mm:ss ddd";

        private ITimeService _time;
        private ITimeCheat _cheat;
        private DebugOptionsCategory _options;

        #region Unity Callbacks

        protected override void OnAwake()
        {
            _options = new DebugOptionsCategory(Category);
            _options.AddRow("Game Time UTC", () => FormatUtc(_time.UtcNowUnix));
            _options.AddRow("Game Time Local", () => FormatLocal(_time.UtcNowUnix));
            _options.AddRow("Device Time UTC", () => FormatUtc(DateTimeOffset.UtcNow.ToUnixTimeSeconds()));
            _options.AddRow("Offset", () => DurationText.FormatSigned(_cheat.CheatOffsetSeconds));
            _options.AddCommand("+1 Second", () => _cheat.TryAddCheatOffset(1));
            _options.AddCommand("-1 Second", () => _cheat.TryAddCheatOffset(-1));
            _options.AddCommand("Reset To Device Time", _cheat.ResetCheatOffset);
            _options.Attach();

            RefreshEverySecondAsync(destroyCancellationToken).Forget();
        }

        private void OnDestroy() => _options?.Detach();

        #endregion

        #region Class Methods

        // SRDebugger re-reads rows only when told, and the clock rows change every second.
        private async UniTaskVoid RefreshEverySecondAsync(CancellationToken ct)
        {
            while (!ct.IsCancellationRequested)
            {
                await UniTask.Delay(1000, DelayType.Realtime, cancellationToken: ct);

                // Hidden panel: nothing to redraw, skip formatting four strings.
                if (SRDebug.Instance is { IsDebugPanelVisible: true })
                    _options.RefreshRows();
            }
        }

        private static string FormatUtc(long unix) =>
            DateTimeOffset.FromUnixTimeSeconds(unix).ToString(TimeFormat, CultureInfo.InvariantCulture);

        private static string FormatLocal(long unix) =>
            DateTimeOffset.FromUnixTimeSeconds(unix).ToLocalTime().ToString(TimeFormat, CultureInfo.InvariantCulture);

        #endregion

        #region DI

        protected override void Init(ITimeService time, ITimeCheat cheat)
        {
            _time = time;
            _cheat = cheat;
        }

        #endregion
    }
}
```

`Vendors/SRDebugger/DurationText.cs` — file mới:

```csharp
namespace Horcrux.Vendors.SRDebugger
{
    /// <summary>Signed second counts as the short text QA reads: "+1d 02:03:04", "-00:01:30", "0".</summary>
    internal static class DurationText
    {
        private const long DaySeconds = 86400;

        public static string FormatSigned(long seconds)
        {
            if (seconds == 0)
                return "0";

            char sign = seconds < 0 ? '-' : '+';
            // Abs throws only on long.MinValue; the time cheat caps offsets near ±2.5e11.
            long abs = System.Math.Abs(seconds);
            long days = abs / DaySeconds;
            long rest = abs % DaySeconds;
            string clock = $"{rest / 3600:00}:{rest / 60 % 60:00}:{rest % 60:00}";
            return days > 0 ? $"{sign}{days}d {clock}" : $"{sign}{clock}";
        }
    }
}
```

`Vendors/SRDebugger/com.horcrux.srdebugger.asmdef` › `references`:

```json
        "StompyRobot.SRDebugger",
        "StompyRobot.SRF"
```

→

```json
        "StompyRobot.SRDebugger",
        "StompyRobot.SRF",
        "com.horcrux.runtime",
        "InitArgs",
        "UniTask"
```

`Runtime/Abstractions/Foundations/Time/ITimeCheat.cs` — file mới:

```csharp
namespace Horcrux.Runtime.Abstractions.Time
{
    /// <summary>
    /// QA shift of game time: ITimeService.UtcNowUnix returns the rollback-guarded device time plus this offset. The offset
    /// lives in the save and applies once the save is loaded.
    /// </summary>
    public interface ITimeCheat : IService<ITimeCheat>
    {
        long CheatOffsetSeconds { get; }

        /// <summary>Adds to the current offset. False, with an error log, before the save loads or past 1970..9999.</summary>
        bool TryAddCheatOffset(long seconds);

        void ResetCheatOffset();
    }
}
```

`Runtime/Implementations/Foundations/Time/TimeService.cs` › khai báo class:

```csharp
    [Service(typeof(ITimeService), FindFromScene = true)]
    public class TimeService : MonoBehaviour<BasePersistenceDataCollection>, ITimeService
```

→

```csharp
    [Service(typeof(ITimeService), typeof(ITimeCheat), FindFromScene = true)]
    public partial class TimeService : MonoBehaviour<BasePersistenceDataCollection>, ITimeService, ITimeCheat
```

`TimeService.cs` › `UtcNowUnix` › dòng `return`:

```csharp
                return Math.Max(device, guard);
```

→

```csharp
                // The guard keeps device time, never cheated time: a forward cheat then a reset must not freeze the clock.
                return Math.Max(device, guard) + saveCollection.CheatOffsetSeconds;
```

`Runtime/Implementations/Foundations/Time/TimeService.Debug.cs` — file mới:

```csharp
using Horcrux.Runtime.Abstractions.Persistence;
using UnityEngine;

namespace Horcrux.Runtime.Implementations.Time
{
    public partial class TimeService
    {
        // DateTimeOffset.MaxValue as Unix seconds: 9999-12-31 23:59:59 UTC.
        private const long MaxUnixSeconds = 253402300799;

        #region API

        public long CheatOffsetSeconds => saveCollection.IsInitialized ? saveCollection.CheatOffsetSeconds : 0;

        public bool TryAddCheatOffset(long seconds)
        {
            if (!IsCheatWritable())
                return false;

            long now = UtcNowUnix;

            // Compared as distances to the bounds: now + seconds itself overflows on a huge input.
            if (seconds > MaxUnixSeconds - now || seconds < -now)
            {
                Debug.LogError($"[TimeService]: Shifting by {seconds} s leaves 1970..9999; not applied.", this);
                return false;
            }

            WriteCheatOffset(saveCollection.CheatOffsetSeconds + seconds);
            return true;
        }

        public void ResetCheatOffset()
        {
            if (IsCheatWritable())
                WriteCheatOffset(0);
        }

        #endregion

        #region Class Methods

        // Before the save loads the stored offset is unknown: a write now would be overwritten by the load.
        private bool IsCheatWritable()
        {
            if (saveCollection.IsInitialized)
                return true;

            Debug.LogError("[TimeService]: The time cheat lives in the save, which is not loaded yet.", this);
            return false;
        }

        private void WriteCheatOffset(long offset)
        {
            PersistenceDataEntry<long> entry = saveCollection.CheatOffsetSeconds;
            entry.Value = offset;
            // On disk now: QA kills the app right after a shift to test what boot does at the new time.
            entry.FlushNow();
        }

        #endregion
    }
}
```

`Runtime/Abstractions/Foundations/Persistence/BasePersistenceDataCollection.TimeService.cs` — thêm field và property:

```csharp
        [Splitter("Time Service")]
        [MarkedPersistence, SerializeField]
        protected internal PersistenceDataEntry<long> lastSeenUtcSeconds;

        // protected internal, not private: the scan reflects on the project's subclass and misses private base fields.
        [MarkedPersistence, SerializeField]
        protected internal PersistenceDataEntry<long> cheatOffsetSeconds;

        public PersistenceDataEntry<long> LastSeenUtcSeconds  => lastSeenUtcSeconds;
        public PersistenceDataEntry<long> CheatOffsetSeconds => cheatOffsetSeconds;
```

**Editor setup**

1. Asset collection save của dự án → nhóm **Time Service** → `Cheat Offset Seconds` → ô **Key** điền chuỗi tự đặt, ví dụ `cheat_offset_seconds`; **Default Value** `0` → bấm **Validate Keys**. Thiếu key: lúc `Initialize` Console báo `[PersistenceDataCollection]: Field 'cheatOffsetSeconds' has an empty key.`; dời vẫn đổi giờ trong phiên nhưng `FlushNow` báo `[PersistenceDataCollection]: No collection owns`, mở lại app offset về 0.
2. Scene giữ các category cheat → GameObject → Add Component `TimeCheatDebugOptions` → ô **Time Service**, **Time Cheat** để **Service**. Thiếu: không có category Cheat Time, không log.
3. `TimeService` đặt như `docs/Runtime/TimeSystem/TimeSystem.md` › Trước khi chạy; `ITimeCheat` đăng ký cùng component, không thêm bước.

**Test** (agent viết):

`Tests/EditMode/Vendors/SRDebugger/DurationTextTests.cs` (`Horcrux.Vendors.SRDebugger.Tests`) — `FormatSigned`:

| Input | Kỳ vọng |
|---|---|
| 0 | `0` |
| 59 · −59 | `+00:00:59` · `-00:00:59` |
| 3600 | `+01:00:00` |
| 86399 · 86400 | `+23:59:59` · `+1d 00:00:00` |
| −93600 | `-1d 02:00:00` |
| 95404 | `+1d 02:30:04` |

`Tests/EditMode/TimeCheatTests.cs` (`Horcrux.EditModeTests`, thêm reference `InitArgs`) — `TimeService` trên collection thử, đọc so với `DateTimeOffset.UtcNow` (lệch ≤ 1 giây do đổi giây giữa hai lần đọc):

| Case | Kỳ vọng |
|---|---|
| chưa `Initialize`, `TryAddCheatOffset(60)` | `false`, `LogError` "not loaded yet", `CheatOffsetSeconds` 0, `UtcNowUnix` ≈ device |
| `TryAddCheatOffset(3600)` rồi `(-60)` | `true` hai lần, offset 3540, `UtcNowUnix` ≈ device + 3540 |
| `TryAddCheatOffset(3600)` | kho lưu có payload `3600` ngay sau lệnh. Đối chứng: bỏ `FlushNow` → đỏ |
| `TryAddCheatOffset(253402300799)` | `false`, `LogError` "leaves 1970..9999", offset giữ |
| `TryAddCheatOffset(-(device + 10))` | `false`, offset giữ |
| `TryAddCheatOffset(long.MaxValue)` · `(long.MinValue + 1)` | `false`, không ném |
| `TryAddCheatOffset(86400)`, `ResetCheatOffset` | offset 0, `LastSeenUtcSeconds` ≤ device + 60, `UtcNowUnix` ≈ device. Đối chứng: guard nhận giờ đã cộng offset → đỏ |

`Tests/EditMode/PersistenceSeedingTests.cs` › `SetUp`: thêm key cho `cheatOffsetSeconds` cạnh `lastSeenUtcSeconds` (thiếu thì `ScanEntries` log lỗi, mọi test seeding đỏ).

## GĐ2 — xong thì QA gõ số giây hay `1d2h30m` để dời, cộng dồn

```
+ ô Shift, nút Shift Game Time ──► + DurationText.TryParseSeconds ──► ITimeCheat.TryAddCheatOffset
```

`TimeCheatDebugOptions.cs` › `using`:

```csharp
using Sisus.Init;
using UnityEngine;
```

`TimeCheatDebugOptions.cs` › field, dưới `_options`:

```csharp
        private DebugOptionsCategory _options;
        // Same instance until QA types or a shift lands: the text field redraws on a new reference, so the 1 s refresh
        // leaves half-typed text alone.
        private string _typedShift = "";
```

`TimeCheatDebugOptions.cs` › `OnAwake`, sau hàng Offset:

```csharp
            _options.AddRow("Offset", () => DurationText.FormatSigned(_cheat.CheatOffsetSeconds));
            _options.AddInput("Shift (3600, -90, 1d2h30m)", () => _typedShift, value => _typedShift = value);
            _options.AddCommand("Shift Game Time", ShiftByTypedText);
            _options.AddCommand("+1 Second", () => _cheat.TryAddCheatOffset(1));
```

`TimeCheatDebugOptions.cs` › region Class Methods, trước `FormatUtc`:

```csharp
        private void ShiftByTypedText()
        {
            if (!DurationText.TryParseSeconds(_typedShift, out long seconds))
            {
                Debug.LogError($"[{Category}] \"{_typedShift}\" is not a shift: " +
                               "type seconds (3600, -90) or units d h m s (1d2h30m).", this);
                return;
            }

            // A refused shift keeps the text so QA can fix the typo.
            if (_cheat.TryAddCheatOffset(seconds))
                _typedShift = "";
        }

        private static string FormatUtc(long unix) =>
```

`DurationText.cs` › `<summary>` của class:

```csharp
    /// <summary>Signed second counts as the short text QA reads: "+1d 02:03:04", "-00:01:30", "0".</summary>
```

→

```csharp
    /// <summary>Signed second counts to and from the short text QA reads and types: "+1d 02:03:04", "1d2h30m", "-90".</summary>
```

`DurationText.cs` › hằng:

```csharp
        private const long DaySeconds = 86400;
        private const string Units = "dhms";
        private static readonly long[] UnitSeconds = { DaySeconds, 3600, 60, 1 };
```

`DurationText.cs` › sau `FormatSigned`:

```csharp
        /// <summary>
        /// Bare seconds ("3600", "-90") or units d h m s, any order, each once ("1d2h30m", "-1d 2h"). A leading sign covers
        /// the whole text. False on anything else, overflow included.
        /// </summary>
        public static bool TryParseSeconds(string text, out long seconds)
        {
            seconds = 0;

            if (string.IsNullOrWhiteSpace(text))
                return false;

            string body = text.Replace(" ", "").ToLowerInvariant();
            bool isNegative = body[0] == '-';

            if (body[0] == '-' || body[0] == '+')
                body = body.Substring(1);

            if (body.Length == 0)
                return false;

            long total = 0;
            long number = 0;
            bool hasPendingDigits = false;
            int usedUnits = 0;

            try
            {
                checked
                {
                    foreach (char c in body)
                    {
                        if (c >= '0' && c <= '9')
                        {
                            number = number * 10 + (c - '0');
                            hasPendingDigits = true;
                            continue;
                        }

                        int unit = Units.IndexOf(c);

                        // A repeated unit ("1d1d") is a typo, not a sum.
                        if (unit < 0 || !hasPendingDigits || (usedUnits & (1 << unit)) != 0)
                            return false;

                        usedUnits |= 1 << unit;
                        total += number * UnitSeconds[unit];
                        number = 0;
                        hasPendingDigits = false;
                    }
                }
            }
            catch (System.OverflowException)
            {
                return false;
            }

            if (hasPendingDigits)
            {
                // Bare digits mean seconds only on their own: "1d30" is a typo, not 1 day 30 seconds.
                if (usedUnits != 0)
                    return false;

                total = number;
            }

            seconds = isNegative ? -total : total;
            return true;
        }
```

**Test** (agent viết) — `DurationTextTests.cs` › `TryParseSeconds`:

| Input | Kỳ vọng |
|---|---|
| `3600` · `-90` · `+5` | 3600 · −90 · 5. Đối chứng: bỏ dấu khỏi kết quả → `-90` ra 90 |
| `1d2h30m` · `2h1d` · `-1d2h` | 95400 · 93600 · −93600 |
| `1d 2h` · `1D` · `90s` | 93600 · 86400 · 90 |
| `9223372036854775807` · `106751991167300d` | `long.MaxValue` · 9223372036854720000 |
| `9223372036854775808` · `106751991167301d` · `99999999999999999999` | `false` (tràn) |
| `null` · `""` · `" "` · `-` · `d` | `false` |
| `1x` · `1.5h` · `--5` · `1d-2h` | `false` |
| `1d30` | `false`. Đối chứng: nhận số trần sau unit → 86430 |
| `1d1d` | `false`. Đối chứng: bỏ kiểm unit lặp → 172800 |

## Chuyển dự án (agent)

| Chỗ | Đổi |
|---|---|
| `Assets/_Core/Extension/DateTimeExtension.cs` | `Now` → `DateTimeOffset.FromUnixTimeSeconds(ITimeService.Service.UtcNowUnix).UtcDateTime` · `LocalTime` → `Now.ToLocalTime()` · bỏ `OverrideTime`, `ClearOverrideTime`, `IsUseTimeCheatInGame`, `GetOverrideDateTime`, `GetOverrideLocal`, KPrefs `override_date_time`, `use_time_cheat_ingame` · `IsNotUseServerTime`, `ServerTime*` giữ hay bỏ theo grep caller |
| đọc giờ game | `DateTime.Now` → `DateTimeExtension.LocalTime`, `DateTime.UtcNow` → `DateTimeExtension.Now`, **giữ loại giờ** (save đang lưu giờ địa phương thì vẫn địa phương): `LiveSystem_Manager` (hồi mạng), `PersistentData` (mạng vô hạn, lịch sử chơi 7 ngày), `UpdateListenersMgr` (thời gian offline), `TimeDetector` (sang ngày, phút, tuần), `EconomyCheatDebugOptions` (Set Live); `FreeSlotBox`, `ReviveManager` đã qua `DateTimeExtension.Now` |
| giữ giờ thật | `PurchaseHistory`, `PendingPurchaseManager`, đo thời gian tải ở `MainController`, Zego, Firebase, Adjust, `PlayerDataParserSample` |
| thứ tự boot | mỗi chỗ vừa chuyển đọc giờ sau khi `SaveBootstep` nạp save; chỗ nào đọc trước thì ghi vào tài liệu (thấy giờ thật) |
| `GamePersistenceDataCollection.asset` | key `cheat_offset_seconds` |
| `Launcher.unity` | GameObject `TimeService` (`FindFromScene` không thấy scene `Service.unity` nạp bằng Addressables) |
| `Service.unity` | `TimeCheatDebugOptions` cạnh các category cheat |
| `docs/Runtime/TimeSystem/TimeSystem.md`, `.html` | API `ITimeCheat`, công thức offset, Trước khi chạy bước key và panel, bẫy "đọc giờ trước khi save nạp thấy giờ thật" |
| `docs/Runtime/LiveOpsHost/LiveOpsHost.md`, `.html` | bỏ "hook cheat-time" khỏi phần để sau |
| grep | dự án không còn `OverrideTime`, `use_time_cheat_ingame`; `verify.sh` xanh |
| Plan này | xoá cùng `.meta` |
| chơi thử | theo bảng Kịch bản, thêm: Shift `3600` khi đang hồi mạng → mạng hồi đủ mốc · Shift `1d` → sang ngày mới (`TimeDetector`), mốc lịch sử chơi dời · mạng vô hạn hết hạn đúng giờ game · Reset rồi kill app → mở lại giờ thật; hỏng: Offset đổi mà mạng không hồi (chỗ còn đọc `DateTime.Now`) |

## Không làm · Mở rộng sau

| | Phương án | Vì sao |
|---|---|---|
| bỏ | nút đóng băng đồng hồ | developer không chọn; dời ±1 giây đủ cho kịch bản mốc giây |
| bỏ | offset ở key riêng ngoài save, đọc được trước khi save nạp | developer chọn lưu cùng save; giá: caller đọc giờ trước khi save nạp thấy giờ thật |
| bỏ | guard ghi giờ đã cộng offset | dời tới rồi Reset thì giờ game đứng tới khi đồng hồ thật đuổi kịp |
| bỏ | cheat áp vào tracking, IAP, SDK, đo thời gian tải | số cheat lẫn vào số liệu không lọc ra được; giao dịch mang giờ thật |
| bỏ | kẹp offset vào 1970..9999 | kẹp im lặng làm QA tưởng đã dời đúng số vừa gõ |
| bỏ | `#if` bọc cheat khỏi bản phát hành | QA kiểm bản người chơi cầm |
| bỏ | lệnh dời viết trong panel | lệnh và cửa ghi save thuộc hệ; panel chỉ nối |
| bỏ | hiện offset bằng `CountdownFormatter` | nó hiện tối đa hai đơn vị và kẹp về 0; offset cần dấu và đủ giây |
| bỏ | sự kiện "offset đổi" | chưa caller nào nghe; caller đọc giờ mỗi lần dùng |
| sau | giờ server: `max(device, guard) + serverDelta + offset` | khi dự án có nguồn giờ server |
| sau | độ chính xác dưới một giây | khi có kịch bản cần |
| sau | `DurationText` sang `Utilities/` | khi có người gọi thứ hai ngoài panel |
