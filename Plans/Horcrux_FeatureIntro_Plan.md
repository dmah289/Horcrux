# Plan — `FeatureIntro`: chọn tính năng nội dung cần giới thiệu lần đầu gặp, nhớ tập đã giới thiệu trong save

Bản tạm: category-jam `Assets/_CategoryJam/Scripts/FeatureIntro/Core/` (namespace đã là Horcrux, nằm nhờ `CategoryJam.Gameplay`), tài liệu `Assets/_CategoryJam/Bridge/BlockerIntro.md`.
**Phụ thuộc:** không — gõ lúc nào cũng được.
Kiểm (từ gốc dự án): `bash "Assets/Horcrux/Editor/CompileCheck/Tools~/verify.sh" --csproj com.horcrux.runtime.csproj,CategoryJam.Gameplay.csproj,Assembly-CSharp.csproj --tests Horcrux.EditModeTests,CategoryJam.EditModeTests`.

## Kịch bản

`TFeature` là enum của dự án (ví dụ `Feature { First, Second, Third }`); "có trong nội dung" do caller trả qua predicate.

| Tình huống | Hệ làm gì | Caller/người chơi thấy |
|---|---|---|
| nội dung không có tính năng nào chưa giới thiệu | `TryPickPending` trả false | caller đi tiếp, không màn giới thiệu |
| nội dung có hai tính năng mới (`Third`, `Second`) | trả cái giá trị enum nhỏ hơn (`Second`) | một màn giới thiệu; `Third` chờ nội dung sau có nó |
| tính năng đã giới thiệu có trong nội dung | bỏ qua, xét cái kế | không giới thiệu lại |
| caller chọn rồi người chơi rời trước khi xem xong | không gọi `MarkIntroduced`, tập không đổi | lần gặp sau giới thiệu lại |
| `MarkIntroduced` hai lần | ghi tên giá trị enum một lần | tập không trùng |
| mở lại app | tập nạp lại từ save | không giới thiệu lại |
| save nạp lại thay cả object `Value` | đọc entry mỗi lần gọi, không giữ object cũ | thấy tập vừa nạp |
| app chết trước lượt autosave kế | dấu vừa ghi mất | giới thiệu lại một lần |
| đổi tên giá trị enum | tên cũ trong save không khớp | tính năng đó giới thiệu lại một lần |
| `Key` entry trống trên asset collection | collection `LogError` `has an empty key`, bỏ entry khỏi lượt nạp: `Value` null, `TryPickPending` ném | Console đỏ lúc boot và mỗi lần caller hỏi; không màn giới thiệu nào |

## Flow

```
Dự án: đầu nội dung (level, màn) ──► FeatureIntroduction<TFeature>.TryPickPending(isPresent, out f)   Abstractions/…/FeatureIntroduction.cs
  │      ├─ Priority = Enum.GetValues(TFeature): duyệt theo giá trị
  │      └─ bỏ f đã có trong IntroducedIds, trả f đầu tiên isPresent nhận
  ├─ dự án hiện màn giới thiệu f, chờ người chơi xem xong
  └─ MarkIntroduced(f) ──► _progress.Value.IntroducedIds += f.ToString()                              Abstractions/…/FeatureIntroProgress.cs
                              └─ PersistenceDataEntry ──► BasePersistenceDataCollection.FeatureIntroProgress ──► autosave
                                                          Abstractions/…/BasePersistenceDataCollection.FeatureIntro.cs

Abstractions/… = Runtime/Abstractions/Foundations/FeatureIntro/ · dự án giữ enum tính năng, predicate "có trong nội dung", màn giới thiệu, chỗ gọi
```

## GĐ1 — xong thì mọi dự án dùng Horcrux chọn được tính năng cần giới thiệu, tập đã giới thiệu lưu qua collection gốc

```
  dự án: enum + predicate ──► Horcrux Foundations/FeatureIntro+ (FeatureIntroProgress, FeatureIntroduction<TFeature>)
                                 entry ──► BasePersistenceDataCollection.FeatureIntroProgress+ (partial mới)
  dự án: Scripts/FeatureIntro/Core/ ── xoá (Chuyển dự án)
```

**Editor setup**

1. Gõ ba file dưới vào `Runtime/Abstractions/Foundations/FeatureIntro/`. Trước khi về Editor, agent chạy khối Chuyển dự án — hai bản cùng có mặt thì trùng type (`CS0433`) và trùng field serialize `featureIntroProgress` giữa lớp gốc và lớp con.
2. Asset collection của dự án › mục Feature Intro › `Key` giữ nguyên; `git diff` asset không đổi key.

`Runtime/Abstractions/Foundations/FeatureIntro/FeatureIntroProgress.cs` — file mới:

```csharp
using System;
using System.Collections.Generic;

namespace Horcrux.Runtime.Abstractions.FeatureIntro
{
    /// <summary>Save model. Field names are the wire format.</summary>
    [Serializable]
    public sealed class FeatureIntroProgress
    {
        public List<string> IntroducedIds = new();
    }
}
```

`Runtime/Abstractions/Foundations/FeatureIntro/BasePersistenceDataCollection.FeatureIntro.cs` — file mới:

```csharp
using Horcrux.Runtime.Abstractions.FeatureIntro;
using Horcrux.Runtime.Utilities;
using UnityEngine;

namespace Horcrux.Runtime.Abstractions.Persistence
{
    // Lives in the system folder: the persistence foundation stays unaware of which systems save through it.
    public abstract partial class BasePersistenceDataCollection
    {
        [Splitter("Feature Intro")]
        [SerializeField, MarkedPersistence]
        // Not private: the entry scan reads fields off the derived type, and reflection skips a base class's privates.
        // Name is the asset's YAML key: renaming drops the filled Key, the entry is rejected and Value stays null.
        protected internal PersistenceDataEntry<FeatureIntroProgress> featureIntroProgress;

        public PersistenceDataEntry<FeatureIntroProgress> FeatureIntroProgress => featureIntroProgress;
    }
}
```

`Runtime/Abstractions/Foundations/FeatureIntro/FeatureIntroduction.cs` — file mới:

```csharp
using System;
using Horcrux.Runtime.Abstractions.Persistence;

namespace Horcrux.Runtime.Abstractions.FeatureIntro
{
    /// <summary>
    /// Picks the content feature to introduce the first time the player meets it. Priority is ascending enum value; one
    /// feature per pick, a second new feature waits for the next content that contains it.
    /// </summary>
    /// <remarks>The saved id is the enum member name: renaming a member forgets it was introduced.</remarks>
    public sealed class FeatureIntroduction<TFeature> where TFeature : struct, Enum
    {
        // Enum.GetValues sorts by value: that order is the priority.
        private static readonly TFeature[] Priority = (TFeature[])Enum.GetValues(typeof(TFeature));

        private readonly PersistenceDataEntry<FeatureIntroProgress> _progress;

        public FeatureIntroduction(PersistenceDataEntry<FeatureIntroProgress> progress) => _progress = progress;

        /// <summary>First feature by priority that <paramref name="isPresent"/> accepts and is not introduced yet.</summary>
        public bool TryPickPending(Predicate<TFeature> isPresent, out TFeature feature)
        {
            foreach (var candidate in Priority)
            {
                if (IsIntroduced(candidate) || !isPresent(candidate)) continue;
                feature = candidate;
                return true;
            }

            feature = default;
            return false;
        }

        // Reads the entry each call: a save reload replaces Value with a new object.
        public bool IsIntroduced(TFeature feature) => _progress.Value.IntroducedIds.Contains(feature.ToString());

        /// <summary>Call once the player has seen the introduction through; leaving earlier keeps it pending.</summary>
        public void MarkIntroduced(TFeature feature)
        {
            if (IsIntroduced(feature)) return;
            // In-place edit rides the collection's autosave: losing it shows the introduction once more, which is harmless.
            _progress.Value.IntroducedIds.Add(feature.ToString());
        }
    }
}
```

`Tests/EditMode/FeatureIntroductionTests.cs` (agent; enum `Feature { First = 0, Second = 1, Third = 2 }`, entry `new PersistenceDataEntry<FeatureIntroProgress> { Value = new FeatureIntroProgress() }`):

| Case | Input | Kỳ vọng |
|---|---|---|
| không gì có mặt | `TryPickPending(_ => false)` | false |
| hai tính năng mới | có mặt `{Third, Second}` | true, `Second` |
| bỏ cái đã giới thiệu | `MarkIntroduced(Second)`; có mặt `{Second, Third}` | true, `Third` |
| chỉ cái đã giới thiệu có mặt | `MarkIntroduced(First)`; có mặt `{First}` | false |
| chọn mà chưa đánh dấu | `TryPickPending(_ => true)` | `IsIntroduced(First)` false |
| đánh dấu hai lần | `MarkIntroduced(First)` ×2 | `IntroducedIds` = `["First"]` |
| sống qua nạp lại | `MarkIntroduced(Second)`; `WritePayload()` → entry mới `ReadPayload` → instance mới | `Second` true, `First` false |
| entry nạp lại tại chỗ | `entry.ReadPayload("{\"IntroducedIds\":[\"Second\"]}")` sau khi tạo instance | `IsIntroduced(Second)` true. Đối chứng: giữ `_progress.Value` ở constructor làm case đỏ |

## Chuyển dự án (agent)

| Chỗ | Đổi |
|---|---|
| bản tạm | xoá `Scripts/FeatureIntro/Core/` cả thư mục, kể cả partial `GamePersistenceDataCollection.FeatureIntro.cs` (cùng tên field nên key trên asset giữ nguyên) |
| `Bridge/BlockerIntroHost.cs` › `Init` | đọc thẳng `saveCollection.FeatureIntroProgress`, bỏ ép kiểu `GamePersistenceDataCollection` và `using CategoryJam.Gameplay.Config.Persistence` |
| test | `Tests/EditMode/FeatureIntroductionTests.cs` của dự án dời sang Horcrux `Tests/EditMode/`, namespace `Horcrux.Tests`, comment tiếng Anh |
| `docs/Runtime/FeatureIntro/FeatureIntro.md`, `.html` | tạo từ phần cơ chế của `Bridge/BlockerIntro.md`, tên trung tính: thứ tự ưu tiên là giá trị enum · id lưu là tên giá trị · mốc gọi `MarkIntroduced` thuộc caller · độ bền theo autosave · "Trước khi chạy": `Key` entry trên asset collection |
| `Bridge/BlockerIntro.md` | bỏ dòng bản tạm, trỏ `docs/Runtime/FeatureIntro/` |
| `Structure.md` | dòng cây `FeatureIntro/` và hàng `FeatureIntro/Core/` ở bảng nợ: xoá |
| grep | `CategoryJam` trong `Runtime/Abstractions/Foundations/FeatureIntro/` ra 0 · `FeatureIntro/` trong `.cs`, `.md` dưới `Assets/_CategoryJam/` ra 0 |
| Plan này | xoá cùng `.meta` |
| chơi thử | theo Kịch bản: xoá save, vào level đầu có blocker → popup một lần · mở lại app ở level đó → không popup; hỏng: popup lặp sau khi mở lại app, không popup nào kèm Console đỏ `has an empty key` hay `NullReferenceException` |

## Không làm · Mở rộng sau

| | Phương án | Vì sao |
|---|---|---|
| bỏ | thứ tự ưu tiên truyền riêng (mảng, comparer) | thứ tự giá trị enum đủ cho caller duy nhất; thêm tham số khi có caller cần thứ tự khác |
| bỏ | lưu id dạng số | thêm giá trị enum giữa chừng làm số cũ trỏ sai tính năng; tên chỉ lệch khi đổi tên, và lệch thì giới thiệu lại, vô hại |
| bỏ | `FlushNow` ở `MarkIntroduced` | mất một chu kỳ autosave chỉ làm màn giới thiệu hiện lại một lần; ghi ngay dành cho thứ người chơi đã trả |
| bỏ | hệ tự hiện màn, tự biết nội dung | màn và "có trong nội dung" là từ vựng dự án; hệ chỉ giữ thứ tự và tập |
| bỏ | migration cho người chơi cũ | tập trống thì người chơi cũ được giới thiệu ở lần gặp tới — đúng ý |
| sau | hàm tìm nội dung đầu tiên chứa từng tính năng (quét bộ nội dung) | khi có caller: kiểm bộ nội dung, cheat cho QA |
| sau | `IntroducedIds` null trong payload hỏng → coi như tập trống | khi save có thật payload thiếu khoá |
| sau | giá trị enum âm, alias | `Enum.GetValues` xếp theo trị không dấu (âm đứng cuối) và trả alias hai lần; thêm kiểm khi enum có thật giá trị âm |
