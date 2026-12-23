# Plan — `SpriteStackView`: ngăn xếp sprite world có trần hiển thị và đẩy lên một nấc

Bản tạm: category-jam `Scripts/Utilities/SpriteStackView.cs`, test `Tests/EditMode/SpriteStackViewTests.cs`; host `Shelf` trên `back_row/trays` của `NormalShelf.prefab` và `NormalMovingShelf.prefab`.
**Phụ thuộc:** không — gõ lúc nào cũng được.
Kiểm: `bash "<horcrux>/Editor/CompileCheck/Tools~/verify.sh" --csproj com.horcrux.runtime.csproj,Horcrux.EditModeTests.csproj --tests Horcrux.EditModeTests`; chuyển dự án `--csproj CategoryJam.Gameplay.csproj,CategoryJam.EditModeTests.csproj,com.horcrux.runtime.csproj --tests CategoryJam.EditModeTests,Horcrux.EditModeTests`.

## Kịch bản

| Tình huống | Hệ làm gì | Host / người chơi thấy |
|---|---|---|
| `SetCount(0)` hoặc số âm | dừng tween, tắt mọi `items` và `leavingItem` | ngăn xếp trống |
| `SetCount(k)` với `1 ≤ k ≤ MaxVisible` | bật `items[0..k-1]` tại `RestPositionOf(i)`, màu `itemTint` | đúng `k` lớp xếp đều theo `stepOffset` |
| `SetCount(k)` với `k > MaxVisible` | kẹp về `MaxVisible` | chỉ hiện tối đa `MaxVisible` lớp dù dữ liệu nhiều hơn |
| `PushTop(newCount)` khi còn `≥ MaxVisible` lớp | `leavingItem` trượt `leaveOffset` + mờ `1→0`; `items[0..max-1]` trượt từ `pos(i+1) → pos(i)`; lớp đáy mới hiện mờ `0→1` | vẫn giữ trần `MaxVisible` lớp nhưng cả chồng đẩy mượt lên một nấc |
| `PushTop(newCount)` khi `1 ≤ newCount < MaxVisible` | `leavingItem` trượt tan; `items[0..newCount-1]` trượt từ `pos(i+1) → pos(i)`; lớp dư tắt | chồng rút bớt một lớp, các lớp dưới trượt lên thế chỗ không nhảy khung |
| `PushTop(0)` sau khi có lớp | chỉ `leavingItem` trượt tan rồi tắt; `items` tắt hết | lớp cuối cùng biến mất mượt về phía đỉnh |
| `PushTop(0)` khi đã trống | về `SetCount(0)`, không dựng tween | đứng yên, không nháy `leavingItem` |
| `PushTop(n, delay)` với `delay > 0` | giữ nguyên hình trong `delay` rồi mới đẩy | đồng bộ nhịp chờ với vật thể ở đỉnh cất cánh |
| `PushTop(n, delay, instant: true)` | đi thẳng `SetCount(n)` | đặt tức thì cho fast-play / skip anim |
| gọi `PushTop` hay `SetCount` giữa chừng | dừng `_motion` cũ trước khi đặt mới | không chồng tween, không kẹt alpha hoặc `leavingItem` |
| `leavingItem` để trống | bỏ qua lớp thoát, phần dưới vẫn đẩy | không NRE |
| object tắt trước lần gọi đầu | chụp `_topRestPos` ở lần gọi đầu thay vì chỉ `Awake` | nạp prefab hay bật muộn vẫn đúng gốc |

## Flow

```
  host ──SetCount(n) / PushTop(n, delay, instant)──► SpriteStackView
                                                       Runtime/Utilities/UI/SpriteStackView.cs
                                                       ├─ lần đầu: CaptureRestLayout (đọc items[0].localPosition)
                                                       ├─ SetCount: dừng _motion, bật [0..VisibleItemCount), đặt RestPositionOf(i)
                                                       └─ PushTop: _motion (Sequence PrimeTween, callback static, 0 cấp phát)
                                                            ├─ leavingItem: pos(0) → pos(0)+leaveOffset, alpha → 0, tắt khi xong
                                                            └─ items[i]: pos(i+1) → pos(i) (đáy mới khi spawnsBottom: alpha 0 → tint.a)
```

## Thuật toán

| Đại lượng | Công thức |
|---|---|
| `VisibleItemCount(n, max)` | `0` khi `max ≤ 0` hoặc `n ≤ 0`; `min(n, max)` còn lại |
| `RestPositionOf(i)` | `topRestPos + (i · stepOffset.x, i · stepOffset.y, 0)` |
| Nối mượt khi đẩy | trước đẩy lớp hiển thị ở `0..v-1`; lúc đẩy `leavingItem` thế chỗ `0`, `items[i]` khởi hành từ `RestPositionOf(i + 1)` — trùng đúng pixel lớp `i + 1` ngay trước đó, 0 giật khung |
| `spawnsBottom` | `hadTop && nextVisible == items.Length`: chỉ mờ hiện lớp đáy `items[max - 1]` từ `RestPositionOf(max)` khi ngăn xếp còn giữ kín trần |

---

## GĐ1 — xong thì host hiển thị được ngăn xếp tĩnh có trần số lớp

```
  host ──SetCount(n)+ · VisibleItemCount+ · RestPositionOf+──► SpriteStackView+ ──► SpriteRenderer[] items+
```

`Runtime/Utilities/UI/SpriteStackView.cs` — file mới:

```csharp
using Horcrux.Runtime.Utilities;
using UnityEngine;

namespace Horcrux.Runtime.Utilities.UI
{
    /// <summary>
    /// Ngăn xếp sprite world có trần số lớp hiển thị (0 cấp phát lúc chạy): mọi renderer đặt sẵn trên prefab,
    /// gọi <see cref="SetCount"/> để đặt tức thì.
    /// </summary>
    public class SpriteStackView : MonoBehaviour
    {
        #region Properties

        [Splitter("References")]
        [Tooltip("Các lớp nghỉ xếp từ đỉnh xuống đáy (index 0 = lớp đỉnh). Độ dài mảng là số lớp tối đa hiển thị.")]
        [SerializeField] private SpriteRenderer[] items;

        [Splitter("Layout")]
        [Tooltip("Bước dịch cục bộ giữa hai lớp liên tiếp (index i đặt ở đỉnh + i × stepOffset).")]
        [SerializeField] private Vector2 stepOffset = new(0f, -0.072f);
        [Tooltip("Màu tint đồng đều cho toàn bộ lớp trong ngăn xếp.")]
        [SerializeField] private Color itemTint = Color.white;

        private Vector3 _topRestPos;
        private bool _hasRestLayout;
        private int _visibleCount;

        /// <summary>Số lớp tối đa hiển thị cùng lúc (bằng độ dài mảng items trên prefab).</summary>
        public int MaxVisible => items != null ? items.Length : 0;

        /// <summary>Số lớp đang hiển thị sau lần đặt gần nhất.</summary>
        public int VisibleCount => _visibleCount;

        #endregion

        #region Unity Callbacks

        private void Awake() => CaptureRestLayout();

        #endregion

        #region API

        /// <summary>Số lớp hiển thị cho itemCount lớp dữ liệu, kẹp trong [0, maxVisible].</summary>
        public static int VisibleItemCount(int itemCount, int maxVisible)
        {
            if (maxVisible <= 0 || itemCount <= 0) return 0;
            return itemCount > maxVisible ? maxVisible : itemCount;
        }

        /// <summary>Vị trí cục bộ nghỉ của lớp thứ index (0 = lớp đỉnh).</summary>
        public Vector3 RestPositionOf(int index)
        {
            if (!_hasRestLayout) CaptureRestLayout();
            return new Vector3(_topRestPos.x + index * stepOffset.x, _topRestPos.y + index * stepOffset.y, _topRestPos.z);
        }

        /// <summary>Đặt tức thì số lớp hiển thị. Dùng lúc khởi tạo, thu gọn hoặc trả về pool.</summary>
        public void SetCount(int itemCount)
        {
            if (!_hasRestLayout) CaptureRestLayout();

            var count = VisibleItemCount(itemCount, MaxVisible);
            _visibleCount = count;

            if (items == null) return;
            for (int i = 0; i < items.Length; i++)
            {
                var item = items[i];
                if (item == null) continue;

                var show = i < count;
                item.gameObject.SetActive(show);
                if (!show) continue;

                item.transform.localPosition = RestPositionOf(i);
                item.color = itemTint;
            }
        }

        #endregion

        #region Class Methods

        private void CaptureRestLayout()
        {
            // Chụp ở lần gọi đầu thay vì chỉ Awake: object tắt sẵn hoặc nạp qua LoadPrefabContents vẫn chụp đúng vị trí nghỉ.
            if (items != null && items.Length > 0 && items[0] != null)
                _topRestPos = items[0].transform.localPosition;
            _hasRestLayout = true;
        }

        #endregion
    }
}
```

`Tests/EditMode/SpriteStackViewTests.cs` (agent), không asset dự án:

| Fixture | Dựng |
|---|---|
| cây | `GameObject` gốc gắn `SpriteStackView`, 5 con `SpriteRenderer` đặt gốc `items[0]` ở `(0, -0.04, 0)`, gán vào `items` qua `SerializedObject`; `stepOffset = (0, -0.1)`, `itemTint = Color(0.5, 0.6, 0.7, 1)`; `TearDown` `DestroyImmediate` |

| Case | Input | Kỳ vọng |
|---|---|---|
| kẹp biên `VisibleItemCount` | `(-1, 5)`, `(0, 5)`, `(1, 5)`, `(5, 5)`, `(8, 5)`, `(5, 0)` | `0, 0, 1, 5, 5, 0` |
| đặt dưới trần | `SetCount(3)` | `VisibleCount == 3`; `items[0..2]` bật tại `y = -0.04, -0.14, -0.24`, màu `itemTint`; `items[3..4]` tắt |
| đặt vượt trần | `SetCount(9)` | `VisibleCount == 5`; cả 5 lớp bật đúng vị trí `RestPositionOf(0..4)` |
| đặt về 0 | `SetCount(3)` rồi `SetCount(0)` | `VisibleCount == 0`; mọi `items` tắt |
| object tắt trước lần đầu | `SetActive(false)` gốc rồi `SetCount(2)` | `RestPositionOf(1)` khớp `items[0]` nghỉ + `stepOffset` |
| `stepOffset` ngang | `stepOffset = (0.2, 0)`, `SetCount(3)` | `items[2].localPosition.x == top.x + 0.4` |

---

## GĐ2 — xong thì ngăn xếp đẩy mượt lên một nấc khi lớp đỉnh rời đi

```
  host ──PushTop(newCount, delay, instant)+──► SpriteStackView ──► leavingItem+ (trượt + fade 0)
                                                               └──► items[i] (pos(i+1) → pos(i); đáy mới fade 0→1)
```

`SpriteStackView.cs` › `using` — cũ:

```csharp
using Horcrux.Runtime.Utilities;
using UnityEngine;
```

Mới:

```csharp
using Horcrux.Runtime.Utilities;
using Horcrux.Runtime.Utilities.ExtensionMethods;
using PrimeTween;
using UnityEngine;
```

`SpriteStackView.cs` › `Properties` — thêm `leavingItem`, vùng `Feel`, biến `_motion` và trạng thái chờ:

```csharp
        [Splitter("References")]
        [Tooltip("Các lớp nghỉ xếp từ đỉnh xuống đáy (index 0 = lớp đỉnh). Độ dài mảng là số lớp tối đa hiển thị.")]
        [SerializeField] private SpriteRenderer[] items;
        [Tooltip("Lớp thoát riêng diễn nhịp trượt và tan của lớp đỉnh cũ khi PushTop; để trống thì lớp đỉnh cũ tắt ngay.")]
        [SerializeField] private SpriteRenderer leavingItem;

        [Splitter("Layout")]
        [Tooltip("Bước dịch cục bộ giữa hai lớp liên tiếp (index i đặt ở đỉnh + i × stepOffset).")]
        [SerializeField] private Vector2 stepOffset = new(0f, -0.072f);
        [Tooltip("Màu tint đồng đều cho toàn bộ lớp trong ngăn xếp.")]
        [SerializeField] private Color itemTint = Color.white;

        [Splitter("Feel")]
        [Tooltip("Thời gian các lớp bên dưới trượt lên một nấc.")]
        [SerializeField, Min(0.01f)] private float pushDuration = 0.22f;
        [SerializeField] private Ease pushEase = Ease.OutCubic;
        [Tooltip("Độ dịch cục bộ của lớp đỉnh cũ trong lúc mờ dần khi PushTop.")]
        [SerializeField] private Vector2 leaveOffset = new(0f, 0.20f);
        [Tooltip("Thời gian lớp đỉnh cũ trượt và mờ hẳn.")]
        [SerializeField, Min(0.01f)] private float leaveDuration = 0.16f;

        private Vector3 _topRestPos;
        private bool _hasRestLayout;
        private int _visibleCount;
        private int _pendingNextVisible;
        private bool _pendingHadTop;
        private Sequence _motion;
```

`SpriteStackView.cs` › `API` › `SetCount` — cũ:

```csharp
        public void SetCount(int itemCount)
        {
            if (!_hasRestLayout) CaptureRestLayout();

            var count = VisibleItemCount(itemCount, MaxVisible);
```

Mới:

```csharp
        public void SetCount(int itemCount)
        {
            if (!_hasRestLayout) CaptureRestLayout();
            _motion.Stop();

            if (leavingItem != null)
                leavingItem.gameObject.SetActive(false);

            var count = VisibleItemCount(itemCount, MaxVisible);
```

`SpriteStackView.cs` › `API` › thêm sau `SetCount`:

```csharp
        /// <summary>
        /// Đẩy ngăn xếp lên một nấc sau khi lớp đỉnh rời đi: lớp đỉnh cũ trượt theo <see cref="leaveOffset"/> và mờ dần,
        /// các lớp dưới trượt lên thế chỗ; còn đủ >= <see cref="MaxVisible"/> lớp thì lớp đáy mới trồi lên từ phía sau.
        /// </summary>
        public void PushTop(int newItemCount, float delay = 0f, bool instant = false)
        {
            if (!_hasRestLayout) CaptureRestLayout();
            if (items == null || items.Length == 0) return;

            if (instant)
            {
                SetCount(newItemCount);
                return;
            }

            _motion.Stop();
            _pendingHadTop = _visibleCount > 0;
            _pendingNextVisible = VisibleItemCount(newItemCount, items.Length);

            if (delay > 0f)
            {
                _motion = Sequence.Create()
                    .ChainDelay(delay)
                    .ChainCallback(this, static stack => stack.PlayPushTransition());
            }
            else
            {
                PlayPushTransition();
            }
        }
```

`SpriteStackView.cs` › `Class Methods` › thêm sau `CaptureRestLayout`:

```csharp
        private void PlayPushTransition()
        {
            var nextVisible = _pendingNextVisible;
            var hadTop = _pendingHadTop;
            if (!hadTop && nextVisible == 0)
            {
                SetCount(0);
                return;
            }

            // Đủ trần hiển thị và trước đó có lớp đỉnh: lớp đáy mới xuất hiện từ vị trí nextVisible rồi trượt lên.
            var spawnsBottom = hadTop && nextVisible == items.Length;
            _visibleCount = nextVisible;
            var seq = Sequence.Create();

            if (hadTop && leavingItem != null)
            {
                leavingItem.gameObject.SetActive(true);
                var startPos = RestPositionOf(0);
                var endPos = new Vector3(startPos.x + leaveOffset.x, startPos.y + leaveOffset.y, startPos.z);
                leavingItem.transform.localPosition = startPos;
                leavingItem.color = itemTint;

                seq.Group(Tween.LocalPosition(leavingItem.transform, endPos, leaveDuration, pushEase))
                   .Group(Tween.Alpha(leavingItem, 0f, leaveDuration, Ease.OutQuad));
            }
            else if (leavingItem != null)
            {
                leavingItem.gameObject.SetActive(false);
            }

            for (int i = 0; i < items.Length; i++)
            {
                var item = items[i];
                if (item == null) continue;

                if (i >= nextVisible)
                {
                    item.gameObject.SetActive(false);
                    continue;
                }

                item.gameObject.SetActive(true);
                // Bắt đầu từ vị trí nghỉ của lớp kế dưới (i + 1) để nối mượt với khung hình ngay trước khi đẩy.
                item.transform.localPosition = RestPositionOf(i + 1);
                item.color = itemTint;

                if (spawnsBottom && i == nextVisible - 1)
                {
                    item.SetAlpha(0f);
                    seq.Group(Tween.Alpha(item, itemTint.a, pushDuration, Ease.OutQuad));
                }

                seq.Group(Tween.LocalPosition(item.transform, RestPositionOf(i), pushDuration, pushEase));
            }

            seq.ChainCallback(this, static stack => stack.FinishPushTransition());
            _motion = seq;
        }

        private void FinishPushTransition()
        {
            if (leavingItem != null)
                leavingItem.gameObject.SetActive(false);
        }
```

Editor setup — host mới (prefab category-jam đã nối sẵn):

| # | Thao tác | Thiếu thì hỏng ở đâu |
|---|---|---|
| 1 | Tạo node ngăn xếp (gắn `SpriteStackView`) nằm dưới `SortingGroup` tầng vẽ mong muốn | các lớp không gộp thứ tự vẽ với entity chủ |
| 2 | Tạo `N` con `SpriteRenderer` cho `items[0..N-1]` với `sortingOrder` giảm dần (đỉnh lớn nhất), đặt `items[0]` ở vị trí nghỉ đỉnh và tắt sẵn; cùng `maskInteraction` với entity chủ | lớp dưới vẽ đè lớp trên; lớp lòi khỏi `SpriteMask` |
| 3 | Tạo 1 con `SpriteRenderer` cho `leavingItem` với `sortingOrder = items[0].sortingOrder + 1` (vẫn dưới vật thể đặt trên đỉnh), tắt sẵn | để trống thì không lỗi nhưng lớp đỉnh tắt ngang không trượt tan |
| 4 | Kéo `items` (đúng thứ tự đỉnh → đáy) và `leavingItem` vào `SpriteStackView`; chỉnh `stepOffset`, `itemTint`, `leaveOffset`, `pushDuration`, `leaveDuration` | `items` rỗng thì `MaxVisible == 0`, không lớp nào hiện |

`Tests/EditMode/SpriteStackViewTests.cs` (agent) — thêm `leavingItem` vào fixture:

| Case | Input | Kỳ vọng |
|---|---|---|
| `PushTop` với `instant: true` | `SetCount(7)` → `PushTop(6, 0.08f, true)` → `PushTop(4, 0, true)` → `PushTop(0, 0, true)` | `VisibleCount`: `5 → 5 → 4 → 0`, `leavingItem` luôn tắt |
| `PushTop` giữ trần `8 → 5` (t = 0) | `SetCount(8)` rồi `PushTop(5)` | `VisibleCount == 5`; `leavingItem` bật tại `pos(0)`; `items[0..4]` ở `pos(1..5)`; `items[4].color.a == 0` (chờ mờ hiện) |
| `PushTop` giảm `4 → 3` (t = 0) | `SetCount(4)` rồi `PushTop(3)` | `VisibleCount == 3`; `leavingItem` bật; `items[0..2]` ở `pos(1..3)` với full alpha; `items[3]` tắt |
| `PushTop(0)` từ trống | `SetCount(0)` rồi `PushTop(0)` | `leavingItem` vẫn tắt, `VisibleCount == 0` |
| `SetCount` cắt giữa `PushTop` | `SetCount(5)` → `PushTop(4)` → `SetCount(2)` | `leavingItem` tắt ngay, `items[0..1]` về `pos(0..1)` đủ alpha |
| `leavingItem` null | xoá ref `leavingItem`, `SetCount(3)` → `PushTop(2)` | không exception, `items[0..1]` đẩy bình thường |

---

## Chuyển dự án (agent)

| Chỗ | Đổi |
|---|---|
| `docs/Runtime/SpriteStackView/SpriteStackView.md`, `.html` | tạo, `Code: Runtime/Utilities/UI/`: Flow · Thuật toán · bảng API (`SetCount`, `PushTop`, `VisibleItemCount`, `RestPositionOf`, `MaxVisible`, `VisibleCount`) · "Trước khi chạy" = Editor setup GĐ2 · Không làm |
| `Runtime/Utilities/UI/SpriteStackView.cs.meta` | Editor đóng; `guid:` ← GUID đọc từ `.meta` bản tạm (`b22788fc2afd5c74584b2b724585fcab`, kiểm lại từ file), cùng lần xoá bản tạm để `NormalShelf.prefab` và `NormalMovingShelf.prefab` giữ nguyên component và các ô đã nối |
| `Assets/_CategoryJam/Scripts/Utilities/SpriteStackView.cs` (+ `.meta`) | xoá; phần test thuần `VisibleItemCount`/`SetCount`/`PushTop` chuyển sang `Horcrux/Tests/EditMode/SpriteStackViewTests.cs`, test dự án chỉ giữ phần kiểm wiring prefab kệ và `TileView` |
| `Shelf.cs`, `Tests/EditMode/SpriteStackViewTests.cs` | thêm `using Horcrux.Runtime.Utilities.UI;` (bỏ phụ thuộc bản tạm) |
| `Assets/_CategoryJam/Scripts/Entities/Entities.md` | đổi ghi chú bản tạm `SpriteStackView` sang dùng Horcrux `Runtime/Utilities/UI/SpriteStackView` |
| grep & kiểm | không còn `SpriteStackView.cs` trong `Assets/_CategoryJam`; GUID `b22788fc` chỉ ở `.meta` Horcrux và 2 prefab kệ; không "Missing script"; chạy `verify.sh` xanh |
| Plan này | xoá cùng `.meta` |

## Không làm · Mở rộng sau

| | Phương án | Vì sao |
|---|---|---|
| bỏ | `Instantiate` thêm `SpriteRenderer` lúc chạy | vi phạm Editor-first và sinh rác mỗi level; trần hiển thị luôn nhỏ và cố định theo bố cục màn |
| bỏ | đọc cờ fast-play của dự án bên trong component | giữ Horcrux không mang từ vựng dự án; caller truyền `instant` |
| bỏ | hỗ trợ tint tối dần theo độ sâu lớp | chưa có người dùng cần; thêm `Gradient` hay hệ số tối sau không phá chữ ký |
| bỏ | `UniTask` chờ đẩy xong từ `PushTop` | caller hiện không chờ ngăn xếp kết thúc; thêm giá trị trả `Tween`/`Sequence` sau khi có người gọi thứ hai |
