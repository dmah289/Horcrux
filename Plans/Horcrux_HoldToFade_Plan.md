# Plan — `HoldToFade`: giữ để làm mờ các lớp phủ, nhả thì trả về

Bản tạm: category-jam `Assets/_CategoryJam/Scripts/Utilities/HoldToFade.cs` (giữ vào dim của popup hồi sinh để xem bàn chơi).
**Phụ thuộc:** không — gõ lúc nào cũng được.
Kiểm: `bash "<horcrux>/Editor/CompileCheck/Tools~/verify.sh" --csproj com.horcrux.runtime.csproj`.

## Kịch bản

| Tình huống | Hệ làm gì | Người chơi thấy |
|---|---|---|
| host bật (`enabled = true`), ngón đặt lên vùng giữ | chụp alpha, `blocksRaycasts` nghỉ của từng nhóm; tween `t` 0 → 1 | lớp phủ mờ dần về 0 trong `duration` |
| nhả ngón (ở đâu cũng được) | tween `t` → 0 từ giá trị hiện tại | lớp phủ hiện lại đúng alpha cũ |
| nhả khi đang mờ dở | thời lượng = `duration × quãng còn lại` | quay đầu ngay, tốc độ đều |
| ngón thứ hai chạm khi ngón đầu còn giữ | bỏ qua; nhóm đã thôi nhận raycast, vùng giữ (bỏ qua nhóm cha) hứng ngón đó | không nút nào dưới lớp phủ bị bấm, nền bên dưới không nhận chạm |
| host tắt (`enabled = false`) khi đang mờ | dừng tween, trả mọi nhóm về nghỉ ngay | lớp phủ hiện lại tức thì |
| host tắt khi đứng yên | không chạm nhóm nào | — |
| `Add(nhóm)` lúc đứng yên · nhóm đã có | thêm vào danh sách · bỏ qua | — |
| `Add` giữa lúc giữ | `LogError`, không thêm | — |
| một nhóm bị huỷ giữa lúc giữ | bỏ qua nhóm đó | — |
| `timeScale` = 0 | tween chạy giờ thật | vẫn mờ, hiện bình thường |

## Flow

```
ngón ──down/up──► vùng giữ: Graphic (raycast) + CanvasGroup (ignoreParentGroups) + HoldToFade
                                                       Runtime/Utilities/UI/HoldToFade.cs
host ──enabled · Add(CanvasGroup)──► HoldToFade
  OnPointerDown: t = 0 thì CaptureRest ──► _restAlphas, _restBlocksRaycasts
  TweenTo(1 | 0) ──Tween.Custom(t)──► Apply(t)
        └──alpha = rest × (1 − t) · blocksRaycasts = t == 0 && rest──► CanvasGroup[] groups
  OnDisable ──Stop · Apply(0)──► groups
```

---

## GĐ1 — xong thì một `Graphic` bất kỳ thành vùng giữ làm mờ được một danh sách `CanvasGroup`

```
ngón ──down/up──► HoldToFade+ ──Tween.Custom+──► Apply+ ──alpha, blocksRaycasts──► CanvasGroup[]
host ──enabled · Add+──► HoldToFade
```

`Runtime/Utilities/UI/HoldToFade.cs` — file mới:

```csharp
using System.Collections.Generic;
using PrimeTween;
using UnityEngine;
using UnityEngine.EventSystems;

namespace Horcrux.Runtime.Utilities.UI
{
    /// <summary>
    /// While one pointer holds on this object's Graphic, fades the groups to alpha 0 and stops them taking raycasts; on release
    /// they return to the alpha and raycast flag they had before the hold. The host gates holds with <c>enabled</c>.
    /// </summary>
    [RequireComponent(typeof(CanvasGroup))]
    public sealed class HoldToFade : MonoBehaviour, IPointerDownHandler, IPointerUpHandler
    {
        #region Properties

        [Tooltip("Groups faded while held. Groups known only at runtime go in through Add().")]
        [SerializeField] private List<CanvasGroup> groups = new();

        [Tooltip("Seconds for a full fade from rest to 0; a fade reversed midway takes the remaining share.")]
        [SerializeField, Min(0f)] private float duration = 0.25f;

        [SerializeField] private Ease ease = Ease.OutQuad;

        #endregion

        private const int NoPointer = int.MinValue;

        private readonly List<float> _restAlphas = new();
        private readonly List<bool> _restBlocksRaycasts = new();
        // 0 = every group at rest, 1 = every group at alpha 0.
        private float _progress;
        private int _holdingPointerId = NoPointer;
        private Tween _tween;

        #region API

        /// <summary>Adds a group known only at runtime. Call while at rest; a group already in the list is ignored.</summary>
        public void Add(CanvasGroup group)
        {
            if (group == null || groups.Contains(group)) return;
            if (_progress > 0f)
            {
                Debug.LogError($"[{nameof(HoldToFade)}] Add() during a hold: {group.name} has no rest alpha yet, not added.", this);
                return;
            }
            groups.Add(group);
        }

        #endregion

        #region Unity callbacks

        // The groups usually include an ancestor of this object: ignoring parent groups keeps the hold area taking raycasts
        // while they stop, so a second finger lands here instead of on buttons or the board.
        private void Reset() => GetComponent<CanvasGroup>().ignoreParentGroups = true;

        public void OnPointerDown(PointerEventData eventData)
        {
            if (_holdingPointerId != NoPointer) return;
            _holdingPointerId = eventData.pointerId;
            if (_progress == 0f) CaptureRest();
            TweenTo(1f);
        }

        public void OnPointerUp(PointerEventData eventData)
        {
            if (eventData.pointerId != _holdingPointerId) return;
            _holdingPointerId = NoPointer;
            TweenTo(0f);
        }

        private void OnDisable()
        {
            _tween.Stop();
            _holdingPointerId = NoPointer;
            if (_progress > 0f) Apply(0f);
        }

        #endregion

        private void CaptureRest()
        {
            _restAlphas.Clear();
            _restBlocksRaycasts.Clear();
            foreach (var group in groups)
            {
                _restAlphas.Add(group.alpha);
                _restBlocksRaycasts.Add(group.blocksRaycasts);
            }
        }

        private void TweenTo(float target)
        {
            _tween.Stop();
            var share = Mathf.Abs(target - _progress);
            if (share == 0f) return;
            _tween = Tween.Custom(this, _progress, target, duration * share, (self, t) => self.Apply(t), ease,
                useUnscaledTime: true);
        }

        private void Apply(float progress)
        {
            _progress = progress;
            var atRest = progress == 0f;
            for (var i = 0; i < groups.Count; i++)
            {
                // A group destroyed mid-hold (its owner closed) has nothing left to restore.
                if (groups[i] == null) continue;
                groups[i].alpha = _restAlphas[i] * (1f - progress);
                groups[i].blocksRaycasts = atRest && _restBlocksRaycasts[i];
            }
        }
    }
}
```

**Editor setup** (dự án dùng):

1. Trong prefab lớp phủ, tạo object con phủ cả màn (anchor 0–1, offset 0), đặt **dưới** mọi thứ không được bắt chạm (thường là con đầu tiên).
2. Add `Image`, màu alpha 0, bật Raycast Target.
3. Add `HoldToFade` — `CanvasGroup` tự thêm, `Reset` bật Ignore Parent Groups. Thiếu ô này thì khi đang mờ, ngón thứ hai lọt xuống nút, nền bên dưới.
4. Kéo `CanvasGroup` có sẵn trong prefab vào Groups; nhóm chỉ có lúc chạy thì host gọi `Add`.
5. Tắt ô enabled của `HoldToFade` nếu lớp phủ có anim vào; host bật khi anim xong, tắt trước anim ra.

## Chuyển dự án (agent)

| Chỗ | Đổi |
|---|---|
| Unity, trước dòng `.meta` | đóng Prefab Mode nếu đang mở `Bridge/Popups/PopupOfferRevive.prefab` · đóng Unity (sửa `.meta` khi Editor mở thì Unity ghi đè) |
| `Assets/Horcrux/Runtime/Utilities/UI/HoldToFade.cs.meta` | `guid:` ← GUID trong `.meta` bản tạm (hiện `d146805ab786dda4d8efb879f8940fce`; đọc lại từ file) — prefab popup hồi sinh trỏ script theo GUID |
| bản tạm `Scripts/Utilities/HoldToFade.cs` + `.meta` | xoá, cùng lần với dòng `.meta` trên |
| Unity, sau dòng `.meta` | mở, chờ import · `PopupOfferRevive.prefab` › `HoldArea`: `Hold To Fade` còn đủ ô, `CanvasGroup` Ignore Parent Groups bật |
| `_Game/Scripts/Feature/Revive/PopupOfferRevive.cs` | `using CategoryJam.Gameplay.Utilities;` → `using Horcrux.Runtime.Utilities.UI;` |
| `docs/Runtime/HoldToFade/HoldToFade.md`, `.html` | tạo: `Code: Runtime/Utilities/UI/HoldToFade.cs` · Flow · API (`enabled`, `Add`) · bảng Kịch bản · "Trước khi chạy" = Editor setup GĐ1 · `.html`: Kịch bản, Cách dùng, Flow, Lưu ý (vùng giữ nằm trong nhóm mà thiếu Ignore Parent Groups thì ngón thứ hai lọt xuống dưới; tắt host giữa anim ra ghi đè `blocksRaycasts` của anim); tên trung tính |
| `Assets/_CategoryJam/Structure.md` | bỏ dòng bản tạm `HoldToFade` nếu có |
| kiểm | `verify.sh` bộ đủ của dự án xanh · `grep -rn "CategoryJam.Gameplay.Utilities.HoldToFade\|Horcrux_HoldToFade_Plan" Assets --include=*.cs` rỗng · Console không "Missing script" · category-jam `docs/tools/revive_probe/hold.cs` qua `playrun.sh` khớp bảng Đọc kết quả trong README cùng chỗ |
| Plan này | xoá cùng `.meta` |
| chơi thử | level bất kỳ, chơi tới khi khay đầy để mở popup hồi sinh; giữ vào vùng dim (dưới dải xanh) theo bảng Kịch bản; hỏng: popup không mờ (mất script, ô enabled kẹt tắt), dim không mờ (thiếu `Add`), bấm được nút khi đang mờ, popup kẹt mờ sau khi nhả |

## Không làm · Mở rộng sau

| | Phương án | Vì sao |
|---|---|---|
| bỏ | ngưỡng giữ trước khi mờ | developer chọn mờ ngay khi chạm; chạm nhanh chỉ chớp nhẹ |
| bỏ | alpha bám theo thời gian giữ | developer chọn tween nhanh, nhả là hiện |
| bỏ | `interactable = false` thay cho tắt raycast | nút tự viết (`IPointerClickHandler` không qua `Selectable`) bỏ qua `interactable` |
| bỏ | rest chụp một lần lúc `Add`, `Awake` | alpha nghỉ đổi theo anim vào của lớp phủ; chụp lúc bắt đầu giữ mới là giá trị người chơi đang thấy |
| bỏ | hệ tự bắt lúc lớp phủ vào, ra | hệ không biết vòng đời của host; host gác bằng `enabled` |
| bỏ | sửa lớp dim dùng chung của thư viện popup để tự có cơ chế này | đụng thư viện dùng chung; dim chỉ là một nhóm host `Add` lúc chạy |
| sau | sự kiện bắt đầu, kết thúc giữ cho tracking | khi có người dùng |
| sau | nhiều vùng giữ cho một danh sách nhóm | khi có người dùng |
