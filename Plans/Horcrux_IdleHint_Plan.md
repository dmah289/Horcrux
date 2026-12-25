# Plan — `IdleCountdown`, `PulseHighlight`: đếm giây đứng yên, nhún kèm sáng để gợi ý

Bản tạm: category-jam `Assets/_CategoryJam/Scripts/IdleHint/` (`IdleCountdown.cs`, `APulseHighlight.cs`, `GraphicPulseHighlight.cs`, `SpritePulseHighlight.cs`, namespace `CategoryJam.Gameplay.IdleHint`), dùng ở `Bridge/IdleHintDirector.cs`.
**Phụ thuộc:** không — gõ lúc nào cũng được; A và B độc lập, thứ tự nào cũng được.
Kiểm: `bash "<horcrux>/Editor/CompileCheck/Tools~/verify.sh" --csproj com.horcrux.runtime.csproj,Horcrux.EditModeTests.csproj --tests Horcrux.EditModeTests`.

## Cơ chế A — `IdleCountdown`: đếm tới ngưỡng, báo đúng một lần

### Kịch bản

| Tình huống | Hệ làm gì | Caller thấy |
|---|---|---|
| vừa tạo, chưa `Restart` | không đếm | `Tick` luôn `false` |
| `Restart()` rồi `Tick(dt, true)` tới khi tổng chạm ngưỡng | cộng `dt`; tick chạm ngưỡng thì tự tắt | `true` đúng tick đó |
| `Tick` sau khi đã báo | đã tắt, không cộng | `false` tới lần `Restart` kế |
| `Tick(dt, false)` giữa chừng (popup, tutorial) | không cộng, giữ phần đã đếm | `false`; đếm tiếp khi `canCount` đúng lại |
| `Restart()` giữa chừng (người chơi vừa làm gì đó) | về 0, bật | đếm lại từ đầu |
| host đổi `ThresholdSeconds` lúc chạy | tick sau so với ngưỡng mới | chỉnh trong Inspector có tác dụng ngay |
| host đọc `IsArmed` | `true` từ `Restart` tới tick báo | đã tắt thì host bỏ được việc chỉ để nuôi `Tick` (đọc trạng thái bận mỗi frame) |

### Flow

```
host ──Restart()──► IdleCountdown           Runtime/Utilities/Common/IdleCountdown.cs
host Update ──Tick(Time.deltaTime, canCount)──► IdleCountdown
                     └── true (một lần) ──► host làm việc của nó (gợi ý)
```

### GĐ1 — xong thì host đếm được giây đứng yên bằng đồng hồ của chính nó

`Runtime/Utilities/Common/IdleCountdown.cs` — file mới:

```csharp
namespace Horcrux.Runtime.Utilities.Common
{
    /// <summary>
    /// Counts idle seconds toward a threshold and fires once when reached, then stays disarmed until Restart.
    /// Time comes in through Tick, so the owner picks the clock and tests stay deterministic.
    /// </summary>
    public sealed class IdleCountdown
    {
        private float _elapsedSeconds;
        private bool _isArmed;

        /// <summary>Starts disarmed: nothing counts before the first Restart.</summary>
        public IdleCountdown(float thresholdSeconds) => ThresholdSeconds = thresholdSeconds;

        public float ThresholdSeconds { get; set; }

        /// <summary>True from Restart until the tick that fires; lets the owner skip work that only feeds Tick.</summary>
        public bool IsArmed => _isArmed;

        /// <summary>Arms the countdown and counts again from zero.</summary>
        public void Restart()
        {
            _elapsedSeconds = 0f;
            _isArmed = true;
        }

        /// <summary>
        /// Adds deltaSeconds while armed and allowed to count; a paused tick keeps the time already counted.
        /// True exactly once, on the tick that reaches the threshold, which also disarms.
        /// </summary>
        public bool Tick(float deltaSeconds, bool canCount)
        {
            if (!_isArmed || !canCount) return false;
            _elapsedSeconds += deltaSeconds;
            if (_elapsedSeconds < ThresholdSeconds) return false;
            _isArmed = false;
            return true;
        }
    }
}
```

| Bước (ngưỡng 1) | `Tick` trả |
|---|---|
| chưa `Restart`: `(0.6, true)`, `(0.6, true)` | `false`, `false` |
| `Restart`: `(0.5, true)`, `(0.5, true)` | `false`, `true` |
| `Restart`: `(1, true)` ×3 | `true`, `false`, `false` |
| `Restart`: `(0.6, true)`, `(5, false)`, `(0.4, true)` | `false`, `false`, `true` |
| `Restart`, `(0.9, true)`, `Restart`, `(0.9, true)`, `(0.1, true)` | —, `false`, `true` |

## Cơ chế B — `APulseHighlight`: nhún n nhịp, to nhất đúng lúc sáng nhất

### Kịch bản

| Tình huống | Hệ làm gì | Người chơi thấy |
|---|---|---|
| host gọi `Play()` | một tween `t` 0 → 1 → 0, `pulseCount` lần; mỗi `t` đặt cả scale lẫn độ sáng | vật nhún `pulseCount` nhịp, sáng lên đúng lúc to nhất, rồi đứng yên như cũ |
| `Play()` khi đang nhún | bỏ qua | nhịp đang chạy không bị giật về đầu |
| `Play()` khi object hay component đang tắt | bỏ qua | không tween nào chạy trên vật ẩn; lần hiện sau đứng ở cỡ authored |
| `Stop()` giữa nhịp | dừng tween, đặt ngay về nghỉ | vật đứng yên đúng cỡ, màu authored ngay frame đó |
| `Stop()` khi đang nghỉ | không làm gì | — |
| object bị tắt giữa nhịp | dừng tween, đặt ngay về nghỉ | lần hiện sau đứng ở cỡ, màu authored |
| host đọc `IsPlaying` | `true` từ `Play` tới hết nhịp cuối hay `Stop` | host đếm giờ lặp lại từ lúc nhún xong |
| UI: một `Graphic` dùng material riêng | bỏ qua graphic đó, `LogError` một lần mỗi nhịp | graphic đó chỉ nhún, không sáng |
| sprite: property block của renderer đã có `_Color` (code khác đang tô màu) | bỏ qua renderer đó, `LogError` một lần mỗi nhịp | renderer đó chỉ nhún, không sáng |
| sprite: code khác gắn block không có `_Color` | vẫn sáng; lúc nghỉ block đó bị xoá | hiệu ứng của code kia mất: không kéo renderer đó vào Renderers |
| lúc nghỉ | material, property block trả về như authored | batching như chưa gắn component |

### Flow

```
host ──Play() · Stop()──► APulseHighlight                       Runtime/Utilities/Tweening/APulseHighlight.cs
   Play: Tween.Custom(0→1, beat/2, cycles 2·n, Yoyo) ──► Apply(t)
   Apply(t) ──PoseAt(t)──► transform.localScale = rest × scale
                       └──► ApplyBrightness(brightness)   (abstract)
   hết tween · Stop · OnDisable ──► Rest() ──► localScale = rest · RestoreRest()   (abstract)

GraphicPulseHighlight : APulseHighlight                         Runtime/Utilities/Tweening/GraphicPulseHighlight.cs
   ApplyBrightness ──lần đầu mỗi nhịp: Lend()──► Graphic[].material = bản chép UI/Default
                   └──► _brightMaterial._Color = (m, m, m, 1)
   RestoreRest ──► Graphic.material = null (về material mặc định)

SpritePulseHighlight : APulseHighlight                          Runtime/Utilities/Tweening/SpritePulseHighlight.cs
   ApplyBrightness ──► GetPropertyBlock (giữ _MainTex Unity đặt) ──► _Color = (m, m, m, 1) ──► SetPropertyBlock
   RestoreRest ──► SetPropertyBlock(null); Unity tự đặt lại _MainTex
```

### Thuật toán

Một biến `t ∈ [0, 1]` lái cả hai kênh, nên đỉnh scale và đỉnh sáng không thể lệch nhau:

```
scale(t)      = lerp(1, peakScale, t)
brightness(t) = 1 + peakBrightness · t
```

- Một nhịp = một chu kỳ lên + một chu kỳ xuống: `cycles = 2 · pulseCount`, mỗi chu kỳ `beatSeconds / 2`, `CycleMode.Yoyo`. Số chu kỳ chẵn nên tween kết ở `t = 0`.
- Ease áp một tầng: tween ease `t`, `PoseAt` tuyến tính.
- Sáng bằng nhân `_Color` của shader mặc định (`UI/Default`, `Sprites/Default`): màu ra = texture × màu vertex × `_Color`. `_Color` là `fixed4`, trên mobile tối thiểu dải [−2, 2], nên 1.15 không bị kẹp về 1. Kênh đã bão hoà (trắng) không sáng thêm.
- Bản mẫu: `PoseAt` ở `t` = 0, 0.5, 1 với (1.08, 0.15) → (1, 1), (1.04, 1.075), (1.08, 1.15); đảo chiều `t` ở kênh sáng thì ca 0 và 1 đỏ.

### GĐ1 — xong thì một nhóm UI nhún kèm sáng khi host gọi `Play()`

```
host ──Play()+ · Stop()+──► APulseHighlight+ ──Apply+──► localScale
                                              └──ApplyBrightness──► GraphicPulseHighlight+ ──► Graphic[].material
```

`Runtime/Utilities/Tweening/APulseHighlight.cs` — file mới:

```csharp
using PrimeTween;
using UnityEngine;

namespace Horcrux.Runtime.Utilities.Tweening
{
    /// <summary>
    /// Pulses this object a set number of beats: scale and brightness rise and fall together, peaking at the same instant.
    /// Subclasses only say how a brightness multiplier reaches their renderers.
    /// </summary>
    [DisallowMultipleComponent]
    public abstract class APulseHighlight : MonoBehaviour
    {
        #region Properties

        [SerializeField, Min(1)] private int pulseCount = 5;

        [Tooltip("Seconds per beat: one rise plus one fall.")]
        [SerializeField, Min(0.05f)] private float beatSeconds = 0.8f;

        [Tooltip("Scale at the peak, multiplied on the authored scale.")]
        [SerializeField, Min(1f)] private float peakScale = 1.08f;

        [Tooltip("Brightness added at the peak: 0.15 multiplies colour by 1.15.")]
        [SerializeField, Range(0f, 1f)] private float peakBrightness = 0.15f;

        [SerializeField] private Ease ease = Ease.InOutSine;

        #endregion

        private Vector3 _restScale;
        private bool _isAtRest = true;
        private Tween _tween;

        #region API

        /// <summary>Scale factor and colour multiplier at progress t: 0 is rest, 1 is the peak of a beat.</summary>
        public static (float scale, float brightness) PoseAt(float t, float peakScale, float peakBrightness) =>
            (Mathf.LerpUnclamped(1f, peakScale, t), 1f + peakBrightness * t);

        /// <summary>True from Play until the last beat ends or Stop cuts it.</summary>
        public bool IsPlaying => _tween.isAlive;

        /// <summary>Plays the beats once, then rests. Ignored while already pulsing or while inactive.</summary>
        public void Play()
        {
            // Inactive: OnDisable would not stop the tween, and Awake may not have read the rest pose yet.
            if (_tween.isAlive || !isActiveAndEnabled) return;
            // Yoyo: a beat is one rise cycle plus one fall cycle, so an even cycle count ends at rest.
            _tween = Tween.Custom(this, 0f, 1f, beatSeconds * 0.5f, (self, t) => self.Apply(t), ease,
                    cycles: pulseCount * 2, cycleMode: CycleMode.Yoyo)
                .OnComplete(this, self => self.Rest());
        }

        /// <summary>Cuts the pulse short and snaps to rest: a hint gives way to the player at once, no fade.</summary>
        public void Stop()
        {
            _tween.Stop();
            if (!_isAtRest) Rest();
        }

        #endregion

        #region Unity callbacks

        // Authored scale is the rest pose; the pulse multiplies on it.
        private void Awake() => _restScale = transform.localScale;

        // Shown again later, it must stand at the authored pose.
        private void OnDisable() => Stop();

        #endregion

        /// <summary>Multiplies the renderers' colour; 1 is the authored look.</summary>
        protected abstract void ApplyBrightness(float multiplier);

        /// <summary>Puts the renderers back exactly as authored and returns anything the pulse borrowed.</summary>
        protected abstract void RestoreRest();

        private void Apply(float t)
        {
            _isAtRest = false;
            var (scale, brightness) = PoseAt(t, peakScale, peakBrightness);
            transform.localScale = _restScale * scale;
            ApplyBrightness(brightness);
        }

        private void Rest()
        {
            _isAtRest = true;
            transform.localScale = _restScale;
            RestoreRest();
        }
    }
}
```

`Runtime/Utilities/Tweening/GraphicPulseHighlight.cs` — file mới:

```csharp
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.UI;

namespace Horcrux.Runtime.Utilities.Tweening
{
    /// <summary>
    /// Pulse for UI: brightens the graphics through one copy of the default UI material, lent only while pulsing,
    /// so the graphics batch as authored at rest.
    /// </summary>
    public sealed class GraphicPulseHighlight : APulseHighlight
    {
        private static readonly int ColorId = Shader.PropertyToID("_Color");

        [Tooltip("Graphics brightened by the pulse. Each must use the default UI material.")]
        [SerializeField] private Graphic[] graphics;

        private readonly List<Graphic> _lent = new();
        private Material _brightMaterial;
        // Set once per pulse, so a skipped graphic logs once rather than every frame.
        private bool _isLent;

        protected override void ApplyBrightness(float multiplier)
        {
            if (!_isLent) Lend();
            if (_brightMaterial != null) _brightMaterial.SetColor(ColorId, new Color(multiplier, multiplier, multiplier, 1f));
        }

        protected override void RestoreRest()
        {
            // Null material falls back to the graphic's default, which is what Lend replaced.
            foreach (var graphic in _lent)
                if (graphic != null) graphic.material = null;
            _lent.Clear();
            _isLent = false;
        }

        private void Lend()
        {
            _isLent = true;
            foreach (var graphic in graphics)
            {
                if (graphic == null) continue;
                // A custom material carries its own colour logic; replacing it would change the look, not brighten it.
                if (graphic.material != Graphic.defaultGraphicMaterial)
                {
                    Debug.LogError($"[{nameof(GraphicPulseHighlight)}] {graphic.name} has a custom material, skipped.", this);
                    continue;
                }
                if (_brightMaterial == null) _brightMaterial = new Material(Graphic.defaultGraphicMaterial) { name = "PulseHighlight (bright)" };
                graphic.material = _brightMaterial;
                _lent.Add(graphic);
            }
        }

        private void OnDestroy()
        {
            if (_brightMaterial != null) Destroy(_brightMaterial);
        }
    }
}
```

**Editor setup** (dự án dùng):

1. Chọn object gốc của nhóm hình cần nhún — không phải object có hiệu ứng ấn của nút, để hai scale không chồng nhau.
2. Add `Graphic Pulse Highlight`.
3. Kéo các `Image` trong nhóm vào Graphics. Graphic dùng material riêng bị bỏ qua kèm `LogError`; Graphics trống thì nhóm chỉ nhún, không sáng.
4. Chỉnh Pulse Count, Beat Seconds, Peak Scale, Peak Brightness, Ease khi chơi thử.

| Input | Kỳ vọng |
|---|---|
| `PoseAt(0, 1.08, 0.15)` | `(1, 1)` |
| `PoseAt(0.5, 1.08, 0.15)` | `(1.04, 1.075)` |
| `PoseAt(1, 1.08, 0.15)` | `(1.08, 1.15)` |

### GĐ2 — xong thì sprite trên world cũng nhún kèm sáng

```
APulseHighlight ──ApplyBrightness──► SpritePulseHighlight+ ──MaterialPropertyBlock──► SpriteRenderer[]
```

`Runtime/Utilities/Tweening/SpritePulseHighlight.cs` — file mới:

```csharp
using System.Collections.Generic;
using UnityEngine;

namespace Horcrux.Runtime.Utilities.Tweening
{
    /// <summary>Pulse for sprites: brightens through _Color in each renderer's property block; at rest the block is cleared.</summary>
    public sealed class SpritePulseHighlight : APulseHighlight
    {
        private static readonly int ColorId = Shader.PropertyToID("_Color");

        [Tooltip("Sprites brightened by the pulse. None may carry a property block of its own: it is cleared at rest.")]
        [SerializeField] private SpriteRenderer[] renderers;

        private readonly List<SpriteRenderer> _lent = new();
        private MaterialPropertyBlock _block;
        // Set once per pulse, so a skipped renderer logs once rather than every frame.
        private bool _isLent;

        protected override void ApplyBrightness(float multiplier)
        {
            if (!_isLent) Lend();
            var color = new Color(multiplier, multiplier, multiplier, 1f);
            foreach (var spriteRenderer in _lent)
            {
                if (spriteRenderer == null) continue;
                // Read first: Unity keeps the sprite's _MainTex in this block, and setting replaces it whole.
                spriteRenderer.GetPropertyBlock(_block);
                _block.SetColor(ColorId, color);
                spriteRenderer.SetPropertyBlock(_block);
            }
        }

        protected override void RestoreRest()
        {
            foreach (var spriteRenderer in _lent)
                if (spriteRenderer != null) spriteRenderer.SetPropertyBlock(null);
            _lent.Clear();
            _isLent = false;
        }

        private void Lend()
        {
            _isLent = true;
            _block ??= new MaterialPropertyBlock();
            foreach (var spriteRenderer in renderers)
            {
                if (spriteRenderer == null) continue;
                // HasPropertyBlock is true for every renderer with a sprite, so only a _Color means someone else tints it.
                spriteRenderer.GetPropertyBlock(_block);
                if (_block.HasColor(ColorId))
                {
                    Debug.LogError($"[{nameof(SpritePulseHighlight)}] {spriteRenderer.name} is already tinted by a property block, skipped.", this);
                    continue;
                }
                _lent.Add(spriteRenderer);
            }
        }
    }
}
```

**Editor setup** (dự án dùng):

1. Trên object gốc của nhóm sprite, Add `Sprite Pulse Highlight`.
2. Kéo các `SpriteRenderer` dùng `Sprites-Default` vào Renderers. Renderer đã có `_Color` trong property block bị bỏ qua kèm `LogError`; renderer mang property block riêng (cắt fill, viền) thì không kéo vào, vì block bị xoá lúc nghỉ.

## Chuyển dự án (agent)

| Chỗ | Đổi |
|---|---|
| Unity, trước dòng `.meta` | đóng Prefab Mode nếu đang mở `BoxSlot.prefab` · đóng Unity (sửa `.meta` khi Editor mở thì Unity ghi đè) |
| `Runtime/Utilities/Tweening/APulseHighlight.cs.meta`, `GraphicPulseHighlight.cs.meta`, `SpritePulseHighlight.cs.meta` | `guid:` ← GUID trong `.meta` bản tạm cùng tên (đọc lại từ file) — `Game.unity` và `BoxSlot.prefab` trỏ script theo GUID |
| bản tạm `Scripts/IdleHint/IdleCountdown.cs`, `APulseHighlight.cs`, `GraphicPulseHighlight.cs`, `SpritePulseHighlight.cs` + `.meta` | xoá, cùng lần với dòng `.meta` trên |
| Unity, sau dòng `.meta` | mở, chờ import · `Game.unity` › bốn nút booster › `containerUnlock`: `Graphic Pulse Highlight` còn đủ ô · `BoxSlot.prefab` › `containerAds`: `Sprite Pulse Highlight` còn đủ ô · `GameController` › `Idle Hint Director` › Booster Highlights còn trỏ đủ |
| `Bridge/IdleHintDirector.cs` | thêm `using Horcrux.Runtime.Utilities.Common;`, `using Horcrux.Runtime.Utilities.Tweening;`; giữ `using CategoryJam.Gameplay.IdleHint;` cho `HintTargetPicker` |
| `Scripts/Entities/Box/BoxSlot.cs`, `Scripts/Facade/GameplayFacade.cs` | `using CategoryJam.Gameplay.IdleHint;` → `using Horcrux.Runtime.Utilities.Tweening;` |
| `Tests/EditMode/IdleCountdownTests.cs`, `PulsePoseTests.cs` của dự án | dời sang `Assets/Horcrux/Tests/EditMode/`, namespace `Horcrux.Tests`, `using` sang namespace Horcrux |
| `docs/Runtime/IdleCountdown/IdleCountdown.md`, `.html` | tạo: `Code: Runtime/Utilities/Common/IdleCountdown.cs` · API · bảng Kịch bản A · `.html`: Kịch bản, Cách dùng, Lưu ý (tạm dừng giữ phần đã đếm; báo xong tự tắt tới `Restart`) |
| `docs/Runtime/PulseHighlight/PulseHighlight.md`, `.html` | tạo: `Code: Runtime/Utilities/Tweening/` · Flow · Thuật toán · bảng Kịch bản B · "Trước khi chạy" = Editor setup GĐ1, GĐ2 · `.html`: Kịch bản, Cách dùng, Flow, Lưu ý (gắn lên nhóm hình, không lên object có hiệu ứng ấn; material riêng, property block riêng thì chỉ nhún); tên trung tính |
| `Assets/_CategoryJam/Scripts/IdleHint/IdleHint.md` | dòng bản tạm → trỏ hai tài liệu Horcrux trên |
| kiểm | `verify.sh` bộ đủ của dự án xanh · grep `class IdleCountdown`, `class APulseHighlight`, `Horcrux_IdleHint_Plan` trong `Assets` (`.cs`, `.md`) chỉ còn file Horcrux · `add_box.cs`, `booster_button.cs`, `repeat_cycle.cs` trong `docs/tools/idle_hint_probe/` của dự án (đổi namespace các type dời đi trong script trước) chạy qua `playrun.sh`, số khớp bảng trong README cạnh nó · Console không "Missing script" khi mở `Game.unity`, `BoxSlot.prefab` |
| Plan này | xoá cùng `.meta` |
| chơi thử | bảng Kịch bản A, B; hành vi dự án theo bảng Chơi thử của `Assets/_CategoryJam/Scripts/IdleHint/IdleHint.md` |

## Không làm · Mở rộng sau

| | Phương án | Vì sao |
|---|---|---|
| bỏ | lớp phủ trắng fade alpha | phủ bằng chính sprite nền nhân màu trắng vẫn ra texture gốc; cần art hình bóng riêng mỗi hình |
| bỏ | cộng sáng bằng package hiệu ứng UI ngoài | runtime Horcrux phải tham chiếu thêm một assembly vendor, và không chạy trên `SpriteRenderer` |
| bỏ | `Tween.Scale` + `Tween.Color` riêng | hai tween cùng nhịp lệch nhau khi một cái bị dừng hay đổi ease; một `t` giữ đỉnh trùng nhau |
| bỏ | tween về nghỉ khi `Stop()` | chỉ dẫn nhường ngay cho hành động của người chơi; vật còn nhún sau thao tác đọc thành gợi ý bám theo |
| bỏ | ô `scaleTarget` | mọi chỗ dùng đều nhún chính object mang component |
| bỏ | `IdleCountdown` tự đọc `Time` | host chọn đồng hồ (scaled, unscaled); test tất định không cần frame thật |
| bỏ | `Disarm()` | chưa có caller: báo xong tự tắt, host dừng đếm bằng `canCount` |
| sau | lặp vô hạn (`Breathing`) | khi có người dùng: `pulseCount` âm là lặp mãi; `Stop` đã có |
| sau | một material sáng dùng chung giữa các `GraphicPulseHighlight` | khi đo thấy nhiều nhóm nhún cùng lúc |
