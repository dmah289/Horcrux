# Plan — Analytics: một cửa ghi từ event tới SDK, giữ đủ ACID

Nguồn: hệ tracking của category-jam (`Assets/_Modules/Tracking/`, kịch bản đã chạy trên máy thật); Plan này chỉ dựng Horcrux, chuyển dự án là việc riêng.
**Phụ thuộc:** `Horcrux_AppBackgroundEdge_Plan.md` gõ trước (GĐ2 dùng `AppBackgroundEdge`); không chung file với Plan nào.
Kiểm: `bash "<horcrux>/Editor/CompileCheck/Tools~/verify.sh" --csproj com.horcrux.runtime.csproj,com.horcrux.firebase.analytics.csproj,Horcrux.EditModeTests.csproj --tests Horcrux.EditModeTests`; hàng *(PlayMode)* chạy trong Test Runner.

## Kịch bản

| Tình huống | Hệ làm gì | Caller thấy |
|---|---|---|
| game gọi `new MyEvent(…).Track()` | kiểm tên, tham số; chụp giá trị vào slot | sink nhận ở cuối frame, giá trị lúc Track |
| nhiều event trong một frame | xếp hàng theo thứ tự Track | một lần flush gửi hết, đúng thứ tự |
| tên, key sai hợp đồng: ký tự ngoài `[A-Za-z0-9_]`, không mở bằng chữ, tiền tố `firebase_` `google_` `ga_`, dài quá 40 | từ chối cả event | không gì lên dashboard; `LogError` nói luật nào |
| tham số sai hợp đồng: quá 25, key trùng, text null hay dài quá 100, số NaN/vô cực | từ chối cả event, không cắt cụt | như trên |
| nhãn (nơi nhận, nguồn) ghi bằng enum của dự án | ghi tên member, bỏ `_` đầu (`_in` → `in`) | mọi chỗ gửi một kịch bản dùng một member, không lệch thành hai chữ |
| nhãn là số ép sang enum, không phải member đã khai | từ chối cả event | `LogError` nêu giá trị và kiểu enum |
| event nhiều action (nhận, dùng, mở khoá), spec khai khoá riêng mỗi action | mỗi action một struct cùng `Name`, khoá bắt buộc nằm ở constructor | action thiếu khoá thì không biên dịch; test so nguyên dòng nên khoá cố ý không có cũng được kiểm |
| SDK bên thứ ba tự gửi event lên cùng backend (doanh thu quảng cáo, vòng đời quảng cáo) | không qua cửa ghi: không filter, không kiểm hợp đồng, không recorder, không echo | tên, khoá theo SDK; lệch spec chỉ sửa ở SDK. Tài liệu tracking của dự án giữ bảng *event → SDK gửi → file* để QA báo thiếu khoá biết ngay không phải code game |
| một tên event hai bên gửi: SDK gửi vài action, game gửi action SDK không có | struct của game chỉ khai action game sở hữu, cùng `Name` | tài liệu tracking của dự án ghi mỗi action ai gửi; sửa khoá của action nào thì biết sửa ở game hay chờ SDK |
| `WriteParameters` ném giữa chừng | bỏ nháp, slot không bị chiếm | `LogError` + exception; event sau không hỏng |
| state nguồn đổi sau Track, trước flush | bản ghi đã chụp | dashboard có giá trị lúc xảy ra |
| Track, `SetUserId` từ thread khác (callback SDK) | từ chối | `LogError`; callback phải về main thread trước |
| Track khi sink đang khởi tạo | giữ trong hàng | gửi ở frame sink sẵn sàng |
| hàng event thường đầy (64) | bỏ event mới nhất | `LogWarning` kèm số event bỏ, một dòng mỗi flush |
| sink không dùng được cả phiên (Firebase thiếu dependency) | bỏ event thường; giữ event Durable | một `LogWarning` mỗi phiên |
| sink ném khi gửi một event | bỏ event đó | `LogError`; event còn lại vẫn đi |
| sink gọi Track ngay trong lúc gửi | xếp sau lượt đang chạy | đi ở flush sau |
| scene thiếu `AnalyticsService` | — | `LogError` mỗi Track, kèm tên event |
| filter của dự án chặn tên | bỏ ở Track | không gì lên dashboard; lần chặn đầu mỗi phiên một `LogWarning` nêu filter và tên, mọi build; build debug thêm `dropped <tên> — filter` mỗi event |
| build debug (Editor, development build) gửi event tới sink | log một dòng `[Analytics]: sent` cùng dạng dòng recorder | đọc event trên máy từ logcat, không cần DebugView; build phát hành không log |
| app xuống nền | flush ngay, đồng hồ phiên dừng | event đã Track tới SDK trước khi OS có thể giết app |
| app chết trước flush cuối frame | event thường trong RAM mất | mất tối đa một frame event thường |
| event `AwaitUserId` khi chưa có user id | giữ trong hàng | đi sau dòng user id; event khác không bị chặn |
| chuỗi event có thứ tự (bắt đầu rồi chuyển) mà chỉ event đầu `AwaitUserId` | event sau không bị giữ | event sau tới trước event đầu: event cùng chuỗi cùng có hoặc cùng không có `AwaitUserId` |
| user id không tới sau `userIdWaitSeconds` (hiện 10 s) thời gian thực | hết chờ | event đang giữ đi không kèm user id |
| user id tới sau khi hết chờ | gửi ở flush kế | event từ đó mang user id; nguồn id của dự án không tự đếm hạn, có id lúc nào gọi `SetUserId` lúc đó |
| `SetUserId` null, rỗng, dài quá 256 | từ chối | `LogError`; event giữ tiếp tục chờ |
| tên event hay user property sink giữ riêng (`session_start`, `user_id`) | từ chối | `LogError`; sink vốn bỏ im lặng; user id đi qua `SetUserId` |
| `SetUserProperty` | gửi ở flush kế, trước mọi event trong hàng | mọi event của flush đó mang property mới, kể cả event Track trước lời gọi |
| event `Durable` | ghi đĩa trước khi Track trả về | sống qua app chết |
| dự án đặt cờ "đã gửi" trong save rồi Track `Durable` trong cùng đoạn đồng bộ | một lượt ghi đĩa mang cả cờ lẫn event | không có cờ bật mà event mất |
| app chết sau khi giao SDK, trước khi journal xoá bản ghi | phiên sau gửi lại | trùng tối đa các event Durable của flush cuối — ít nhất một lần |
| phiên sau mở | nạp journal, xếp bản ghi lên đầu hàng | event bù đi trước event phiên mới, mang thời điểm gửi lại |
| Track `Durable` trước khi journal gắn | ở RAM, ghi đĩa lúc gắn | chết trước lúc gắn thì mất |
| event một lần `Durable \| AwaitUserId`, app chết trước khi có user id | journal giữ bản ghi kèm cả hai cờ | phiên sau nạp lên đầu hàng, giữ tới user id của phiên đó hoặc hết chờ, rồi mới gửi |
| hàng Durable đầy (16) | bỏ event mới nhất | `LogError` kèm tên event |
| journal của build cũ trái hợp đồng hiện tại | bỏ bản ghi đó | `LogError` mỗi bản ghi; bản ghi khác vẫn về |
| bước journal chạy trước khi save nạp xong | không gắn | `LogError` chỉ ra Order |
| thoát app sau khi save đã đóng | journal không cập nhật | event Durable vừa gửi đi lại ở phiên sau |
| đo thời lượng bằng `Clock.Now` qua một lượt nền | trừ thời gian nền | thời lượng chỉ tính lúc người chơi có thể chơi |
| `Clock.Pause()` lúc quảng cáo, trùng lượt nền | một khoảng đóng băng | không trừ hai lần |
| `Clock.Resume()` thừa | bỏ qua | `LogError` |
| lối mở gọi `Request`, màn gửi show sau đó (chờ anim, trễ) | màn `Open` dùng yêu cầu rồi xoá | show mang ngữ cảnh của lối mở, không bị mặc định của màn đè |
| màn tự mở, không lối nào đặt | `Open(mặc định)` dùng mặc định | show mang mặc định của màn |
| màn chỉ mở qua lối mở mà không lối nào đặt | `Open()` không có yêu cầu | `LogError`; event mang ngữ cảnh rỗng, không mang của lần trước |
| lối mở đặt mà màn không mở (đã mở sẵn, bị chặn) | lối mở gọi `DiscardRequest` | lần mở sau không mang ngữ cảnh cũ |
| event sau show (bấm, kết quả về sau khi màn đóng) | đọc `Current` lúc màn mở, `Last` sau khi đóng | mang ngữ cảnh của đúng lần mở đó |
| màn gửi end lúc đóng (vd. từ `OnDisable`) khi `Close` trả true | `Close` trả true một lần cho mỗi lần mở, kèm ngữ cảnh lần đó | end đi đúng một lần, cùng ngữ cảnh với show; đóng khi chưa mở không gửi gì |
| phần UI dùng lại (nút đóng, nút mở cửa hàng) lồng trong nhiều màn | `UiContext.TryResolve` lấy `IUiContextSource` gần nhất phía trên | event mang ngữ cảnh của màn đang chứa, không của màn gắn đầu tiên |
| màn có popup con, cả hai khai ngữ cảnh | nguồn gần nhất thắng | phần UI trong popup con mang ngữ cảnh popup con |
| màn đổi ngữ cảnh theo trạng thái (tab) | `Context` đọc trạng thái lúc gọi | event mang tab đang đứng lúc bấm |
| cú bấm làm đổi tab, đóng màn | phản hồi click, gồm analytics, chạy trước handler | event mang màn lúc bấm, không màn sau handler |
| phần UI không nằm dưới màn nào khai ngữ cảnh | `TryResolve` trả false, `default` | caller `LogError`; test prefab của dự án đỏ trước khi lên máy |

## Flow

```
game ──new E(…).Track()──► AnalyticsEventExtensions ──TryGet──► IAnalyticsService
                                                                     │
AnalyticsService  (Implementations/Foundations/Analytics, DontDestroyOnLoad)
 ├─ Track(in evt) ─► AnalyticsPipeline.Track ─ filter ─ CheckName ─ quota ─ WriteParameters(AnalyticsWriter) ─ Commit
 │                                             (AnalyticsContract)                                  │ Durable
 ├─ ScheduleFlush ─ LastPostLateUpdate ─► Flush ─ SendUserState ─ Send(slot) ─► IAnalyticsSink      ▼
 │        build debug: Send, bỏ ở filter · hàng đầy · sink hỏng ─► Debug.Log (AnalyticsLine)
 ├─ OnApplicationPause/Focus ─► AppBackgroundEdge ─► Clock.SetInBackground · Flush     IAnalyticsJournal.Save
 ├─ SetUserId / SetUserProperty ─► pipeline (chờ) ─► Flush                                          │
 ├─ EndUserIdWaitAsync (userIdWaitSeconds, realtime) ─► EndUserIdWait                               ▼
 └─ Clock ─► SessionClock (Utilities/Common)              AnalyticsJournalBootStep (Implementations/Composites)
                                                              └─► BasePersistenceDataCollection.FlushAll
boot: AnalyticsJournalBootStep.InitializeAsync ─► AttachJournal ─► Load ─► RestoreRecord ─► đầu hàng
lối mở, màn (dự án) ──Request · Open · Close──► OpenContext<T> ──Current · Last──► tham số event
phần UI (dự án) ──UiContext.TryResolve──► IUiContextSource<T> trên màn chứa ──Context──► tham số event

IAnalyticsSink ◄── FirebaseAnalyticsSink (Vendors/Firebase/Analytics) ◄── lớp con [Service] ở dự án
               ◄── AnalyticsRecorderSink (test)
```

## Thuật toán

`AnalyticsPipeline` cấp phát một lần lúc dựng; Track và Flush không cấp phát ở event thường khi echo tắt (build phát hành).

```
slot i  : records[i] {Name, Delivery, ParameterCount}  +  parameters[i·25 … i·25+24]
freeSlots: stack slot trống       queue: slot đã commit, theo thứ tự Track
Track   : peek freeSlots → writer ghi thẳng vào parameters của slot → sạch thì pop + đẩy vào queue (Commit)
Flush   : user state → mỗi slot trong queue: giữ (AwaitUserId chưa có id) hoặc Send rồi Release → dồn slot giữ lên đầu
```

| Bất biến | Giữ bằng |
|---|---|
| `freeCount + queueCount = regular + durable` | slot chỉ rời stack ở Commit, chỉ về stack ở Release |
| ném hay vi phạm khi dựng không để lại gì | peek trước, pop sau khi `WriteParameters` trả về sạch |
| event thường không đẩy được event Durable ra khỏi hàng | hai quota đếm riêng trên một pool slot |
| thứ tự gửi = thứ tự Track, trừ event đang giữ | duyệt queue tuần tự; slot giữ dồn lên đầu, giữ thứ tự giữa chúng |
| journal = các bản ghi Durable trong queue | ghi lúc Commit và Release Durable; trong Flush, Attach dồn về một lần ghi ở cuối |
| Durable ít nhất một lần | bản ghi chỉ rời journal ở lần ghi sau khi Send trả về |

Bản mẫu Python, 20 000 lượt ngẫu nhiên (ba loại delivery, ném khi dựng, sink đổi trạng thái, chết giữa flush, phiên sau nạp journal): 0 vi phạm; bốn đối chứng đều đỏ — lấy slot trước khi ghi (rò slot) · bỏ giữ user id (event chờ đi trước user id) · bỏ cả Durable khi sink hỏng · không ghi đĩa lúc Commit (mất Durable).

---

## GĐ1 — xong thì một event struct đi qua cửa ghi tới sink, hợp đồng kiểm được bằng test

```
test ──Track(in evt)──► AnalyticsPipeline+ ──WriteParameters──► IAnalyticsEvent+ (struct của caller)
                             │                    └─► AnalyticsWriter+ ─► AnalyticsContract+ · AnalyticsLabels+
                             │                              └─► AnalyticsParameter+ · AnalyticsLimits+
test ──Flush()────────► AnalyticsPipeline ──Send(name, span)──► IAnalyticsSink+ ◄── AnalyticsRecorderSink+
```

**Caller implement** — `Runtime/Abstractions/Foundations/Analytics/IAnalyticsEvent.cs`:

```csharp
namespace Horcrux.Runtime.Abstractions.Analytics
{
    /// <summary>
    /// One analytics event. Declare it as a readonly struct: Track takes it by generic constraint, so nothing boxes.
    /// </summary>
    public interface IAnalyticsEvent
    {
        /// <summary>Constant name; numbers go into parameters, never into the name.</summary>
        string Name { get; }

        /// <summary>Called once, inside Track — values are captured when the event happens, not when it is sent.</summary>
        void WriteParameters(AnalyticsWriter writer);
    }
}
```

**Cửa ghi** — `Runtime/Implementations/Foundations/Analytics/AnalyticsPipeline.cs`:

```csharp
using System;
using System.Threading;
using Horcrux.Runtime.Abstractions.Analytics;
using UnityEngine;

namespace Horcrux.Runtime.Implementations.Analytics
{
    /// <summary>
    /// The one write gate of analytics: checks and captures an event at Track, holds it until the sink can take it,
    /// sends in Track order at Flush. Pure C#; the host decides when Flush runs.
    /// </summary>
    public sealed class AnalyticsPipeline
    {
        private struct Record
        {
            public string Name;
            public int ParameterCount;
        }

        private readonly IAnalyticsSink sink;
        private readonly AnalyticsLimits limits;
        private readonly AnalyticsWriter writer = new();
        private readonly int ownerThreadId = Thread.CurrentThread.ManagedThreadId;
        private readonly int regularCapacity;
        private readonly Record[] records;
        // Slot i owns parameters [i * MaxParameterCount, +MaxParameterCount): Track writes in place, nothing allocates.
        private readonly AnalyticsParameter[] parameters;
        private readonly int[] freeSlots;
        private readonly int[] queue;
        private int freeCount;
        private int queueCount;
        private int regularCount;
        private int droppedFullCount;
        private bool hasReportedUnavailable;

        public AnalyticsPipeline(IAnalyticsSink sink, int regularCapacity)
        {
            this.sink = sink;
            limits = sink.Limits;
            this.regularCapacity = regularCapacity;

            int slotCount = regularCapacity;
            records = new Record[slotCount];
            parameters = new AnalyticsParameter[slotCount * limits.MaxParameterCount];
            freeSlots = new int[slotCount];
            queue = new int[slotCount];

            for (int i = 0; i < slotCount; i++)
                freeSlots[i] = i;
            freeCount = slotCount;
        }

        #region API

        public int PendingCount => queueCount;

        public void Track<TEvent>(in TEvent evt) where TEvent : struct, IAnalyticsEvent
        {
            string name = evt.Name;
            if (!IsOnOwnerThread(name))
                return;

            string nameError = AnalyticsContract.CheckName(name, limits.MaxNameLength, limits.ReservedPrefixes);
            if (nameError != null)
            {
                Debug.LogError($"[Analytics]: Event rejected — {nameError}.");
                return;
            }

            if (regularCount == regularCapacity)
            {
                droppedFullCount++;
                return;
            }

            // The slot is taken only after WriteParameters returns clean: a throw or a breach leaves nothing behind.
            int slot = freeSlots[freeCount - 1];
            writer.Begin(parameters, slot * limits.MaxParameterCount, limits);
            try
            {
                evt.WriteParameters(writer);
            }
            catch (Exception e)
            {
                Debug.LogError($"[Analytics]: '{name}' threw while writing parameters — dropped.");
                Debug.LogException(e);
                return;
            }

            if (writer.Violation != null)
            {
                Debug.LogError($"[Analytics]: '{name}' rejected — {writer.Violation}.");
                return;
            }

            freeCount--;
            records[slot] = new Record { Name = name, ParameterCount = writer.Count };
            queue[queueCount++] = slot;
            regularCount++;
        }

        public void Flush()
        {
            ReportDroppedFull();

            if (sink.Status == AnalyticsSinkStatus.Pending)
                return;

            if (sink.Status == AnalyticsSinkStatus.Unavailable)
            {
                DropQueuedRecords();
                return;
            }

            int count = queueCount;
            for (int i = 0; i < count; i++)
                Send(queue[i]);

            // Records tracked from inside a sink call landed after count; they keep their order for the next flush.
            int kept = 0;
            for (int i = count; i < queueCount; i++)
                queue[kept++] = queue[i];
            queueCount = kept;
        }

        #endregion

        #region Class Methods

        private bool IsOnOwnerThread(string what)
        {
            if (Thread.CurrentThread.ManagedThreadId == ownerThreadId)
                return true;

            // Two threads writing the queue corrupt it silently; SDK callbacks must hop to the main thread first.
            Debug.LogError($"[Analytics]: '{what}' called off the main thread — dropped.");
            return false;
        }

        private void Send(int slot)
        {
            Record record = records[slot];
            try
            {
                sink.Send(record.Name, new ReadOnlySpan<AnalyticsParameter>(parameters,
                    slot * limits.MaxParameterCount, record.ParameterCount));
            }
            catch (Exception e)
            {
                Debug.LogError($"[Analytics]: Sink threw on '{record.Name}' — dropped.");
                Debug.LogException(e);
            }

            Release(slot);
        }

        private void Release(int slot)
        {
            regularCount--;
            // A sent event must not keep its strings alive.
            Array.Clear(parameters, slot * limits.MaxParameterCount, records[slot].ParameterCount);
            records[slot] = default;
            freeSlots[freeCount++] = slot;
        }

        private void DropQueuedRecords()
        {
            int dropped = queueCount;
            for (int i = 0; i < queueCount; i++)
                Release(queue[i]);
            queueCount = 0;

            if (dropped == 0 || hasReportedUnavailable)
                return;

            hasReportedUnavailable = true;
            Debug.LogWarning($"[Analytics]: Sink unavailable — dropping every event this session (first batch: {dropped}).");
        }

        private void ReportDroppedFull()
        {
            if (droppedFullCount == 0)
                return;

            Debug.LogWarning($"[Analytics]: Queue full ({regularCapacity}) — dropped the {droppedFullCount} newest event(s).");
            droppedFullCount = 0;
        }

        #endregion
    }
}
```

**Phần được gọi** — `Runtime/Abstractions/Foundations/Analytics/AnalyticsWriter.cs`:

```csharp
using System;

namespace Horcrux.Runtime.Abstractions.Analytics
{
    /// <summary>
    /// Collects one event's parameters straight into the pipeline's slot. One instance serves every event; never keep it.
    /// </summary>
    public sealed class AnalyticsWriter
    {
        private AnalyticsParameter[] buffer;
        private int start;
        private AnalyticsLimits limits;

        internal int Count { get; private set; }

        /// <summary>First contract breach of the current event; the pipeline rejects the whole event when set.</summary>
        internal string Violation { get; private set; }

        public void Write(string key, string value)
        {
            if (!CanAccept(key))
                return;

            string error = AnalyticsContract.CheckText(value, limits.MaxTextLength);
            if (error != null)
            {
                Violation = $"'{key}' {error}";
                return;
            }

            buffer[start + Count++] = new AnalyticsParameter(key, value);
        }

        public void Write(string key, long value)
        {
            if (CanAccept(key))
                buffer[start + Count++] = new AnalyticsParameter(key, value);
        }

        public void Write(string key, double value)
        {
            if (!CanAccept(key))
                return;

            if (double.IsNaN(value) || double.IsInfinity(value))
            {
                Violation = $"'{key}' is {value}, not a finite number";
                return;
            }

            buffer[start + Count++] = new AnalyticsParameter(key, value);
        }

        /// <summary>
        /// Label from a project enum. The enum is the one declaration of what a scenario sends, so two call sites of one
        /// scenario cannot drift into two values. Sends the member name without its leading '_'.
        /// </summary>
        public void Write<TLabel>(string key, TLabel label) where TLabel : struct, Enum
        {
            string text = AnalyticsLabels<TLabel>.NameOf(label);
            if (text != null)
            {
                Write(key, text);
                return;
            }

            if (CanAccept(key))
                Violation = $"'{key}' is {label}, not a declared {typeof(TLabel).Name} member";
        }

        internal void Begin(AnalyticsParameter[] buffer, int start, in AnalyticsLimits limits)
        {
            this.buffer = buffer;
            this.start = start;
            this.limits = limits;
            Count = 0;
            Violation = null;
        }

        private bool CanAccept(string key)
        {
            if (Violation != null)
                return false;

            if (Count == limits.MaxParameterCount)
            {
                Violation = $"more than {limits.MaxParameterCount} parameters";
                return false;
            }

            string error = AnalyticsContract.CheckName(key, limits.MaxNameLength, limits.ReservedPrefixes);
            if (error != null)
            {
                Violation = error;
                return false;
            }

            for (int i = 0; i < Count; i++)
            {
                if (!string.Equals(buffer[start + i].Key, key, StringComparison.Ordinal))
                    continue;

                Violation = $"'{key}' written twice";
                return false;
            }

            return true;
        }
    }
}
```

`Runtime/Abstractions/Foundations/Analytics/AnalyticsLabels.cs`:

```csharp
using System;
using System.Collections.Generic;

namespace Horcrux.Runtime.Abstractions.Analytics
{
    /// <summary>Wire text of every member of one label enum, built on first use so later writes allocate nothing.</summary>
    internal static class AnalyticsLabels<TLabel> where TLabel : struct, Enum
    {
        private static readonly Dictionary<TLabel, string> texts = Build();

        /// <summary>Null when <paramref name="label"/> is not a declared member (a cast from a number).</summary>
        public static string NameOf(TLabel label) => texts.TryGetValue(label, out string text) ? text : null;

        private static Dictionary<TLabel, string> Build()
        {
            string[] names = Enum.GetNames(typeof(TLabel));
            var values = (TLabel[])Enum.GetValues(typeof(TLabel));
            var map = new Dictionary<TLabel, string>(names.Length);
            for (int i = 0; i < names.Length; i++)
            {
                // A leading '_' lets the enum declare a value a C# name cannot start with or spell: _1, _in.
                string name = names[i];
                map.TryAdd(values[i], name[0] == '_' ? name.Substring(1) : name);
            }

            return map;
        }
    }
}
```

`Runtime/Abstractions/Foundations/Analytics/AnalyticsContract.cs`:

```csharp
using System;

namespace Horcrux.Runtime.Abstractions.Analytics
{
    /// <summary>Contract checks shared by every write gate. Each returns null when valid, else the reason.</summary>
    internal static class AnalyticsContract
    {
        /// <summary>Event names, parameter keys and user property names: a letter, then letters, digits or '_'.</summary>
        public static string CheckName(string name, int maxLength, string[] reservedPrefixes)
        {
            if (string.IsNullOrEmpty(name))
                return "name is empty";

            if (name.Length > maxLength)
                return $"'{name}' is longer than {maxLength}";

            if (!IsAsciiLetter(name[0]))
                return $"'{name}' does not start with a letter";

            for (int i = 1; i < name.Length; i++)
            {
                char c = name[i];
                if (!IsAsciiLetter(c) && (c < '0' || c > '9') && c != '_')
                    return $"'{name}' contains '{c}'";
            }

            for (int i = 0; i < reservedPrefixes.Length; i++)
            {
                if (name.StartsWith(reservedPrefixes[i], StringComparison.Ordinal))
                    return $"'{name}' uses the reserved prefix '{reservedPrefixes[i]}'";
            }

            return null;
        }

        public static string CheckText(string value, int maxLength)
        {
            if (value == null)
                return "is null";

            // Sinks truncate long text silently; rejecting keeps a wrong value off the dashboard.
            return value.Length > maxLength ? $"is longer than {maxLength}" : null;
        }

        private static bool IsAsciiLetter(char c)
            => (c >= 'a' && c <= 'z') || (c >= 'A' && c <= 'Z');
    }
}
```

`Runtime/Abstractions/Foundations/Analytics/AnalyticsParameter.cs`:

```csharp
using System.Globalization;

namespace Horcrux.Runtime.Abstractions.Analytics
{
    public enum AnalyticsValueKind
    {
        Text = 1,
        Integer = 2,
        Real = 3,
    }

    /// <summary>One captured parameter. Only the value field named by Kind is meaningful.</summary>
    public readonly struct AnalyticsParameter
    {
        public readonly string Key;
        public readonly AnalyticsValueKind Kind;
        public readonly string Text;
        public readonly long Integer;
        public readonly double Real;

        public AnalyticsParameter(string key, string text)
        {
            Key = key;
            Kind = AnalyticsValueKind.Text;
            Text = text;
            Integer = 0;
            Real = 0;
        }

        public AnalyticsParameter(string key, long integer)
        {
            Key = key;
            Kind = AnalyticsValueKind.Integer;
            Text = null;
            Integer = integer;
            Real = 0;
        }

        public AnalyticsParameter(string key, double real)
        {
            Key = key;
            Kind = AnalyticsValueKind.Real;
            Text = null;
            Integer = 0;
            Real = real;
        }

        /// <summary>The value as invariant text — the one formatting every sink and store shares.</summary>
        public string FormatValue() => Kind switch
        {
            AnalyticsValueKind.Integer => Integer.ToString(CultureInfo.InvariantCulture),
            AnalyticsValueKind.Real => Real.ToString("R", CultureInfo.InvariantCulture),
            _ => Text,
        };
    }
}
```

`Runtime/Abstractions/Foundations/Analytics/AnalyticsLimits.cs`:

```csharp
namespace Horcrux.Runtime.Abstractions.Analytics
{
    /// <summary>What the sink accepts. A record that breaks one is rejected whole at Track, never truncated.</summary>
    public readonly struct AnalyticsLimits
    {
        /// <summary>Applies to event names and parameter keys.</summary>
        public readonly int MaxNameLength;
        public readonly int MaxParameterCount;
        public readonly int MaxTextLength;
        public readonly string[] ReservedPrefixes;

        public AnalyticsLimits(int maxNameLength, int maxParameterCount, int maxTextLength, string[] reservedPrefixes)
        {
            MaxNameLength = maxNameLength;
            MaxParameterCount = maxParameterCount;
            MaxTextLength = maxTextLength;
            ReservedPrefixes = reservedPrefixes;
        }
    }
}
```

`Runtime/Abstractions/Foundations/Analytics/IAnalyticsSink.cs`:

```csharp
using System;

namespace Horcrux.Runtime.Abstractions.Analytics
{
    public enum AnalyticsSinkStatus
    {
        Pending = 0,
        Ready = 1,
        Unavailable = 2,
    }

    /// <summary>The analytics backend. Called on the main thread only, and only while Ready.</summary>
    public interface IAnalyticsSink
    {
        AnalyticsSinkStatus Status { get; }

        /// <summary>Known before the sink is ready: the pipeline checks every record against it at Track.</summary>
        AnalyticsLimits Limits { get; }

        /// <summary>Copy what you need before returning; the span is reused right after.</summary>
        void Send(string name, ReadOnlySpan<AnalyticsParameter> parameters);
    }
}
```

`Runtime/Implementations/Foundations/Analytics/AnalyticsRecorderSink.cs`:

```csharp
using System;
using System.Collections.Generic;
using System.Text;
using Horcrux.Runtime.Abstractions.Analytics;

namespace Horcrux.Runtime.Implementations.Analytics
{
    /// <summary>Sink that keeps what it receives as canonical lines "name|key=value|…" — tests compare strings.</summary>
    public sealed class AnalyticsRecorderSink : IAnalyticsSink
    {
        private readonly List<string> lines = new();
        private readonly StringBuilder builder = new();

        public AnalyticsRecorderSink(AnalyticsLimits limits)
        {
            Limits = limits;
        }

        public AnalyticsSinkStatus Status { get; set; } = AnalyticsSinkStatus.Ready;
        public AnalyticsLimits Limits { get; }
        public IReadOnlyList<string> Lines => lines;

        public void Send(string name, ReadOnlySpan<AnalyticsParameter> parameters)
        {
            builder.Clear().Append(name);
            for (int i = 0; i < parameters.Length; i++)
                builder.Append('|').Append(parameters[i].Key).Append('=').Append(parameters[i].FormatValue());

            lines.Add(builder.ToString());
        }
    }
}
```

`Tests/EditMode/Analytics/AnalyticsPipelineTests.cs` (agent), sink là recorder với giới hạn Firebase:

| Input | Kỳ vọng |
|---|---|
| event `e1` ghi `a="x"`, `n=3L`, `r=0.5`; Flush | một dòng `e1\|a=x\|n=3\|r=0.5` |
| `e1`, `e2`; Flush | hai dòng, `e1` trước |
| enum `Label { _in, Popup }`; event ghi `p` = `Label._in`, `q` = `Label.Popup`; Flush | một dòng `e1\|p=in\|q=Popup` |
| event ghi `p` = `(Label)7` | 0 dòng, `LogError` nêu `7` không phải member của `Label` |
| tên `1e`, `e-1`, `firebase_e`, 41 ký tự, rỗng — mỗi ca một lần | 0 dòng, `LogError` mỗi ca |
| key trùng · 26 tham số · text null · text 101 ký tự · `double.NaN` | 0 dòng, `LogError`, `PendingCount` 0 |
| `WriteParameters` ghi `a` rồi ném; rồi `e2` ghi `b` | `LogError` + exception; một dòng `e2\|b=…`, không có `a` |
| struct đọc field của object; đổi field sau Track; Flush | dòng mang giá trị trước khi đổi |
| sink `Pending`, Track 3, Flush | 0 dòng, `PendingCount` 3; đổi `Ready`, Flush → 3 dòng |
| capacity 2, Track 3, Flush | 2 dòng; một `LogWarning` "dropped the 1 newest" |
| sink `Unavailable`, Track 2, Flush, Track 1, Flush | 0 dòng; đúng một `LogWarning` |
| sink ném ở event đầu, Track 2, Flush | `LogError`; dòng của event thứ hai có |
| sink gọi Track bên trong `Send`; Flush hai lần | event mới ở lần Flush thứ hai |
| Track từ `Task.Run` | 0 dòng, `LogError` |
| 1 000 lượt Track + Flush event 3 tham số, đo `GC.GetAllocatedBytesForCurrentThread` | 0 byte; đối chứng thêm `new object()` vào vòng đo ra > 0 |
| như trên, event thêm một nhãn `Label`; một lượt Track trước vòng đo (dựng bảng tên) | 0 byte |

---

## GĐ2 — xong thì game gọi `new E(…).Track()`, Firebase nhận ở cuối frame; về nền thì gửi ngay; dự án lọc được event

```
game ──Track()──► AnalyticsEventExtensions+ ──► IAnalyticsService+ ◄── AnalyticsService+ ──► AnalyticsPipeline
                                                    SetFilter+ ──► IAnalyticsFilter+ (dự án)
AnalyticsService+ ──InitializeAsync+──► IAnalyticsSink ◄── FirebaseAnalyticsSink+ ◄── lớp con của dự án
                  ──OnApplicationPause/Focus──► AppBackgroundEdge ──► Flush
```

**Call site** — `Runtime/Abstractions/Foundations/Analytics/AnalyticsEventExtensions.cs`:

```csharp
using UnityEngine;

namespace Horcrux.Runtime.Abstractions.Analytics
{
    public static class AnalyticsEventExtensions
    {
        /// <summary><c>new MyEvent(…).Track();</c> — the struct constraint keeps the call free of boxing.</summary>
        public static void Track<TEvent>(this TEvent evt) where TEvent : struct, IAnalyticsEvent
        {
            // C# allows no `this in` on a generic struct; the by-value copy is a few words.
            if (IAnalyticsService.TryGet(out IAnalyticsService service))
            {
                service.Track(in evt);
                return;
            }

            // No service means the host is missing from the scene: every event of the session would vanish quietly.
            Debug.LogError($"[Analytics]: No IAnalyticsService — '{evt.Name}' dropped.");
        }
    }
}
```

`Runtime/Abstractions/Foundations/Analytics/IAnalyticsService.cs`:

```csharp
namespace Horcrux.Runtime.Abstractions.Analytics
{
    public interface IAnalyticsService : IService<IAnalyticsService>
    {
        /// <summary>Checks and captures the event now; it reaches the sink at the end of the frame. Main thread only.</summary>
        void Track<TEvent>(in TEvent evt) where TEvent : struct, IAnalyticsEvent;

        /// <summary>Replaces the filter; null lets every event through.</summary>
        void SetFilter(IAnalyticsFilter filter);
    }
}
```

**Host** — `Runtime/Implementations/Foundations/Analytics/AnalyticsService.cs`:

```csharp
using System.Threading;
using Cysharp.Threading.Tasks;
using Horcrux.Runtime.Abstractions.Analytics;
using Horcrux.Runtime.Utilities.Common;
using Sisus.Init;
using UnityEngine;

namespace Horcrux.Runtime.Implementations.Analytics
{
    /// <summary>Owns the pipeline: flushes it once per frame that tracked something, and right away on background and quit.</summary>
    [Service(typeof(IAnalyticsService), FindFromScene = true)]
    public sealed class AnalyticsService : MonoBehaviour<IAnalyticsSink>, IAnalyticsService
    {
        [SerializeField, Min(1), Tooltip("Events kept while the sink is not ready. When full, the newest is dropped.")]
        private int queueCapacity = 64;

        private readonly AppBackgroundEdge backgroundEdge = new();
        private IAnalyticsSink sink;
        private AnalyticsPipeline pipeline;
        private bool isFlushScheduled;

        #region Unity Callbacks

        protected override void OnAwake()
        {
            base.OnAwake();
            DontDestroyOnLoad(gameObject);
            InitializeSinkAsync(destroyCancellationToken).Forget();
        }

        // Unity fires both on every background trip; the edge acts once.
        private void OnApplicationPause(bool isPaused) => HandleBackground(isPaused);

        private void OnApplicationFocus(bool hasFocus) => HandleBackground(!hasFocus);

        private void OnApplicationQuit() => pipeline.Flush();

        #endregion

        #region API

        public void Track<TEvent>(in TEvent evt) where TEvent : struct, IAnalyticsEvent
        {
            pipeline.Track(in evt);
            ScheduleFlush();
        }

        public void SetFilter(IAnalyticsFilter filter) => pipeline.SetFilter(filter);

        #endregion

        #region Class Methods

        private async UniTaskVoid InitializeSinkAsync(CancellationToken ct)
        {
            await sink.InitializeAsync(ct);
            ScheduleFlush();
        }

        private void ScheduleFlush()
        {
            if (isFlushScheduled)
                return;

            isFlushScheduled = true;
            FlushAtEndOfFrameAsync(destroyCancellationToken).Forget();
        }

        private async UniTaskVoid FlushAtEndOfFrameAsync(CancellationToken ct)
        {
            // Track only copies; one send per frame keeps vendor calls off gameplay code paths.
            await UniTask.Yield(PlayerLoopTiming.LastPostLateUpdate, ct);
            isFlushScheduled = false;
            pipeline.Flush();
        }

        private void HandleBackground(bool inBackground)
        {
            if (!backgroundEdge.TrySet(inBackground))
                return;

            // The OS may kill the app in background without another callback: hand the queue over now.
            if (inBackground)
                pipeline.Flush();
        }

        #endregion

        #region DI

        // Init runs before any Awake that could Track, so the pipeline exists from the first call.
        protected override void Init(IAnalyticsSink argument)
        {
            sink = argument;
            pipeline = new AnalyticsPipeline(sink, queueCapacity);
        }

        #endregion
    }
}
```

**Filter** — `Runtime/Abstractions/Foundations/Analytics/IAnalyticsFilter.cs`:

```csharp
namespace Horcrux.Runtime.Abstractions.Analytics
{
    /// <summary>The project's one say on which events go out (cheat users, remote off-list), asked at Track.</summary>
    public interface IAnalyticsFilter
    {
        bool IsAllowed(string eventName);
    }
}
```

`AnalyticsPipeline.cs` › field, thêm dưới `hasReportedUnavailable`:

```csharp
        private bool hasReportedUnavailable;
        private bool hasReportedFiltered;
        private IAnalyticsFilter filter;
```

› API, thêm dưới `PendingCount`:

```csharp
        public int PendingCount => queueCount;

        public void SetFilter(IAnalyticsFilter filter)
        {
            this.filter = filter;
        }
```

› `Track`, thêm dưới bước kiểm thread:

```csharp
            if (!IsOnOwnerThread(name))
                return;

            if (filter != null && !filter.IsAllowed(name))
            {
                ReportFiltered(name);
                return;
            }
```

› Class Methods, thêm dưới `ReportDroppedFull`:

```csharp
            droppedFullCount = 0;
        }

        private void ReportFiltered(string name)
        {
            // Without a trace, a build whose filter blocks everything (a cheat flag on a QA device) reads as a game
            // that tracks nothing. One line per session keeps a blocked player's log readable.
            if (hasReportedFiltered)
                return;

            hasReportedFiltered = true;
            Debug.LogWarning($"[Analytics]: {filter.GetType().Name} blocked '{name}'; later blocks this session are not logged.");
        }
```

**Sink khởi tạo bất đồng bộ** — `IAnalyticsSink.cs`, thêm `using`:

```csharp
using System;
using System.Threading;
using Cysharp.Threading.Tasks;
```

› interface, thêm dưới `Status`:

```csharp
        AnalyticsSinkStatus Status { get; }

        /// <summary>Never throws: ends with Status Ready or Unavailable.</summary>
        UniTask InitializeAsync(CancellationToken ct);
```

`AnalyticsRecorderSink.cs`, thêm `using` dưới `using System.Text;`:

```csharp
using System.Text;
using System.Threading;
using Cysharp.Threading.Tasks;
```

› thêm dưới `Lines`:

```csharp
        public IReadOnlyList<string> Lines => lines;

        public UniTask InitializeAsync(CancellationToken ct) => UniTask.CompletedTask;
```

**Vendor** — `Vendors/Firebase/Analytics/FirebaseAnalyticsSink.cs`:

```csharp
using System;
using System.Threading;
using Cysharp.Threading.Tasks;
using Firebase;
using Firebase.Analytics;
using Horcrux.Runtime.Abstractions.Analytics;
using UnityEngine;

namespace Horcrux.Vendors.Firebase
{
    /// <summary>
    /// Firebase Analytics behind <see cref="IAnalyticsSink"/>. The project subclasses it with
    /// <c>[Service(typeof(IAnalyticsSink))]</c> and picks the wire type of numbers.
    /// </summary>
    public abstract class FirebaseAnalyticsSink : IAnalyticsSink
    {
        // Firebase drops or truncates past these without an error; the pipeline rejects first.
        public static readonly AnalyticsLimits FirebaseLimits =
            new(40, 25, 100, new[] { "firebase_", "google_", "ga_" });

        private readonly bool sendsNumbersAsText;
        // One array per length: LogEvent takes an exact-length array, renting avoids one allocation per event.
        private readonly Parameter[][] arraysByLength = new Parameter[FirebaseLimits.MaxParameterCount + 1][];

        protected FirebaseAnalyticsSink(bool sendsNumbersAsText)
        {
            this.sendsNumbersAsText = sendsNumbersAsText;
        }

        public AnalyticsSinkStatus Status { get; private set; } = AnalyticsSinkStatus.Pending;

        public AnalyticsLimits Limits => FirebaseLimits;

        public async UniTask InitializeAsync(CancellationToken ct)
        {
            try
            {
                DependencyStatus dependency = await FirebaseApp.CheckAndFixDependenciesAsync().AsUniTask()
                    .AttachExternalCancellation(ct);
                if (dependency != DependencyStatus.Available)
                {
                    Debug.LogError($"[FirebaseAnalyticsSink]: Firebase can't be used ({dependency}).");
                    Status = AnalyticsSinkStatus.Unavailable;
                    return;
                }
            }
            catch (Exception e) when (e is not OperationCanceledException)
            {
                Debug.LogError("[FirebaseAnalyticsSink]: Firebase dependency check threw.");
                Debug.LogException(e);
                Status = AnalyticsSinkStatus.Unavailable;
                return;
            }

            Status = AnalyticsSinkStatus.Ready;
        }

        public void Send(string name, ReadOnlySpan<AnalyticsParameter> parameters)
        {
            Parameter[] array = arraysByLength[parameters.Length] ??= new Parameter[parameters.Length];
            try
            {
                for (int i = 0; i < parameters.Length; i++)
                    array[i] = ToFirebase(parameters[i]);

                FirebaseAnalytics.LogEvent(name, array);
            }
            finally
            {
                // Parameter wraps a native object; LogEvent has copied it by the time it returns.
                for (int i = 0; i < parameters.Length; i++)
                {
                    array[i]?.Dispose();
                    array[i] = null;
                }
            }
        }

        private Parameter ToFirebase(in AnalyticsParameter parameter)
        {
            if (parameter.Kind == AnalyticsValueKind.Text || sendsNumbersAsText)
                return new Parameter(parameter.Key, parameter.FormatValue());

            return parameter.Kind == AnalyticsValueKind.Integer
                ? new Parameter(parameter.Key, parameter.Integer)
                : new Parameter(parameter.Key, parameter.Real);
        }
    }
}
```

`Vendors/Firebase/Analytics/com.horcrux.firebase.analytics.asmdef` — assembly riêng vì chỉ dịch khi dự án có package Analytics:

```json
{
    "name": "com.horcrux.firebase.analytics",
    "rootNamespace": "",
    "references": [
        "com.horcrux.runtime",
        "UniTask"
    ],
    "includePlatforms": [],
    "excludePlatforms": [],
    "allowUnsafeCode": false,
    "overrideReferences": false,
    "precompiledReferences": [],
    "autoReferenced": true,
    "defineConstraints": [
        "HORCRUX_FIREBASE_ANALYTICS"
    ],
    "versionDefines": [
        {
            "name": "com.google.firebase.analytics",
            "expression": "1.0.0",
            "define": "HORCRUX_FIREBASE_ANALYTICS"
        }
    ],
    "noEngineReferences": false
}
```

**Lớp nối ở dự án** — chọn kiểu số trên wire, đăng ký service:

```csharp
using Horcrux.Runtime.Abstractions.Analytics;
using Horcrux.Vendors.Firebase;
using Sisus.Init;

[Service(typeof(IAnalyticsSink))]
public sealed class MyAnalyticsSink : FirebaseAnalyticsSink
{
    public MyAnalyticsSink() : base(sendsNumbersAsText: true) { }
}
```

Editor setup (làm khi chuyển dự án):

1. Scene boot: GameObject `Analytics`, Add Component `AnalyticsService`. Thiếu thì mọi Track `LogError` "No IAnalyticsService".
2. Ô `Queue Capacity` để 64 trừ khi đo thấy tràn lúc boot. Nhỏ quá thì event cold start bị bỏ kèm `LogWarning`.
3. Không thêm Initializer: sink tiêm từ `[Service(typeof(IAnalyticsSink))]` của lớp nối. Thiếu lớp nối thì InitArgs báo thiếu service lúc vào Play.

`Tests/EditMode/Analytics/AnalyticsPipelineTests.cs` thêm; *(PlayMode)* `Tests/PlayMode/Analytics/AnalyticsServiceTests.cs`, host tạo bằng `AddComponent<AnalyticsService, IAnalyticsSink>(recorder)`:

| Input | Kỳ vọng |
|---|---|
| filter chặn `e1`; Track `e1` hai lần, `e2`; Flush | một dòng `e2`; đúng một `LogWarning`, nêu tên type filter và `e1` |
| `SetFilter(null)`; Track `e1`; Flush | một dòng `e1` |
| *(PlayMode)* Track 3 event trong một frame | 0 dòng trước `yield return null`, 3 dòng sau |
| *(PlayMode)* recorder `Pending`, Track 1, chờ 2 frame; đổi `Ready`, Track 1 | 0 dòng, rồi 2 dòng ở frame kế |
| *(PlayMode)* Track 1 rồi gọi `OnApplicationPause(true)` và `OnApplicationFocus(false)` cùng frame | 1 dòng ngay sau lời gọi đầu, không dòng nào sau lời gọi thứ hai |
| *(PlayMode)* xoá GameObject host, gọi `new E().Track()` | `LogError` "No IAnalyticsService — 'e' dropped." |

---

## GĐ3 — xong thì event cần user id chờ tới khi id lên SDK; user property đi trước event

```
dự án ──SetUserId+ / SetUserProperty+──► AnalyticsService ──► AnalyticsPipeline (pendingUserId+, pendingUserProperties+)
AnalyticsService ──EndUserIdWaitAsync+ (userIdWaitSeconds)──► EndUserIdWait+
Flush ──SendUserState+──► IAnalyticsSink.SetUserId+ / SetUserProperty+ ──► rồi event; slot IsHeldForUserId+ ở lại hàng
IAnalyticsEvent.Delivery+ ──► AnalyticsDelivery+ { AwaitUserId }
Track · SetUserProperty ──► AnalyticsContract.CheckReserved+ ◄── AnalyticsLimits.ReservedEventNames+ · ReservedUserPropertyNames+
```

**Caller** — `IAnalyticsEvent.cs`, thay cả file:

```csharp
using System;

namespace Horcrux.Runtime.Abstractions.Analytics
{
    [Flags]
    public enum AnalyticsDelivery
    {
        None = 0,
        /// <summary>
        /// Held until the user id reaches the sink, or the wait for it ends. Events not held overtake held ones, so
        /// every event of one ordered sequence (start, then switch) carries this flag, or none does.
        /// </summary>
        AwaitUserId = 1 << 1,
    }

    /// <summary>
    /// One analytics event. Declare it as a readonly struct: Track takes it by generic constraint, so nothing boxes.
    /// </summary>
    public interface IAnalyticsEvent
    {
        /// <summary>Constant name; numbers go into parameters, never into the name.</summary>
        string Name { get; }

        /// <summary>Called once, inside Track — values are captured when the event happens, not when it is sent.</summary>
        void WriteParameters(AnalyticsWriter writer);

        /// <summary>How the pipeline treats this event on its way to the sink; None for most events.</summary>
        AnalyticsDelivery Delivery { get; }
    }
}
```

`IAnalyticsService.cs` › interface, thêm dưới `SetFilter`:

```csharp
        void SetFilter(IAnalyticsFilter filter);

        /// <summary>Releases events marked AwaitUserId. Null, empty or too long is rejected with an error.</summary>
        void SetUserId(string userId);

        /// <summary>Reaches the sink at the next flush, ahead of every queued event; null value clears it.</summary>
        void SetUserProperty(string name, string value);
```

**Host** — `AnalyticsService.cs`, thêm `using System;` trên `using System.Threading;`. Field, thêm dưới `queueCapacity`:

```csharp
        private int queueCapacity = 64;

        [SerializeField, Min(0), Tooltip("Seconds events marked AwaitUserId wait for SetUserId before going out without it.")]
        private float userIdWaitSeconds = 10f;
```

› `OnAwake`, đoạn cũ:

```csharp
            InitializeSinkAsync(destroyCancellationToken).Forget();
```

Đoạn mới:

```csharp
            InitializeSinkAsync(destroyCancellationToken).Forget();
            EndUserIdWaitAsync(destroyCancellationToken).Forget();
```

› API, thêm dưới `SetFilter`:

```csharp
        public void SetUserId(string userId)
        {
            pipeline.SetUserId(userId);
            ScheduleFlush();
        }

        public void SetUserProperty(string name, string value)
        {
            pipeline.SetUserProperty(name, value);
            ScheduleFlush();
        }
```

› Class Methods, thêm trên `ScheduleFlush`:

```csharp
        private async UniTaskVoid EndUserIdWaitAsync(CancellationToken ct)
        {
            // Realtime: a slow first frame or a paused timeScale must not stretch the wait.
            await UniTask.Delay(TimeSpan.FromSeconds(userIdWaitSeconds), DelayType.Realtime, cancellationToken: ct);
            pipeline.EndUserIdWait();
            ScheduleFlush();
        }
```

**Cửa ghi** — `AnalyticsPipeline.cs`, thêm `using System.Collections.Generic;` dưới `using System;`.

› `Record`, thêm dưới `Name`:

```csharp
            public AnalyticsDelivery Delivery;
```

› field, thêm dưới `queue`:

```csharp
        private readonly List<KeyValuePair<string, string>> pendingUserProperties = new();
```

› field, thêm dưới `filter`:

```csharp
        private string pendingUserId;
        private bool hasSentUserId;
        private bool isUserIdWaitOver;
```

› API, thêm dưới `SetFilter`:

```csharp
        public void SetUserId(string userId)
        {
            if (!IsOnOwnerThread("SetUserId"))
                return;

            string error = string.IsNullOrEmpty(userId)
                ? "is empty"
                : userId.Length > limits.MaxUserIdLength ? $"is longer than {limits.MaxUserIdLength}" : null;
            if (error != null)
            {
                // A held event would go out without the id it waited for; the caller has a bug to see.
                Debug.LogError($"[Analytics]: User id rejected — {error}.");
                return;
            }

            pendingUserId = userId;
        }

        public void SetUserProperty(string name, string value)
        {
            if (!IsOnOwnerThread(name))
                return;

            string error = AnalyticsContract.CheckName(name, limits.MaxUserPropertyNameLength, limits.ReservedPrefixes)
                ?? AnalyticsContract.CheckReserved(name, limits.ReservedUserPropertyNames);
            if (error == null && value != null && value.Length > limits.MaxUserPropertyValueLength)
                error = $"'{name}' value is longer than {limits.MaxUserPropertyValueLength}";

            if (error != null)
            {
                Debug.LogError($"[Analytics]: User property rejected — {error}.");
                return;
            }

            pendingUserProperties.Add(new KeyValuePair<string, string>(name, value));
        }

        /// <summary>Held events stop waiting for the user id; the next Flush sends them without it.</summary>
        public void EndUserIdWait()
        {
            isUserIdWaitOver = true;
        }
```

› `Track`, đoạn cũ:

```csharp
            string nameError = AnalyticsContract.CheckName(name, limits.MaxNameLength, limits.ReservedPrefixes);
```

Đoạn mới:

```csharp
            string nameError = AnalyticsContract.CheckName(name, limits.MaxNameLength, limits.ReservedPrefixes)
                ?? AnalyticsContract.CheckReserved(name, limits.ReservedEventNames);
```

› `Track`, đoạn cũ:

```csharp
            records[slot] = new Record { Name = name, ParameterCount = writer.Count };
```

Đoạn mới:

```csharp
            records[slot] = new Record { Name = name, Delivery = evt.Delivery, ParameterCount = writer.Count };
```

› `Flush`, đoạn cũ:

```csharp
            int count = queueCount;
            for (int i = 0; i < count; i++)
                Send(queue[i]);

            // Records tracked from inside a sink call landed after count; they keep their order for the next flush.
            int kept = 0;
            for (int i = count; i < queueCount; i++)
                queue[kept++] = queue[i];
            queueCount = kept;
```

Đoạn mới:

```csharp
            // User state goes first: every event of this flush carries it.
            SendUserState();

            int count = queueCount;
            int kept = 0;
            for (int i = 0; i < count; i++)
            {
                int slot = queue[i];
                if (IsHeldForUserId(slot))
                    queue[kept++] = slot;
                else
                    Send(slot);
            }

            // Records tracked from inside a sink call landed after count; they keep their order for the next flush.
            for (int i = count; i < queueCount; i++)
                queue[kept++] = queue[i];
            queueCount = kept;
```

› Class Methods, thêm dưới `IsOnOwnerThread`:

```csharp
        private bool IsHeldForUserId(int slot)
            => (records[slot].Delivery & AnalyticsDelivery.AwaitUserId) != 0 && !hasSentUserId && !isUserIdWaitOver;

        private void SendUserState()
        {
            if (pendingUserId != null)
            {
                sink.SetUserId(pendingUserId);
                pendingUserId = null;
                hasSentUserId = true;
            }

            for (int i = 0; i < pendingUserProperties.Count; i++)
                sink.SetUserProperty(pendingUserProperties[i].Key, pendingUserProperties[i].Value);
            pendingUserProperties.Clear();
        }
```

**Hợp đồng** — `AnalyticsContract.cs`, thêm dưới `CheckName`:

```csharp
        /// <summary>Whole names the sink keeps for itself; it drops a record using one without an error.</summary>
        public static string CheckReserved(string name, string[] reservedNames)
        {
            for (int i = 0; i < reservedNames.Length; i++)
            {
                if (string.Equals(name, reservedNames[i], StringComparison.Ordinal))
                    return $"'{name}' is a name the sink reserves";
            }

            return null;
        }
```

**Sink** — `AnalyticsLimits.cs`, đoạn cũ:

```csharp
        public readonly string[] ReservedPrefixes;

        public AnalyticsLimits(int maxNameLength, int maxParameterCount, int maxTextLength, string[] reservedPrefixes)
        {
            MaxNameLength = maxNameLength;
            MaxParameterCount = maxParameterCount;
            MaxTextLength = maxTextLength;
            ReservedPrefixes = reservedPrefixes;
        }
```

Đoạn mới:

```csharp
        /// <summary>Applies to event names and user property names.</summary>
        public readonly string[] ReservedPrefixes;
        public readonly int MaxUserIdLength;
        public readonly int MaxUserPropertyNameLength;
        public readonly int MaxUserPropertyValueLength;
        public readonly string[] ReservedEventNames;
        public readonly string[] ReservedUserPropertyNames;

        public AnalyticsLimits(int maxNameLength, int maxParameterCount, int maxTextLength, string[] reservedPrefixes,
            int maxUserIdLength, int maxUserPropertyNameLength, int maxUserPropertyValueLength,
            string[] reservedEventNames, string[] reservedUserPropertyNames)
        {
            MaxNameLength = maxNameLength;
            MaxParameterCount = maxParameterCount;
            MaxTextLength = maxTextLength;
            ReservedPrefixes = reservedPrefixes;
            MaxUserIdLength = maxUserIdLength;
            MaxUserPropertyNameLength = maxUserPropertyNameLength;
            MaxUserPropertyValueLength = maxUserPropertyValueLength;
            ReservedEventNames = reservedEventNames;
            ReservedUserPropertyNames = reservedUserPropertyNames;
        }
```

`IAnalyticsSink.cs` › interface, thêm dưới `Send`:

```csharp
        void Send(string name, ReadOnlySpan<AnalyticsParameter> parameters);

        /// <summary>Applies to every event sent after it.</summary>
        void SetUserId(string userId);

        /// <summary>Null value clears the property. Applies to every event sent after it.</summary>
        void SetUserProperty(string name, string value);
```

`AnalyticsRecorderSink.cs`, thêm dưới `Send`:

```csharp
        public void SetUserId(string userId) => lines.Add($"user_id={userId}");

        public void SetUserProperty(string name, string value) => lines.Add($"user_property|{name}={value}");
```

`FirebaseAnalyticsSink.cs` › `FirebaseLimits`, đoạn cũ. Hai danh sách chép từ tài liệu Firebase (reserved event names,
reserved user property names); lúc gõ đối chiếu bản tài liệu của SDK đang dùng:

```csharp
        public static readonly AnalyticsLimits FirebaseLimits =
            new(40, 25, 100, new[] { "firebase_", "google_", "ga_" });
```

Đoạn mới:

```csharp
        // Static fields initialise in text order: both lists stay above FirebaseLimits, or it captures null.
        private static readonly string[] ReservedEventNames =
        {
            "ad_activeview", "ad_click", "ad_exposure", "ad_query", "ad_reward", "adunit_exposure", "app_background",
            "app_clear_data", "app_exception", "app_remove", "app_store_refund", "app_store_subscription_cancel",
            "app_store_subscription_convert", "app_store_subscription_renew", "app_uninstall", "app_update",
            "app_upgrade", "dynamic_link_app_open", "dynamic_link_app_update", "dynamic_link_first_open", "error",
            "first_open", "first_visit", "in_app_purchase", "notification_dismiss", "notification_foreground",
            "notification_open", "notification_receive", "os_update", "session_start", "session_start_with_rollout",
            "user_engagement",
        };

        // user_id is the user id column on every event; it is set through SetUserId, never as a property.
        private static readonly string[] ReservedUserPropertyNames =
            { "first_open_time", "first_visit_time", "first_open_after_install", "last_deep_link_referrer", "user_id" };

        public static readonly AnalyticsLimits FirebaseLimits =
            new(40, 25, 100, new[] { "firebase_", "google_", "ga_" }, 256, 24, 36,
                ReservedEventNames, ReservedUserPropertyNames);
```

› thêm trên `ToFirebase`:

```csharp
        public void SetUserId(string userId) => FirebaseAnalytics.SetUserId(userId);

        public void SetUserProperty(string name, string value) => FirebaseAnalytics.SetUserProperty(name, value);
```

Event của test thêm `public AnalyticsDelivery Delivery => AnalyticsDelivery.None;`. Bảng case:

| Input | Kỳ vọng |
|---|---|
| Track `w` (`AwaitUserId`), `e`; Flush | một dòng `e`; `PendingCount` 1 |
| tiếp: `SetUserId("u1")`; Flush | `user_id=u1` rồi `w` |
| Track `w`; `EndUserIdWait()`; Flush | dòng `w`, không có `user_id` |
| tiếp: `SetUserId("u1")`; Track `e`; Flush | `user_id=u1` rồi `e` |
| `w1`, `e`, `w2`; Flush; `SetUserId`; Flush | `e`, rồi `user_id=…`, `w1`, `w2` |
| `SetUserId(null)`, `""`, 257 ký tự | `LogError` mỗi ca; `w` vẫn giữ |
| Track `e`; `SetUserProperty("p", "v")`; Flush | `user_property\|p=v` trước `e` |
| `SetUserProperty("p", null)`; Flush | `user_property\|p=` |
| `SetUserProperty("firebase_p", "v")` · tên 25 ký tự · value 37 ký tự | `LogError`, không dòng nào |
| `SetUserProperty("user_id", "u")` · Track event tên `session_start` | `LogError` mỗi ca, không dòng nào |
| Track event tên `session_start_x` | một dòng: chỉ tên trùng nguyên mới bị từ chối |
| *(PlayMode)* `userIdWaitSeconds` 0.1, Track `w`, chờ 0.2 s realtime | dòng `w` |

---

## GĐ4 — xong thì event `Durable` sống qua app chết, ghi cùng lượt với save của dự án

```
Track(Durable) ──Commit+──► MarkJournalDirty+ ──► SaveJournalIfDirty+ ──► IAnalyticsJournal+.Save
Flush ──Send ─ Release+ (Durable) ──► MarkJournalDirty (hoãn) ──► finally: SaveJournalIfDirty
boot ──► AnalyticsJournalBootStep+ ──AttachJournal+──► Load ─ RestoreRecord+ ─ MoveToFront+ ─ Save
AnalyticsJournalBootStep+ ──Save──► BasePersistenceDataCollection.analyticsJournal+ ─ FlushAll
```

**Caller** — `IAnalyticsEvent.cs` › `AnalyticsDelivery`, thêm dưới `None`:

```csharp
        /// <summary>Journaled to disk at Track and removed once sent: survives app death, may arrive twice.</summary>
        Durable = 1 << 0,
```

**Bước boot** — `Runtime/Implementations/Composites/Analytics/AnalyticsJournalBootStep.cs`:

```csharp
using System.Collections.Generic;
using System.Threading;
using Cysharp.Threading.Tasks;
using Horcrux.Runtime.Abstractions.Analytics;
using Horcrux.Runtime.Abstractions.Bootstrap;
using Horcrux.Runtime.Abstractions.Persistence;
using Sisus.Init;
using UnityEngine;

namespace Horcrux.Runtime.Implementations.Analytics
{
    /// <summary>
    /// Keeps durable analytics events in the save collection. Its save writes every changed entry at once, so a
    /// "done" flag set just before Track lands on disk together with the event.
    /// </summary>
    public sealed class AnalyticsJournalBootStep : ABootStep, IAnalyticsJournal,
        IInitializable<BasePersistenceDataCollection, IAnalyticsService>
    {
        private BasePersistenceDataCollection saveCollection;
        private IAnalyticsService analytics;

        public override UniTask InitializeAsync(CancellationToken ct)
        {
            if (!saveCollection.IsInitialized)
            {
                // Attaching to an unloaded save would read an empty journal, then overwrite the real one.
                Debug.LogError("[AnalyticsJournalBootStep]: Save not loaded — give this step an Order after the save step.");
                return UniTask.CompletedTask;
            }

            analytics.AttachJournal(this);
            return UniTask.CompletedTask;
        }

        public IReadOnlyList<AnalyticsJournalRecord> Load()
            => saveCollection.AnalyticsJournal.Value ?? new List<AnalyticsJournalRecord>();

        public void Save(List<AnalyticsJournalRecord> records)
        {
            // Closed at quit: the records stay journaled and go out again next session (at-least-once).
            if (!saveCollection.IsInitialized)
                return;

            saveCollection.AnalyticsJournal.Value = records;
            saveCollection.FlushAll();
        }

        public void Init(BasePersistenceDataCollection firstArgument, IAnalyticsService secondArgument)
        {
            saveCollection = firstArgument;
            analytics = secondArgument;
        }
    }
}
```

`Runtime/Implementations/Composites/Analytics/AnalyticsJournalBootStepInitializer.cs`:

```csharp
using Horcrux.Runtime.Abstractions.Analytics;
using Horcrux.Runtime.Abstractions.Persistence;
using Sisus.Init;

namespace Horcrux.Runtime.Implementations.Analytics
{
    internal sealed class AnalyticsJournalBootStepInitializer
        : Initializer<AnalyticsJournalBootStep, BasePersistenceDataCollection, IAnalyticsService>
    {
#if UNITY_EDITOR
        private sealed class Init
        {
            public BasePersistenceDataCollection SaveCollection = default;
            public IAnalyticsService Analytics = default;
        }
#endif
    }
}
```

`Runtime/Abstractions/Composites/Analytics/BasePersistenceDataCollection.Analytics.cs`:

```csharp
using System.Collections.Generic;
using Horcrux.Runtime.Abstractions.Analytics;
using Horcrux.Runtime.Utilities;
using UnityEngine;

namespace Horcrux.Runtime.Abstractions.Persistence
{
    // Lives in the system folder, not Foundations/Persistence: the foundation layer must not reference a Composites type.
    public abstract partial class BasePersistenceDataCollection
    {
        [Splitter("Analytics")]
        [SerializeField, MarkedPersistence]
        protected internal PersistenceDataEntry<List<AnalyticsJournalRecord>> analyticsJournal;

        public PersistenceDataEntry<List<AnalyticsJournalRecord>> AnalyticsJournal => analyticsJournal;
    }
}
```

`IAnalyticsService.cs` › interface, thêm dưới `SetUserProperty`:

```csharp
        /// <summary>Once per session, after the store has loaded: restores last session's durable events.</summary>
        void AttachJournal(IAnalyticsJournal journal);
```

**Host** — `AnalyticsService.cs` › field, đoạn cũ:

```csharp
        [SerializeField, Min(1), Tooltip("Events kept while the sink is not ready. When full, the newest is dropped.")]
```

Đoạn mới:

```csharp
        [SerializeField, Min(1), Tooltip("Non-durable events kept while the sink is not ready. When full, the newest is dropped.")]
```

› thêm dưới `userIdWaitSeconds`:

```csharp
        [SerializeField, Min(1), Tooltip("Durable events kept on disk until sent. When full, the newest is dropped with an error.")]
        private int durableCapacity = 16;
```

› API, thêm dưới `SetUserProperty`:

```csharp
        public void AttachJournal(IAnalyticsJournal journal)
        {
            pipeline.AttachJournal(journal);
            ScheduleFlush();
        }
```

› `Init`, đoạn cũ:

```csharp
            pipeline = new AnalyticsPipeline(sink, queueCapacity);
```

Đoạn mới:

```csharp
            pipeline = new AnalyticsPipeline(sink, queueCapacity, durableCapacity);
```

**Cửa ghi** — `AnalyticsPipeline.cs` › field, thêm dưới `regularCapacity`:

```csharp
        private readonly int durableCapacity;
```

› thêm dưới `regularCount`:

```csharp
        private int durableCount;
```

› thêm dưới `isUserIdWaitOver`:

```csharp
        private IAnalyticsJournal journal;
        private bool isJournalDirty;
        // Flush and attach touch many durable records; they write the journal once, at their end.
        private bool isJournalSaveDeferred;
```

› constructor, đoạn cũ:

```csharp
        public AnalyticsPipeline(IAnalyticsSink sink, int regularCapacity)
        {
            this.sink = sink;
            limits = sink.Limits;
            this.regularCapacity = regularCapacity;

            int slotCount = regularCapacity;
```

Đoạn mới:

```csharp
        public AnalyticsPipeline(IAnalyticsSink sink, int regularCapacity, int durableCapacity)
        {
            this.sink = sink;
            limits = sink.Limits;
            this.regularCapacity = regularCapacity;
            this.durableCapacity = durableCapacity;

            // Separate quotas: a burst of ordinary events can never push out an event that must survive.
            int slotCount = regularCapacity + durableCapacity;
```

› API, thêm dưới `EndUserIdWait`:

```csharp
        public void AttachJournal(IAnalyticsJournal journal)
        {
            if (this.journal != null)
            {
                Debug.LogError("[Analytics]: A journal is already attached — ignored.");
                return;
            }

            this.journal = journal;
            int trackedBefore = queueCount;

            isJournalSaveDeferred = true;
            IReadOnlyList<AnalyticsJournalRecord> saved = journal.Load();
            for (int i = 0; i < saved.Count; i++)
                RestoreRecord(saved[i]);
            isJournalSaveDeferred = false;

            // Restored events happened last session: they go out ahead of this session's.
            MoveToFront(trackedBefore);

            // Covers durable events tracked before the journal existed, and restored records just rejected.
            isJournalDirty = true;
            SaveJournalIfDirty();
        }
```

› `Track`, đoạn cũ:

```csharp
            if (regularCount == regularCapacity)
            {
                droppedFullCount++;
                return;
            }
```

Đoạn mới:

```csharp
            AnalyticsDelivery delivery = evt.Delivery;
            if (IsDurable(delivery) && durableCount == durableCapacity)
            {
                Debug.LogError($"[Analytics]: Durable quota full ({durableCapacity}) — '{name}' dropped.");
                return;
            }

            if (!IsDurable(delivery) && regularCount == regularCapacity)
            {
                droppedFullCount++;
                return;
            }
```

› cuối `Track`, đoạn cũ:

```csharp
            freeCount--;
            records[slot] = new Record { Name = name, Delivery = evt.Delivery, ParameterCount = writer.Count };
            queue[queueCount++] = slot;
            regularCount++;
```

Đoạn mới:

```csharp
            Commit(slot, name, delivery);
```

› `Flush`, đoạn cũ:

```csharp
            if (sink.Status == AnalyticsSinkStatus.Unavailable)
            {
                DropQueuedRecords();
                return;
            }

            // User state goes first: every event of this flush carries it.
            SendUserState();

            int count = queueCount;
            int kept = 0;
            for (int i = 0; i < count; i++)
            {
                int slot = queue[i];
                if (IsHeldForUserId(slot))
                    queue[kept++] = slot;
                else
                    Send(slot);
            }

            // Records tracked from inside a sink call landed after count; they keep their order for the next flush.
            for (int i = count; i < queueCount; i++)
                queue[kept++] = queue[i];
            queueCount = kept;
```

Đoạn mới:

```csharp
            if (sink.Status == AnalyticsSinkStatus.Unavailable)
            {
                DropRegularRecords();
                return;
            }

            isJournalSaveDeferred = true;
            try
            {
                // User state goes first: every event of this flush carries it.
                SendUserState();

                int count = queueCount;
                int kept = 0;
                for (int i = 0; i < count; i++)
                {
                    int slot = queue[i];
                    if (IsHeldForUserId(slot))
                        queue[kept++] = slot;
                    else
                        Send(slot);
                }

                // Records tracked from inside a sink call landed after count; they keep their order for the next flush.
                for (int i = count; i < queueCount; i++)
                    queue[kept++] = queue[i];
                queueCount = kept;
            }
            finally
            {
                // Dying before this save re-sends the flushed durable events next session: at-least-once.
                isJournalSaveDeferred = false;
                SaveJournalIfDirty();
            }
```

› Class Methods, thêm đầu region:

```csharp
        private static bool IsDurable(AnalyticsDelivery delivery) => (delivery & AnalyticsDelivery.Durable) != 0;
```

› thêm dưới `IsHeldForUserId`:

```csharp
        private void Commit(int slot, string name, AnalyticsDelivery delivery)
        {
            freeCount--;
            records[slot] = new Record { Name = name, Delivery = delivery, ParameterCount = writer.Count };
            queue[queueCount++] = slot;

            if (!IsDurable(delivery))
            {
                regularCount++;
                return;
            }

            // Committed only once on disk: the event survives from the moment Track returns.
            durableCount++;
            MarkJournalDirty();
        }

        private void RestoreRecord(AnalyticsJournalRecord saved)
        {
            string error = AnalyticsContract.CheckName(saved.Name, limits.MaxNameLength, limits.ReservedPrefixes);
            if (error == null && durableCount == durableCapacity)
                error = $"durable quota full ({durableCapacity})";

            if (error == null)
            {
                // Same writer as Track: a journal from an older build meets today's contract.
                int slot = freeSlots[freeCount - 1];
                writer.Begin(parameters, slot * limits.MaxParameterCount, limits);
                for (int i = 0; i < saved.Parameters.Count && error == null; i++)
                {
                    if (!saved.Parameters[i].TryWriteTo(writer))
                        error = $"'{saved.Parameters[i].Key}' does not parse as {saved.Parameters[i].Kind}";
                }

                error ??= writer.Violation;
                if (error == null)
                {
                    Commit(slot, saved.Name, saved.Delivery | AnalyticsDelivery.Durable);
                    return;
                }
            }

            Debug.LogError($"[Analytics]: Journaled '{saved.Name}' dropped — {error}.");
        }

        private void MoveToFront(int start)
        {
            int moved = queueCount - start;
            if (start == 0 || moved == 0)
                return;

            Array.Reverse(queue, 0, start);
            Array.Reverse(queue, start, moved);
            Array.Reverse(queue, 0, queueCount);
        }
```

› `Release`, thay cả method:

```csharp
        private void Release(int slot)
        {
            bool isDurable = IsDurable(records[slot].Delivery);
            if (isDurable)
                durableCount--;
            else
                regularCount--;

            // A sent event must not keep its strings alive.
            Array.Clear(parameters, slot * limits.MaxParameterCount, records[slot].ParameterCount);
            records[slot] = default;
            freeSlots[freeCount++] = slot;

            if (isDurable)
                MarkJournalDirty();
        }
```

› `DropQueuedRecords`, thay cả method bằng:

```csharp
        private void MarkJournalDirty()
        {
            isJournalDirty = true;
            if (!isJournalSaveDeferred)
                SaveJournalIfDirty();
        }

        private void SaveJournalIfDirty()
        {
            // Before attach, durable events live in RAM only; AttachJournal writes them.
            if (!isJournalDirty || journal == null)
                return;

            isJournalDirty = false;
            var saved = new List<AnalyticsJournalRecord>(durableCount);
            for (int i = 0; i < queueCount; i++)
            {
                int slot = queue[i];
                if (!IsDurable(records[slot].Delivery))
                    continue;

                saved.Add(AnalyticsJournalRecord.From(records[slot].Name, records[slot].Delivery,
                    new ReadOnlySpan<AnalyticsParameter>(parameters, slot * limits.MaxParameterCount,
                        records[slot].ParameterCount)));
            }

            journal.Save(saved);
        }

        private void DropRegularRecords()
        {
            int dropped = 0;
            int kept = 0;
            for (int i = 0; i < queueCount; i++)
            {
                int slot = queue[i];
                if (IsDurable(records[slot].Delivery))
                {
                    // Stays journaled: a later session with a working sink sends it.
                    queue[kept++] = slot;
                    continue;
                }

                Release(slot);
                dropped++;
            }

            queueCount = kept;

            if (dropped == 0 || hasReportedUnavailable)
                return;

            hasReportedUnavailable = true;
            Debug.LogWarning($"[Analytics]: Sink unavailable — dropping non-durable events this session (first batch: {dropped}).");
        }
```

**Kho** — `Runtime/Abstractions/Foundations/Analytics/IAnalyticsJournal.cs`:

```csharp
using System.Collections.Generic;

namespace Horcrux.Runtime.Abstractions.Analytics
{
    /// <summary>Disk store for durable events. Main thread only.</summary>
    public interface IAnalyticsJournal
    {
        IReadOnlyList<AnalyticsJournalRecord> Load();

        /// <summary>Replaces the whole journal and writes it to disk before returning. The list is yours.</summary>
        void Save(List<AnalyticsJournalRecord> records);
    }
}
```

`Runtime/Abstractions/Foundations/Analytics/AnalyticsJournalRecord.cs`:

```csharp
using System;
using System.Collections.Generic;
using System.Globalization;
using Newtonsoft.Json;

namespace Horcrux.Runtime.Abstractions.Analytics
{
    /// <summary>One durable event on disk. Field names are the save format.</summary>
    [Serializable, JsonObject(ItemRequired = Required.Always)]
    public sealed class AnalyticsJournalRecord
    {
        public string Name;
        public AnalyticsDelivery Delivery;
        public List<AnalyticsJournalParameter> Parameters;

        public static AnalyticsJournalRecord From(string name, AnalyticsDelivery delivery,
            ReadOnlySpan<AnalyticsParameter> parameters)
        {
            var saved = new List<AnalyticsJournalParameter>(parameters.Length);
            for (int i = 0; i < parameters.Length; i++)
                saved.Add(AnalyticsJournalParameter.From(parameters[i]));

            return new AnalyticsJournalRecord { Name = name, Delivery = delivery, Parameters = saved };
        }
    }

    [Serializable, JsonObject(ItemRequired = Required.Always)]
    public sealed class AnalyticsJournalParameter
    {
        public string Key;
        public AnalyticsValueKind Kind;
        /// <summary>Invariant text, as <see cref="AnalyticsParameter.FormatValue"/> writes it.</summary>
        public string Value;

        public static AnalyticsJournalParameter From(in AnalyticsParameter parameter)
            => new() { Key = parameter.Key, Kind = parameter.Kind, Value = parameter.FormatValue() };

        /// <summary>False when Value does not parse as Kind; the writer checks the rest of the contract.</summary>
        public bool TryWriteTo(AnalyticsWriter writer)
        {
            switch (Kind)
            {
                case AnalyticsValueKind.Text:
                    writer.Write(Key, Value);
                    return true;
                case AnalyticsValueKind.Integer:
                    if (!long.TryParse(Value, NumberStyles.Integer, CultureInfo.InvariantCulture, out long integer))
                        return false;

                    writer.Write(Key, integer);
                    return true;
                case AnalyticsValueKind.Real:
                    if (!double.TryParse(Value, NumberStyles.Float, CultureInfo.InvariantCulture, out double real))
                        return false;

                    writer.Write(Key, real);
                    return true;
                default:
                    return false;
            }
        }
    }
}
```

Editor setup (làm khi chuyển dự án):

1. Asset save collection của dự án › mục **Analytics** › `Analytics Journal`: đặt `Key` (vd. `analytics_journal`), Default Value để danh sách rỗng. Thiếu key thì collection báo khi Validate keys và journal không xuống đĩa.
2. GameObject của bootstrap: Add Component `AnalyticsJournalBootStep`, `Order` lớn hơn bước save. Order nhỏ hơn thì `LogError` "Save not loaded" và event Durable chỉ sống trong RAM.
3. Initializer của bước: kéo asset save collection vào `Save Collection`; `Analytics` để InitArgs tìm service. Thiếu thì InitArgs báo lúc vào Play.
4. Ô `Durable Capacity` trên `AnalyticsService` để 16. Event Durable là loại hiếm; chạm trần là dấu hiệu gắn nhầm `Durable`.

Test dùng journal giả trong RAM (đếm lượt `Save`, giữ danh sách cuối), trừ hàng cuối:

| Input | Kỳ vọng |
|---|---|
| attach; Track `d` (`Durable`) với sink `Pending` | `Save` 1 lượt, journal = [`d`] |
| tiếp: sink `Ready`, Flush | dòng `d`; `Save` thêm đúng 1 lượt, journal rỗng |
| Track `d1`, `d2`, `d3`; Flush | `Save` 3 lượt lúc Track + 1 lượt cuối Flush |
| journal [`d`]; pipeline mới, Track `e`, attach; Flush | `d` trước `e` |
| attach; Track `dw` (`Durable \| AwaitUserId`); pipeline mới nạp journal đó, attach; Flush | 0 dòng; `PendingCount` 1; journal vẫn [`dw`] |
| tiếp: `SetUserId("u1")`; Flush | `user_id=u1` rồi `dw`; journal rỗng |
| sink `Unavailable`, Track `e`, `d`; Flush | 0 dòng; journal vẫn [`d`]; `PendingCount` 1 |
| durable capacity 1, Track `d1`, `d2` | `LogError` "Durable quota full (1) — 'd2' dropped." |
| Track `d` trước attach | `Save` 0 lượt; sau attach journal = [`d`] |
| journal [tên `1x`, `Integer` = "abc", hợp lệ `d`]; attach | 2 `LogError`; journal sau attach = [`d`] |
| sink ném ở `Send` của `d`; Flush | `LogError`; journal rỗng (không gửi lại vòng vô tận) |
| attach lần hai | `LogError` "already attached" |
| qua `BasePersistenceDataCollection` thật: Track `d`, dựng collection mới từ PlayerPrefs, `Initialize`, bước journal mới `Load` | trả [`d`] với đủ tham số, kiểu, giá trị |

---

## GĐ5 — xong thì thời lượng trong event đo bằng một đồng hồ dừng lúc nền và lúc dự án tạm dừng

```
game ──IAnalyticsService.Clock+.Now──► SessionClock+ (Utilities/Common) ◄── realtimeSinceStartupAsDouble
quảng cáo, popup (dự án) ──Pause+ / Resume+──► SessionClock
AnalyticsService.HandleBackground ──SetInBackground+──► SessionClock
```

**Call site** — `IAnalyticsService.cs`, thêm `using Horcrux.Runtime.Utilities.Common;` rồi thêm đầu interface:

```csharp
        /// <summary>The one clock for durations in events: stops in background and while paused.</summary>
        SessionClock Clock { get; }
```

**Host** — `AnalyticsService.cs` › field, thêm dưới `backgroundEdge`:

```csharp
        // Qualified: Horcrux has a namespace named Time.
        private readonly SessionClock clock = new(static () => UnityEngine.Time.realtimeSinceStartupAsDouble);
```

› API, thêm đầu region:

```csharp
        public SessionClock Clock => clock;
```

› `HandleBackground`, thêm dưới `TrySet`:

```csharp
            if (!backgroundEdge.TrySet(inBackground))
                return;

            clock.SetInBackground(inBackground);
```

**Phần được gọi** — `Runtime/Utilities/Common/SessionClock.cs`:

```csharp
using System;
using UnityEngine;

namespace Horcrux.Runtime.Utilities.Common
{
    /// <summary>
    /// Realtime minus every span spent in background or under a pause. Durations measured with it count only time
    /// the player could act. Main thread only.
    /// </summary>
    public sealed class SessionClock
    {
        private readonly Func<double> realtime;
        private int pauseCount;
        private bool isInBackground;
        private double frozenSince;
        private double frozenTotal;

        /// <param name="realtime">Seconds that keep running in background, e.g. Time.realtimeSinceStartupAsDouble.</param>
        public SessionClock(Func<double> realtime)
        {
            this.realtime = realtime;
        }

        public bool IsFrozen => isInBackground || pauseCount > 0;

        /// <summary>Seconds; only differences between two reads mean anything.</summary>
        public double Now => (IsFrozen ? frozenSince : realtime()) - frozenTotal;

        /// <summary>Stops the clock until the matching Resume. Pauses nest: an ad over a popup needs two Resumes.</summary>
        public void Pause()
        {
            bool wasFrozen = IsFrozen;
            pauseCount++;
            OnFrozenChanged(wasFrozen);
        }

        public void Resume()
        {
            if (pauseCount == 0)
            {
                // Would freeze the clock for good on the next Pause pairing; the caller has a bug to see.
                Debug.LogError("[SessionClock]: Resume without a matching Pause — ignored.");
                return;
            }

            bool wasFrozen = IsFrozen;
            pauseCount--;
            OnFrozenChanged(wasFrozen);
        }

        public void SetInBackground(bool inBackground)
        {
            bool wasFrozen = IsFrozen;
            isInBackground = inBackground;
            OnFrozenChanged(wasFrozen);
        }

        // Background during a pause is one frozen span, not two: only the edges of IsFrozen move the totals.
        private void OnFrozenChanged(bool wasFrozen)
        {
            if (wasFrozen == IsFrozen)
                return;

            double now = realtime();
            if (IsFrozen)
                frozenSince = now;
            else
                frozenTotal += now - frozenSince;
        }
    }
}
```

`Tests/EditMode/SessionClockTests.cs` (agent), realtime giả tay chỉnh `t`:

| Input | Kỳ vọng |
|---|---|
| `t` 0 → 10 | `Now` tăng 10 |
| `t` 10: nền; `t` 15: hết nền; `t` 20 | `Now` từ 10 lên 15 |
| `t` 0: `Pause`; `t` 3: nền; `t` 5: `Resume`; `t` 8: hết nền; `t` 9 | `Now` = 1, tăng đúng 1 sau `t` 8 |
| `Pause`, `Pause`, `Resume` | `IsFrozen` vẫn `true` |
| `Resume` khi không có `Pause` | `LogError`; `Now` không đổi; `Pause` kế đóng băng bình thường |
| đọc `Now` lúc đang đóng băng, `t` tăng | `Now` đứng yên |

---

## GĐ6 — xong thì event của một màn mang ngữ cảnh của đúng lần mở đó; lối mở không để lại giá trị cho lần sau

```
lối mở (dự án) ──Request+ · DiscardRequest+──► OpenContext<T>+ (Abstractions/Foundations/Analytics)
màn (dự án) ──Open()+ · Open(mặc định)+ · Close+──► OpenContext<T>
event của màn (dự án) ──Current+ · Last+──► tham số lúc dựng event, trước Track
```

Mỗi màn một instance, kiểu ngữ cảnh (enum, struct) là từ vựng của dự án. Màn chỉ mở qua lối mở gọi `Open()`; màn tự mở
được (tab, tự bật) gọi `Open(mặc định)`.

**Phần được gọi** — `Runtime/Abstractions/Foundations/Analytics/OpenContext.cs`:

```csharp
using UnityEngine;

namespace Horcrux.Runtime.Abstractions.Analytics
{
    /// <summary>
    /// Context (placement, source) of one opening of a screen, for that screen's events. An entry point requests it
    /// before opening; the screen consumes the request once, so a later opening never inherits it. Main thread only.
    /// </summary>
    public sealed class OpenContext<TContext> where TContext : struct
    {
        private TContext requested;
        private bool hasRequest;

        public bool IsOpen { get; private set; }

        /// <summary>Context of the opening in progress; default while closed.</summary>
        public TContext Current { get; private set; }

        /// <summary>Context of the latest opening, kept after Close for results that arrive after the screen closed.</summary>
        public TContext Last { get; private set; }

        /// <summary>Entry point, before it opens the screen. A second request before Open replaces the first.</summary>
        public void Request(TContext context)
        {
            requested = context;
            hasRequest = true;
        }

        /// <summary>Entry point requested but the screen did not open (already open, blocked).</summary>
        public void DiscardRequest()
        {
            hasRequest = false;
        }

        /// <summary>Screen that only opens through entry points: a missing request is a wiring bug.</summary>
        public TContext Open()
        {
            if (hasRequest)
                return Begin(requested);

            // An empty context shows on the dashboard as a hole; the previous opening's would look valid.
            Debug.LogError($"[OpenContext<{typeof(TContext).Name}>]: opened without Request — an entry point does not set its context.");
            IsOpen = true;
            Current = default;
            return default;
        }

        /// <summary>Screen that also opens by itself (tab, auto-open): no request means <paramref name="whenNotRequested"/>.</summary>
        public TContext Open(TContext whenNotRequested)
        {
            return Begin(hasRequest ? requested : whenNotRequested);
        }

        /// <summary>
        /// Screen closed. True only for the first Close of an opening: its end event goes out once, with
        /// <paramref name="closed"/>. Inside OnDisable, activeSelf is already false and cannot tell.
        /// </summary>
        public bool Close(out TContext closed)
        {
            closed = Current;
            if (!IsOpen)
                return false;

            IsOpen = false;
            Current = default;
            return true;
        }

        private TContext Begin(TContext context)
        {
            hasRequest = false;
            IsOpen = true;
            Current = context;
            Last = context;
            return context;
        }
    }
}
```

`Tests/EditMode/OpenContextTests.cs` (agent), ngữ cảnh là enum `{ None, A, B, Fallback }`:

| Input | Kỳ vọng |
|---|---|
| `Request(A)`, `Open(Fallback)` | trả `A`; `Current` = `Last` = `A`; `IsOpen` |
| như trên, `Close(out _)`, `Open(Fallback)` | trả `Fallback`: yêu cầu chỉ dùng một lần |
| `Open(Fallback)` không có yêu cầu | trả `Fallback` |
| `Request(A)`, `Request(B)`, `Open(Fallback)` | trả `B` |
| `Request(A)`, `DiscardRequest()`, `Open(Fallback)` | trả `Fallback` |
| `Request(A)`, `Open()` | trả `A`, không log |
| `Request(A)`, `Open()`, `Close(out _)`, `Open()` | lần hai `LogError`, trả `None`; `IsOpen`; `Last` vẫn `A` |
| `Request(A)`, `Open()`, `Close(out c)` | trả true, `c` = `A`; `IsOpen` false; `Current` = `None`; `Last` = `A` |
| như trên, `Close(out c)` lần hai | trả false, `c` = `None` |
| `Close(out c)` chưa từng `Open` | trả false, `c` = `None` |
| `Open(A)`, `Open(B)` không `Close` | `Current` = `Last` = `B` |

---

## GĐ7 — xong thì build debug in mỗi event gửi đi hay bị bỏ im lặng ra log, cùng dòng với recorder

```
AnalyticsService ──echoToLog+ && Debug.isDebugBuild──► AnalyticsPipeline.EchoesToLog+
AnalyticsPipeline ─ Send ─► IAnalyticsSink
                  ├─ EchoSent+ ──────────────────────► Debug.Log "[Analytics]: sent name|key=value|…"
                  └─ EchoDropped+ (filter · queue full · sink unavailable) ─► Debug.Log "[Analytics]: dropped name — lý do"
AnalyticsPipeline.EchoSent ─┬─► AnalyticsLine+ (Implementations/Foundations/Analytics)
AnalyticsRecorderSink.Send ─┘
```

Event vi phạm hợp đồng đã có `LogError` nêu tên; echo chỉ thêm ba ngả bỏ chưa nêu tên event. Dòng log và dòng recorder
chung một hàm, nên dòng đọc từ logcat so thẳng được với kỳ vọng của test.

**Host** — `AnalyticsService.cs` › field, thêm dưới `durableCapacity`:

```csharp
        [SerializeField, Tooltip("Development builds and Editor: log every event sent or dropped, as 'name|key=value|…'.")]
        private bool echoToLog = true;
```

› `Init`, thêm dưới dòng dựng pipeline:

```csharp
            pipeline = new AnalyticsPipeline(sink, queueCapacity, durableCapacity);
            // Release builds neither pay for the text nor put event content in the device log.
            pipeline.EchoesToLog = echoToLog && Debug.isDebugBuild;
```

**Cửa ghi** — `AnalyticsPipeline.cs`, thêm `using System.Text;` dưới `using System.Collections.Generic;`. Field, thêm dưới
`pendingUserProperties`:

```csharp
        private readonly List<KeyValuePair<string, string>> pendingUserProperties = new();
        private readonly StringBuilder echoLine = new();
```

› API, thêm dưới `PendingCount`:

```csharp
        public int PendingCount => queueCount;

        /// <summary>Logs every event sent, or dropped without an error, as the recorder's line. Allocates per event.</summary>
        public bool EchoesToLog { get; set; }
```

› `Track`, nhánh filter chặn, thêm dưới `ReportFiltered(name);`:

```csharp
            if (filter != null && !filter.IsAllowed(name))
            {
                ReportFiltered(name);
                EchoDropped(name, "filter");
                return;
            }
```

› `Track`, nhánh hàng thường đầy, thêm dưới `droppedFullCount++;`:

```csharp
                droppedFullCount++;
                EchoDropped(name, "queue full");
```

› `Send`, đoạn cũ:

```csharp
                sink.Send(record.Name, new ReadOnlySpan<AnalyticsParameter>(parameters,
                    slot * limits.MaxParameterCount, record.ParameterCount));
```

đoạn mới — echo sau `Send` trong `try`, nên sink ném thì không có dòng `sent`:

```csharp
                var sent = new ReadOnlySpan<AnalyticsParameter>(parameters, slot * limits.MaxParameterCount,
                    record.ParameterCount);
                sink.Send(record.Name, sent);
                EchoSent(record.Name, sent);
```

› `DropRegularRecords`, thêm trên `Release(slot);` trong vòng lặp:

```csharp
                EchoDropped(records[slot].Name, "sink unavailable");
                Release(slot);
```

› Class Methods, thêm trên `ReportDroppedFull`:

```csharp
        private void EchoSent(string name, ReadOnlySpan<AnalyticsParameter> parameters)
        {
            if (!EchoesToLog)
                return;

            echoLine.Clear().Append("[Analytics]: sent ");
            Debug.Log(AnalyticsLine.Append(echoLine, name, parameters).ToString());
        }

        private void EchoDropped(string name, string reason)
        {
            // Contract breaches already log an error; these drops are otherwise silent or only counted.
            if (EchoesToLog)
                Debug.Log($"[Analytics]: dropped {name} — {reason}");
        }
```

`AnalyticsRecorderSink.cs` › `Send`, đoạn cũ:

```csharp
            builder.Clear().Append(name);
            for (int i = 0; i < parameters.Length; i++)
                builder.Append('|').Append(parameters[i].Key).Append('=').Append(parameters[i].FormatValue());

            lines.Add(builder.ToString());
```

đoạn mới:

```csharp
            lines.Add(AnalyticsLine.Append(builder.Clear(), name, parameters).ToString());
```

**Phần được gọi** — `Runtime/Implementations/Foundations/Analytics/AnalyticsLine.cs`:

```csharp
using System;
using System.Text;
using Horcrux.Runtime.Abstractions.Analytics;

namespace Horcrux.Runtime.Implementations.Analytics
{
    /// <summary>
    /// Text of one event, "name|key=value|…". The recorder and the log echo both write it, so a line read from a device
    /// log compares with a test's expected line.
    /// </summary>
    internal static class AnalyticsLine
    {
        public static StringBuilder Append(StringBuilder builder, string name, ReadOnlySpan<AnalyticsParameter> parameters)
        {
            builder.Append(name);
            for (int i = 0; i < parameters.Length; i++)
                builder.Append('|').Append(parameters[i].Key).Append('=').Append(parameters[i].FormatValue());

            return builder;
        }
    }
}
```

`Tests/EditMode/Analytics/AnalyticsPipelineTests.cs` thêm; case GĐ1 giữ nguyên vì `EchoesToLog` mặc định false:

| Input | Kỳ vọng |
|---|---|
| `EchoesToLog` true; `e1` ghi `a="x"`; Flush | log `[Analytics]: sent e1\|a=x`; recorder có dòng `e1\|a=x` |
| `EchoesToLog` true; filter chặn `e1`; Track hai lần | `LogWarning` của GĐ2 một lần; log `[Analytics]: dropped e1 — filter` mỗi lần; 0 dòng |
| `EchoesToLog` true; hàng thường đầy; Track `e2`; Flush | log `[Analytics]: dropped e2 — queue full`, rồi `LogWarning` kèm số như GĐ1 |
| `EchoesToLog` true; sink `Unavailable`; Track `e1`; Flush | log `[Analytics]: dropped e1 — sink unavailable` |
| `EchoesToLog` true; `WriteParameters` ném | `LogError` như GĐ1, không dòng `dropped` |
| `EchoesToLog` true; sink ném trong `Send` | `LogError`, không dòng `sent` |
| `EchoesToLog` false; Track `e1`, Flush | không log (`LogAssert.NoUnexpectedReceived`) |

---

## GĐ8 — xong thì phần UI dùng lại ở nhiều màn gửi ngữ cảnh (placement) của màn đang chứa nó, đọc lúc bấm

```
màn (dự án) ──implements──► IUiContextSource<T>+ (Abstractions/Foundations/Analytics), trên gốc màn; Context đọc trạng thái (tab)
phần UI được track (dự án) ──UiContext.TryResolve+──► IUiContextSource<T> gần nhất phía trên ──Context──► tham số event
cú bấm: phản hồi click (gồm analytics) ─► rồi mới handler (đổi tab, đóng màn)
test prefab (dự án) ──UiContext.TryResolve, cùng hàm──► mọi phần được track trong mỗi prefab màn: false là đỏ
```

Ngữ cảnh là thuộc tính của màn chứa, không của nút: ô khai trên phần dùng chung (nút đóng, nút mở cửa hàng) theo prefab lồng
mang giá trị của màn gắn đầu tiên tới mọi màn. Màn khai một lần trên gốc; phần UI tìm lên cha lúc gửi. Kiểu ngữ cảnh (enum,
chuỗi) là từ vựng của dự án. Ô ghi đè trên phần UI, nếu dự án cần, kiểm ở caller trước `TryResolve`. Gửi trước handler của cú
bấm, vì handler đổi tab, đóng màn thì đọc ra màn mới. Khác GĐ6: `OpenContext` trả *màn này mở từ đâu*, GĐ này trả *phần UI
này nằm ở màn nào*.

**Phần được gọi** — `Runtime/Abstractions/Foundations/Analytics/IUiContextSource.cs`:

```csharp
namespace Horcrux.Runtime.Abstractions.Analytics
{
    /// <summary>
    /// Context (placement) of every tracked element inside one screen, declared once on that screen's root. A screen
    /// whose context follows its state (the selected tab) reads that state here, so the value is the one at send time.
    /// </summary>
    public interface IUiContextSource<TContext>
    {
        TContext Context { get; }
    }
}
```

`Runtime/Abstractions/Foundations/Analytics/UiContext.cs`:

```csharp
using UnityEngine;

namespace Horcrux.Runtime.Abstractions.Analytics
{
    /// <summary>
    /// Context of a UI element, taken from the nearest screen above it. Parts reused across screens (close button,
    /// shop button) carry no context of their own, so each screen reports its own. Call it before the click handler
    /// runs: the handler may switch tab or close the screen.
    /// </summary>
    public static class UiContext
    {
        /// <summary>
        /// Context of the nearest <see cref="IUiContextSource{TContext}"/> on <paramref name="element"/> or a parent,
        /// inactive ones included so an audit reaches hidden elements. False, with <c>default</c>, when none exists.
        /// </summary>
        public static bool TryResolve<TContext>(Component element, out TContext context)
        {
            IUiContextSource<TContext> source = element.GetComponentInParent<IUiContextSource<TContext>>(true);
            if (source == null)
            {
                context = default;
                return false;
            }

            context = source.Context;
            return true;
        }
    }
}
```

`Tests/EditMode/UiContextTests.cs` (agent), nguồn thử là MonoBehaviour `IUiContextSource<string>` có `Context` chỉnh tay:

| Input | Kỳ vọng |
|---|---|
| màn (nguồn `"a"`) › khung › nút | true, `"a"` |
| màn (`"a"`) › popup con (`"b"`) › nút | true, `"b"`: nguồn gần nhất thắng |
| nguồn nằm trên chính nút | true, nguồn của nút |
| màn (`"a"`) đang tắt › nút | true, `"a"` |
| nút không dưới nguồn nào | false, `null` |
| nguồn `string`, gọi `TryResolve<int>` | false, `0`: kiểu ngữ cảnh khác không lẫn |
| `TryResolve` ra `"a"`, đổi `Context` sang `"b"`, gọi lại | `"b"`: đọc lúc gọi, không chụp lúc gắn |

---

## Chuyển dự án (agent)

| Chỗ | Đổi |
|---|---|
| dự án | không ở Plan này: event, placement, chống gian lận, adapter Zego là việc riêng sau khi developer gõ xong. Riêng ngữ cảnh mở màn: `Event_IAP_TRACK` bỏ ba biến static (`requestedPlacement`, `lastShopPlacement`, `openShop`), giữ một `OpenContext<PLACEMENT>`, end của shop gửi khi `Close` trả true với placement là `closed`; asmdef `Core` tham chiếu `com.horcrux.runtime`; test snapshot `IapTrack_*` của dự án phải xanh nguyên |
| dự án — user id, `audience_track` | nguồn adid (`FirebaseService.SetUserIdFromAdjustAsync`) bỏ hạn chờ riêng và cổng `RegisterOnUserIdSettled`: có adid lúc nào gọi `IAnalyticsService.SetUserId` lúc đó · `UserSegmentTrackingBridge` bỏ hàng giữ và khoá `audience_start_pending`: `start` khai `Durable \| AwaitUserId`, `switch` khai `AwaitUserId`, Track ngay trong handler `UserSegmentChanged` — phân tập nằm trong `BasePersistenceDataCollection` nên journal xuống đĩa cùng lượt với tập vừa xếp · `AnalyticsJournalBootStep` xếp ngay sau bước save, trước `user_segmentation_host`, không thì `start` lúc boot nằm RAM chờ gắn journal và mất khi app chết · kịch bản 5a, 5b, dấu hiệu hỏng của `Assets/_Modules/Tracking/AudienceTrack.md` phải còn đúng |
| dự án — ngữ cảnh UI (`ui_track`) | `UiTrackPlacement`, `UiTrackPlacementByTab` giữ nguyên component (GUID trên prefab không đổi), đổi sang `IUiContextSource<string>` (`Placement` thành `Context`); xoá `IUiTrackPlacement` cùng `.meta`; `UiClickTracking.ResolvePlacement` giữ ô ghi đè của nút, rỗng thì `UiContext.TryResolve`; asmdef chứa `UiClickTracking` tham chiếu `com.horcrux.runtime`. Nghiệm thu: grep `IUiTrackPlacement` ra 0 dòng; `UiTrackPopupPrefabTests` xanh nguyên, bỏ nguồn khỏi một màn thì đỏ |
| `docs/Runtime/Analytics/Analytics.md` + `.html` | mới, từ code: hợp đồng ở cửa ghi, ba loại delivery, cửa sổ mất và trùng, đồng hồ phiên, *Trước khi chạy* gộp hai Editor setup trên; cách khai event của dự án: nhãn bằng enum, event nhiều action mỗi action một struct, bảng *(event, action) → khoá* ghi cả khoá cố ý không có để trả lời QA; mục *Event không qua cửa ghi*: SDK nào tự gửi event lên cùng backend, dự án giữ bảng *event, action → bên gửi (game, SDK) → file* trong tài liệu tracking của mình |
| chơi thử trên máy | theo bảng Kịch bản với DeviceProbe: `events --log` chạy nền, cuối buổi `timeline --expect` với file `.expect` của dự án và `timeline --name <event> --keys <khoá>` cho event nhiều action; số `ad_impression` so với số lượt quảng cáo đã hiện — event SDK gửi thẳng không qua recorder nên chỉ kiểm được ở đây |
| `Editor/DeviceProbe/Tools~/device.py` `timeline` + `docs/Editor/DeviceProbe.md` | đọc thêm dòng `[Analytics]: sent` của tag Unity như một nguồn event, so được với `--expect`; nghiệm thu trên log của build debug đầu tiên chạy bản này |
| `Plans/SystemPlan.md` › bảng hệ, hàng 12 · bảng *Hệ đã có plan chi tiết*, hàng §12 | trỏ sang `docs/Runtime/Analytics/Analytics.md`, ghi các điểm lệch có chủ ý so với §12 (một sink, không filter "một lần trong đời") |
| Plan này | xoá cùng `.meta`; grep con trỏ chết trong `Assets/Horcrux` |

## Không làm · Mở rộng sau

| | Phương án | Vì sao |
|---|---|---|
| bỏ | fan-out nhiều sink (§12 cũ) | mỗi dự án đang có một backend phân tích; Adjust doanh thu đi đường riêng. Thêm sau là một sink gộp, pipeline không đổi |
| bỏ | filter, cờ "một lần trong đời" trong Horcrux | cờ phải nằm trong save cạnh sự thật của dự án; đặt cờ rồi Track `Durable` trong cùng đoạn đồng bộ đã cho đủ nguyên tử |
| bỏ | filter đọc tham số (bỏ event có nguồn cheat của user thật) | nơi phát biết nguồn và bỏ được ở đó; filter đọc tham số phải chạy sau `WriteParameters`, hợp đồng nặng thêm cho một ca |
| bỏ | `Log(string, Dictionary)` hay nhận `IAnalyticsEvent` không generic | cấp phát và boxing ở chỗ gọi dày nhất; typo tên chỉ lộ trên dashboard |
| bỏ | cắt cụt text dài, sửa hộ tên sai | dashboard có hàng mà sai nghĩa; từ chối cả event kèm `LogError` thì lộ ngay lúc chơi thử |
| bỏ | gửi ngay trong Track | lời gọi vendor rơi vào giữa gameplay, và event trong một frame không gom được một lượt |
| bỏ | Durable cho mọi event | mỗi lần ghi đĩa là một `PlayerPrefs.Save` trên main thread; chỉ loại hiếm đáng giá đó |
| bỏ | "đúng một lần" cho Durable | Firebase không xác nhận đã nhận; chọn ít nhất một lần, cửa sổ trùng là các event Durable của flush cuối trước khi chết |
| bỏ | event bù mang thời điểm gốc | Firebase gắn thời điểm lúc `LogEvent`; cần thì dự án thêm tham số thời điểm vào event đó |
| bỏ | user property chụp theo từng event | Firebase giữ property ở cấp user; property đổi giữa hai flush áp cho cả hàng chờ |
| bỏ | hàng lệnh SDK (FIFO) cho user id, property | chỉ giá trị cuối có nghĩa: giữ ý muốn đang chờ, gửi một lần ở flush |
| bỏ | giữ mọi event Track sau một event đang chờ user id | thứ tự tuyệt đối nhưng chặn cả luồng event lúc boot tới hết hạn chờ; event cùng chuỗi khai cùng `AwaitUserId` là đủ |
| bỏ | `SetUserId(null)` khi hết chờ | null xoá user id tới hết phiên; hết chờ chỉ thả event đang giữ, id về muộn vẫn gửi |
| bỏ | một struct cho mọi action của event, trường nullable | action lặng lẽ thiếu khoá hay mang khoá của action khác; QA báo thiếu khoá mà không ai biết action nào đúng spec |
| bỏ | nhãn enum đổi sang kiểu chữ khác (snake_case), hay thuộc tính đặt chữ riêng | tên member là giá trị gửi đi, không có bản thứ hai; chữ không viết được thành tên thì `Write(string)` với một hằng |
| bỏ | nhãn dựng ở call site (`ToString()` của enum, ghép tiền tố với tên vật); logic game so chuỗi nhãn | `ToString()` lệch chữ với event khác gửi cùng vật, chuỗi ghép không grep được; nhãn đổi theo spec thì logic so chuỗi hỏng im lặng. Logic so giá trị enum; nhãn ghép thì mỗi giá trị một member, hoặc tách hai tham số |
| bỏ | tham số dạng số trên wire mặc định | lớp nối của dự án chọn `sendsNumbersAsText`; một chỗ quyết cho cả dự án |
| bỏ | đồng hồ riêng cho từng event có thời lượng | hai đồng hồ trừ nền khác nhau cho ra hai số không so được |
| bỏ | một `OpenContext` chung trong `AnalyticsService` | lối mở màn này đè ngữ cảnh màn kia; mỗi màn một instance do dự án giữ |
| bỏ | `OpenContext` tự ghi ngữ cảnh vào event | event là kiểu của dự án; dự án đặt trường từ `Current` lúc dựng event |
| bỏ | yêu cầu tự hết hạn theo thời gian | độ trễ từ lối mở tới show tuỳ màn; xoá ở `Open` và `DiscardRequest` đã đủ |
| bỏ | `Close` theo token của từng lần mở | chưa có ca hai lần mở cùng màn chồng nhau; mở lại trước `Close` thay lần đang mở |
| bỏ | placement khai thành ô trên từng nút (§10 cũ) | phần dùng chung theo prefab lồng mang một giá trị tới mọi màn; ô chỉ còn để ghi đè |
| bỏ | pipeline hay nút tự tìm ngữ cảnh rồi ghi vào event | event là kiểu của dự án; dự án đặt trường từ `TryResolve` lúc dựng event |
| bỏ | gộp `IUiContextSource` với `OpenContext` | hai câu hỏi khác: phần UI nằm ở màn nào, màn mở từ lối nào; một màn có thể cần cả hai |
| bỏ | cache kết quả `TryResolve` trên phần UI | chạy một lần mỗi cú bấm; cache sai khi phần UI đổi cha hay màn đổi tab |
| sau | Editor audit dùng chung quét mọi prefab màn tìm phần được track không ra ngữ cảnh | khi dự án thứ hai cần; giờ test EditMode của dự án gọi thẳng `TryResolve`, cùng hàm runtime dùng |
| sau | mọi event chờ user id | đổi mặc định `Delivery` của event dự án; pipeline đã hỗ trợ |
| sau | một nguồn spec cho mỗi dự án: mỗi hàng *(event, action) → khoá → bên gửi (game, SDK)*, hàng game kèm mọi chỗ Track (file:dòng, nhãn gửi), kể cả đường cheat, khôi phục, để thấy cặp không ai gửi và chỗ gửi lệch nhãn; từ đó sinh test khoá qua `AnalyticsRecorderSink` cho hàng game gửi và file `--expect` của DeviceProbe `timeline` cho mọi hàng — so theo cặp (event, action), mọi event đủ khoá và không mang khoá spec không khai, không dừng ở "có ít nhất một event khớp" | khi dự án có từ ba file `.expect` viết tay: bảng chép tay ở ba chỗ (spec, test, `.expect`) bắt đầu lệch nhau và sót cặp |
| sau | event sổ nhận–dùng tài nguyên (`in` ở cửa ghi ví kèm số dư sau, `out` ở chỗ dùng có ngữ cảnh ván, lượt miễn phí ghi nhận rồi trừ) | luật của ví, không của cửa ghi analytics: thuộc `Horcrux_SpendGate_Plan.md`. Phép kiểm sổ liền mạch (mỗi tài nguyên: số dư sau của event trước ± lượng = số dư sau của event này) chạy trên dòng `AnalyticsRecorderSink` và `timeline`, đi cùng công cụ so spec ở hàng trên |
| sau | bật echo trên build phát hành từ cheat | khi QA kiểm tracking trên build phát hành; pipeline đã có `EchoesToLog` |
