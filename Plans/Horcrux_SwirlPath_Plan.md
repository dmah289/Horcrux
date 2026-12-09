# Plan — `SwirlPath`: mỗi vật một chuyến xoáy quanh tâm, rời và về chỗ cũ lệch nhau

Bản tạm: category-jam `Scripts/Director/FanSwirl.cs` › `FanSwirlTuning`, `FanSwirl` (caller `ShuffleBooster`, test `Tests/EditMode/FanSwirlTests.cs`).
**Phụ thuộc:** không — gõ lúc nào cũng được.
Kiểm: `bash "Assets/Horcrux/Editor/CompileCheck/Tools~/verify.sh" --csproj com.horcrux.runtime.csproj --tests Horcrux.EditModeTests`; chuyển dự án `--csproj CategoryJam.Gameplay.csproj,com.horcrux.runtime.csproj --tests CategoryJam.EditModeTests,Horcrux.EditModeTests`.

## Kịch bản

| Tình huống | Hệ làm gì | Caller thấy |
|---|---|---|
| nhóm vật quanh một tâm; lúc bắt đầu mỗi vật `Plan` một lần, rồi một `Tween.Custom` Linear 0→`Window` giây | mỗi vật rút tám số: lúc rời, lúc về, bán kính và cỡ ở đỉnh, số vòng, lệch góc, số vòng và chiều tự xoay | mỗi vật một lịch, một đường riêng |
| `time < Depart` | `Progress` = 0 | vật đứng ở chỗ cũ; caller còn diễn việc khác trên nó (lắc) |
| `Depart ≤ time < Land` | `Evaluate`: văng ra quanh tâm, tự xoay, co lại | các vật rời chỗ lệch nhau, mỗi vật một quỹ đạo |
| `IsPastApex` lần đầu đúng | vật ở xa tâm nhất, nhỏ nhất | caller đổi hình vật ở đây |
| `HasLanded` | vật đúng chỗ cũ, xoay 0 (mod 360), cỡ 1; xoay xong từ `SpinEndPart` | caller trả vật thật ngay, diễn cú đáp riêng từng vật |
| `ReturnEase` In · InOut | chạm chỗ khi còn đà · chậm dần về vận tốc 0 | "đập vào" · "đặt xuống" |
| vật xa tâm hơn `PeakRadius` | bán kính co về `PeakRadius` | vật ngoài màn bay vào rồi ra lại |
| vật nằm đúng tâm | hướng mặc định `Vector3.right`, bán kính từ 0 | văng ra rồi về tâm |
| `Land ≤ Depart` (`DepartPart` = `LandPart` = 0.5 cùng đầu mút) | `Progress` nhảy 0 → 1 | vật đứng yên, không chia 0 |
| khoảng ngẫu nhiên ngược (`x > y`) | `Pick` lấy min, max | như khoảng xuôi |

## Flow

```
caller (chọn tâm, gom vật, nguồn ngẫu nhiên riêng, đồng hồ, đổi hình, trả vật thật)       lớp nối ở dự án
  ├─ lúc bắt đầu, mỗi vật: SwirlPath.Plan(tâm, chỗ cũ, Window, spec, random01) ──► Path, lưu   SwirlPath.cs
  └─ Tween.Custom(0 → Window giây, Linear), mỗi frame mỗi vật còn bay:
        time < Path.Depart ─────────────► bỏ qua
        SwirlPath.HasLanded ─đúng───────► caller: trả vật thật, cú đáp; thôi cập nhật vật này
        SwirlPath.IsPastApex ─lần đầu───► caller: đổi hình
        SwirlPath.Evaluate(tâm, Path, time)
          ├─ Progress: u = (time − Depart) / (Land − Depart), kẹp 0..1
          ├─ bán kính: OutQuad ra tới đỉnh · ReturnEase về               PrimeTween Easing.Evaluate
          ├─ góc quanh tâm: TurnDegrees · sweep(u) + lệch · sin(πu)
          ├─ tự xoay: SpinDegrees, xong ở SpinEndPart
          └─► Pose: Position · RotationDegrees (góc Z) · Scale (nhân cỡ gốc)
SwirlSpec ([Serializable] class, núm trên prefab) ──► Plan                                SwirlPath.cs
```

## Thuật toán

Toạ độ cực quanh tâm: bán kính đi từ $r_0$ ra $R$ rồi về $r_0$; góc quét $\Theta$ là bội $360^\circ$, lệch $J$ nhân $\sin \pi u$ nên về 0 ở hai đầu; tự xoay $S$ cũng là bội $360^\circ$. Đầu và cuối chuyến trùng tư thế.

| Ký hiệu | Nghĩa | Code |
|---|---|---|
| $c$, $\vec o = p_0 - c$, $r_0 = \lvert\vec o\rvert$, $\hat d$ | tâm, độ lệch chỗ cũ, bán kính đầu, hướng ($r_0 = 0 \Rightarrow \hat d = \hat x$) | `center`, `StartOffset`, `startRadius`, `direction` |
| $W$, $D$, $L$ | khung giây, lúc rời, lúc về | `window`, `Depart`, `Land` |
| $a$, $R$, $k$ | phần chuyến ở đỉnh, bán kính và cỡ ở đỉnh | `ApexPart`, `PeakRadius`, `PeakScale` |
| $\Theta = 360^\circ\sigma N$, $J$ | góc quét (σ = −1 cùng chiều kim đồng hồ), lệch góc | `TurnDegrees`, `JitterDegrees` |
| $S = \pm 360^\circ M$, $e$ | tự xoay, phần chuyến xoay xong | `SpinDegrees`, `SpinEndPart` |
| $E$ | ease đoạn về, $E(0) = 0$, $E(1) = 1$ | `ReturnEase` |
| $\rho_1..\rho_8 \in [0, 1)$ | tám lần rút theo thứ tự | `random01()` |

① Lịch và lộ trình, rút đúng thứ tự:
$$D = \rho_1 \cdot \text{DepartPart} \cdot W, \quad L = W\,(1 - \text{LandPart}\cdot\rho_2), \quad R = \operatorname{lerp}(\text{PeakRadius}, \rho_3), \quad k = \operatorname{lerp}(\text{PeakScale}, \rho_4)$$
$$N = \operatorname{pick}(\text{Turns}, \rho_5), \quad J = (2\rho_6 - 1)\,\text{AngleJitter}, \quad M = \operatorname{pick}(\text{SpinTurns}, \rho_7), \quad \pm = \operatorname{sign}(\rho_8 < 0.5)$$
$\operatorname{pick}([m, n], \rho) = \min(n,\ m + \lfloor \rho\,(n - m + 1) \rfloor)$ — mỗi số nguyên trong khoảng cùng xác suất.

② Tiến độ $u = \operatorname{clamp}_{01}\!\big(\frac{t - D}{L - D}\big)$; $L \le D \Rightarrow u = [t \ge D]$.

③ $$\text{ra: } o = 1 - \big(1 - \tfrac{u}{a}\big)^2 \ (u < a) \qquad \text{về: } o = 1 - E\big(\tfrac{u - a}{1 - a}\big) \ (u \ge a)$$

④ $$\varphi = \Theta\,\tfrac{1 - \cos \pi u}{2} + J \sin \pi u, \qquad p = c + R_z(\varphi)\,\hat d\,\operatorname{lerp}(r_0, R, o)$$
$$\text{xoay} = S\,\tfrac{1 - \cos\left(\pi \min(1, u/e)\right)}{2}, \qquad \text{cỡ} = \operatorname{lerp}(1, k, o)$$

| Mốc | Kỳ vọng | ✓ |
|---|---|---|
| $u = 0$ và $u = 1$ | $o = 0$, $\varphi \in \{0, \Theta\}$, xoay $\in \{0, S\}$: đúng chỗ cũ, xoay 0 mod 360, cỡ 1 — mọi $N$, $M$, cả hai chiều | case 1 |
| $u = a$ | $o = 1$: cách tâm $R$, cỡ $k$; vận tốc bán kính liền (OutQuad kết và In, InOut mở đều ở 0) | case 2, 3, 11 |
| $u \to 1$, $E$ = InQuad · InOutQuad | $\frac{do}{du} \ne 0$ (còn đà) · $= 0$ | case 7 |
| $u \ge e$ | xoay = $S$, đứng yên tới lúc về | case 8 |
| $D \le \text{DepartPart}\cdot W \le W/2 \le (1 - \text{LandPart})\,W \le L \le W$ | mọi vật rời trước khi về, về trong khung | case 9 |
| σ = −1, vật bên phải tâm, $u$ nhỏ | $y < c_y$ (đi xuống) | case 4 |

Bản mẫu Python độc lập (công thức ①–④, 6 chỗ cũ có vật ở tâm và vật xa hơn $R$, 2 ease × 2 chiều × 40 lượt rút): 7680 kiểm xanh — tư thế ở $D$, $L$, ngoài khung · lịch trong khung · bán kính, cỡ ở đỉnh · bước dời 2000 bước · đối chứng góc quét × 1.25 (vòng lẻ): 2400 kiểm đỏ, đúng ở $L$ và sau đó.

---

## GĐ1 — xong thì mỗi vật xoáy theo lịch, đường riêng, về đúng chỗ cũ

```
caller ──lúc bắt đầu──► Plan+ ──Path+──► lưu mỗi vật
       ──mỗi frame────► HasLanded+ · IsPastApex+ · Evaluate+ ──► Progress+ ──► Pose+
```

`Runtime/Utilities/PhysXHelper/SwirlPath.cs` — file mới (assembly `com.horcrux.runtime`, đã tham chiếu `PrimeTween.Runtime`):

```csharp
using System;
using PrimeTween;
using UnityEngine;

namespace Horcrux.Runtime.Utilities.PhysXHelper
{
    /// <summary>Núm của cú xoáy: lịch rời–đáp trong một khung giây, hình dạng chuyến bay, khoảng ngẫu nhiên của từng vật.</summary>
    // Class, không struct: struct dựng bằng code có Window 0 và mọi khoảng rỗng. Tên field như bản tạm: prefab giữ số.
    [Serializable]
    public sealed class SwirlSpec
    {
        [Tooltip("Số giây của cả cú xoáy: vật sớm nhất rời chỗ lúc 0, vật muộn nhất về chỗ đúng lúc hết khung.")]
        [Min(0.1f)] public float Window = 0.87f;
        [Tooltip("Phần đầu của Window trong đó các vật rời chỗ, mỗi vật một lúc ngẫu nhiên.")]
        [Range(0f, 0.5f)] public float DepartPart = 0.4f;
        [Tooltip("Phần cuối của Window trong đó các vật về chỗ, mỗi vật một lúc ngẫu nhiên, không theo thứ tự rời.")]
        [Range(0f, 0.5f)] public float LandPart = 0.25f;
        [Tooltip("Phần chuyến bay của mỗi vật lúc ở điểm xa nhất; caller đổi hình vật từ đây.")]
        [Range(0.1f, 0.9f)] public float ApexPart = 0.5f;
        [Tooltip("Khoảng cách tới tâm (world) ở điểm xa nhất, ngẫu nhiên trong khoảng: vật gần văng ra, vật xa hơn bay vào.")]
        public Vector2 PeakRadius = new(2.5f, 4.2f);
        [Tooltip("Cỡ vật ở điểm xa nhất so với cỡ lúc đầu, ngẫu nhiên trong khoảng.")]
        public Vector2 PeakScale = new(0.5f, 0.7f);
        [Tooltip("Số vòng nguyên vật quay quanh tâm, ngẫu nhiên trong khoảng: nguyên vòng nên vật về đúng chỗ cũ.")]
        public Vector2Int Turns = new(1, 1);
        [Tooltip("Lệch góc lớn nhất (độ) giữa chuyến, về 0 khi về chỗ: các vật không chung một đường xoáy.")]
        [Range(0f, 90f)] public float AngleJitter = 40f;
        [Tooltip("Số vòng tự xoay quanh mình, ngẫu nhiên trong khoảng, chiều ngẫu nhiên.")]
        public Vector2Int SpinTurns = new(0, 1);
        [Tooltip("Phần chuyến bay đã xoay xong vòng tự xoay: vật về chỗ ở tư thế thẳng.")]
        [Range(0.5f, 1f)] public float SpinEndPart = 0.85f;
        [Tooltip("Ease của đoạn từ điểm xa nhất về chỗ. In là nhanh dần, vật chạm chỗ khi còn đà; InOut là chậm dần rồi đặt xuống.")]
        public Ease ReturnEase = Ease.InQuad;
        [Tooltip("Chiều quay quanh tâm: bật là cùng chiều kim đồng hồ.")]
        public bool Clockwise = true;
    }

    /// <summary>
    /// Chuyến bay riêng của từng vật quanh một tâm, toạ độ cực trong mặt phẳng XY: rời chỗ lúc Depart, văng tới PeakRadius ở
    /// đỉnh, quay nguyên vòng rồi về đúng chỗ cũ lúc Land. Toán thuần; nguồn ngẫu nhiên do caller đưa vào.
    /// </summary>
    public static class SwirlPath
    {
        public readonly struct Pose
        {
            public readonly Vector3 Position;
            public readonly float RotationDegrees;
            // Hệ số, không Vector3: caller nhân vào cỡ gốc từng vật, các vật khác cỡ.
            public readonly float Scale;

            public Pose(Vector3 position, float rotationDegrees, float scale)
            {
                Position = position;
                RotationDegrees = rotationDegrees;
                Scale = scale;
            }
        }

        /// <summary>Một chuyến bay; giây tính từ đầu Window. Góc quay và tự xoay là bội 360 nên cuối chuyến về đúng tư thế đầu.</summary>
        public readonly struct Path
        {
            public readonly Vector3 StartOffset;
            public readonly float Depart;
            public readonly float Land;
            public readonly float ApexPart;
            public readonly float PeakRadius;
            public readonly float PeakScale;
            public readonly float TurnDegrees;
            public readonly float JitterDegrees;
            public readonly float SpinDegrees;
            public readonly float SpinEndPart;
            public readonly Ease ReturnEase;

            public Path(Vector3 startOffset, float depart, float land, float apexPart, float peakRadius, float peakScale,
                float turnDegrees, float jitterDegrees, float spinDegrees, float spinEndPart, Ease returnEase)
            {
                StartOffset = startOffset;
                Depart = depart;
                Land = land;
                ApexPart = apexPart;
                PeakRadius = peakRadius;
                PeakScale = peakScale;
                TurnDegrees = turnDegrees;
                JitterDegrees = jitterDegrees;
                SpinDegrees = spinDegrees;
                SpinEndPart = spinEndPart;
                ReturnEase = returnEase;
            }
        }

        /// <param name="window">Số giây từ lúc vật sớm nhất có thể rời chỗ tới lúc mọi vật đã về.</param>
        /// <param name="random01">Số ngẫu nhiên trong [0, 1); mỗi chuyến rút đúng tám lần.</param>
        // Caller đưa nguồn riêng: rút từ luồng UnityEngine.Random chung là dời mọi lần rút sau của đường sinh nội dung.
        public static Path Plan(Vector3 center, Vector3 start, float window, SwirlSpec spec, Func<float> random01)
        {
            var depart = random01() * spec.DepartPart * window;
            var land = window * (1f - spec.LandPart * random01());
            var peakRadius = Mathf.Lerp(spec.PeakRadius.x, spec.PeakRadius.y, random01());
            var peakScale = Mathf.Lerp(spec.PeakScale.x, spec.PeakScale.y, random01());
            var direction = spec.Clockwise ? -1f : 1f;
            var turns = Pick(spec.Turns, random01());
            var jitter = (random01() * 2f - 1f) * spec.AngleJitter;
            var spinTurns = Pick(spec.SpinTurns, random01());
            var spinSign = random01() < 0.5f ? -1f : 1f;

            return new Path(start - center, depart, land, spec.ApexPart, peakRadius, peakScale,
                direction * 360f * turns, jitter, spinSign * 360f * spinTurns, spec.SpinEndPart, spec.ReturnEase);
        }

        /// <summary>Phần chuyến đã bay, 0 trước khi rời chỗ, 1 từ lúc về.</summary>
        public static float Progress(in Path path, float time)
        {
            var duration = path.Land - path.Depart;
            if (duration <= 0f) return time >= path.Depart ? 1f : 0f;
            return Mathf.Clamp01((time - path.Depart) / duration);
        }

        public static bool IsPastApex(in Path path, float time) => Progress(path, time) >= path.ApexPart;

        public static bool HasLanded(in Path path, float time) => time >= path.Land;

        public static Pose Evaluate(Vector3 center, in Path path, float time)
        {
            var u = Progress(path, time);

            // out01: 0 ở chỗ cũ, 1 ở đỉnh. Đi ra OutQuad: bật khỏi chỗ như bị thổi; về theo ReturnEase, đỉnh liền mạch khi ease bắt đầu chậm.
            float out01;
            if (u < path.ApexPart)
            {
                var s = 1f - u / path.ApexPart;
                out01 = 1f - s * s;
            }
            else
            {
                out01 = 1f - Easing.Evaluate((u - path.ApexPart) / (1f - path.ApexPart), path.ReturnEase);
            }

            var sweep01 = 0.5f - 0.5f * Mathf.Cos(Mathf.PI * u);
            var spin01 = 0.5f - 0.5f * Mathf.Cos(Mathf.PI * Mathf.Min(1f, u / path.SpinEndPart));
            var angle = path.TurnDegrees * sweep01 + path.JitterDegrees * Mathf.Sin(Mathf.PI * u);
            var startRadius = path.StartOffset.magnitude;
            var direction = startRadius > 0f ? path.StartOffset / startRadius : Vector3.right;
            var radius = Mathf.Lerp(startRadius, path.PeakRadius, out01);

            return new Pose(
                center + Quaternion.Euler(0f, 0f, angle) * direction * radius,
                path.SpinDegrees * spin01,
                Mathf.Lerp(1f, path.PeakScale, out01));
        }

        private static int Pick(Vector2Int range, float random01)
        {
            var min = Mathf.Min(range.x, range.y);
            var max = Mathf.Max(range.x, range.y);
            return Mathf.Min(max, min + Mathf.FloorToInt(random01 * (max - min + 1)));
        }
    }
}
```

`Tests/EditMode/SwirlPathTests.cs` (agent, namespace `Horcrux.Tests`, `EPS = 1e-3`; thêm `PrimeTween.Runtime` vào `references` của `Horcrux.EditModeTests.asmdef` — test dựng `Path` với `Ease`). Tâm `(1, −2, 0)`, sáu chỗ cũ `(4, −2)`, `(−3, 1.5)`, `(1, 3)`, `(1.2, −2.1)`, `(1, −2)` (đúng tâm), `(9, −1)` (xa hơn `PeakRadius`). `HandPath`: tâm `(0, 0)`, chỗ cũ `(2, 0)`, rời 0.1, về 0.9, `ApexPart` 0.5, `PeakRadius` 4, `PeakScale` 0.6, quét −360°, tự xoay 360°.

| # | Case | Kỳ vọng |
|---|---|---|
| 1 | `SwirlSpec` mặc định, `random01` hằng ∈ {0, 0.3, 0.999}, mọi chỗ cũ, `time` ∈ {0, `Depart`, `Land`, 0.87, 2} ngoài (`Depart`, `Land`) | lệch chỗ cũ < `EPS`, xoay 0 mod 360, cỡ 1 |
| 2 | `HandPath`, `time` 0.5 | vị trí `(−4, 0)`, xoay 180° mod 360, cỡ 0.6 |
| 3 | `HandPath` lệch góc 30°, `time` 0.5 | vị trí `(−3.4641, −2)` |
| 4 | `HandPath`, `time` 0.2 · `Clockwise = false`, `AngleJitter` 0, chỗ cũ `(2, 0)`, rút 0, `time = Depart + 0.1` | `y < 0` · `y > 0` |
| 5 | `HandPath`: `IsPastApex` ở 0.49 · 0.5 | false · true |
| 6 | `HandPath`: `HasLanded` ở 0.89 · 0.9 | false · true |
| 7 | `HandPath`, `time` 0.89: `ReturnEase` InQuad · InOutQuad | cách tâm 2.09875 · 2.0025 |
| 8 | `HandPath` `SpinEndPart` 0.8: `time` 0.42 · 0.74 · 0.85 | xoay 180° · 360° · 360° |
| 9 | `Window` 0.8, `DepartPart` 0.4, `LandPart` 0.25; rút thứ 1, 2 ∈ {0, 0.5, 0.999}², còn lại 0.5 | rút đúng 8 lần · `Depart` ∈ [0, 0.32] · `Land` ∈ [0.6, 0.8] · `Land − Depart` ≥ 0.28 |
| 10 | `Turns` (1, 2), `SpinTurns` (0, 1), `Clockwise`; rút thứ 5, 7, 8 = 0 · 0.999 | quét −360° · −720°; tự xoay 0 · 360° |
| 11 | `Turns` (2, 2), rút 0.5, mọi chỗ cũ, 2000 bước trong `Window` 1 | mỗi bước dời < `2π · max(r₀, 4.2) · 2 / 2000 · 10 + EPS` |

---

## Chuyển dự án (agent)

| Chỗ | Đổi |
|---|---|
| thứ tự với Plan khác | category-jam `Scripts/Feel.md` › Nghiệm thu, dòng "Máy kiểm" chung với Chuyển dự án của [FeelUtilities](Horcrux_FeelUtilities_Plan.md), [HopCurve_DipFlash](Horcrux_HopCurve_DipFlash_Plan.md) — mỗi Plan chỉ đổi tên test của mình, thứ tự nào cũng được |
| `docs/Runtime/SwirlPath/SwirlPath.md`, `.html` | tạo: luồng một cú xoáy · bảng núm `SwirlSpec` · Thuật toán rút gọn · khuôn caller (nguồn `System.Random` riêng, delegate `random01` cache một lần · `Plan` mỗi vật lúc bắt đầu · một `Tween.Custom` Linear trên `Window` cho cả nhóm · mỗi frame theo thứ tự `HasLanded` → `IsPastApex` → `Evaluate` · gán `localRotation = Quaternion.Euler(0, 0, pose.RotationDegrees)`, cỡ gốc × `pose.Scale` · huỷ thì trả mọi bản sao chưa về, vật thật hiện lại) · bẫy: số vòng phải nguyên · rút từ luồng ngẫu nhiên chung dời đường sinh nội dung · `ReturnEase` phải kết ở 1 (Elastic, Back vẫn kết 1 nhưng vượt qua chỗ cũ) · trả vật thật lúc từng vật về, không chờ cả nhóm; trung tính, không tên dự án |
| `Scripts/Director/ShuffleBooster.cs` | thêm `using Horcrux.Runtime.Utilities.PhysXHelper;` · `FanSwirlTuning` → `SwirlSpec` · `FanSwirl.` → `SwirlPath.` · `_swirl.LandSquash`, `_swirl.LandSquashDuration` → field riêng `_landSquash` (`Vector2`, mặc định `(1.06, 0.94)`), `_landSquashDuration` (mặc định 0.1) của `ShuffleBooster`, cùng tooltip — cú đáp là phản hồi của caller, `SwirlSpec` không có; số đang đặt ở `_swirl` (prefab `GameplayRoot` và override của nó trong scene `Game.unity`) chép sang hai field mới, xoá override cũ |
| `Scripts/Director/FanSwirl.cs`, `Tests/EditMode/FanSwirlTests.cs` (+ `.meta`) | xoá; grep `FanSwirl` trong `Assets/` = 0 |
| `Tests/EditMode/CategoryJam.EditModeTests.asmdef` | bỏ `PrimeTween.Runtime` khỏi `references` khi không test nào còn `using PrimeTween` |
| `Scripts/Feel.md` §9 (tiêu đề, hàng `_swirl` bảng núm) | `FanSwirlTuning`, `FanSwirl` → `SwirlSpec`, `SwirlPath` (Horcrux, `docs/Runtime/SwirlPath/SwirlPath.md`) · `LandSquash`, `LandSquashDuration` → `_landSquash`, `_landSquashDuration` |
| `Scripts/Feel.md` › Nghiệm thu, dòng "Máy kiểm" | `FanSwirlTests` → Horcrux `SwirlPathTests` |
| `Structure.md` | "đường xoáy FanSwirl" → "đường xoáy `SwirlPath` (Horcrux)" |
| Plan này | xoá cùng `.meta` |
| chơi thử | level có Fan, kệ nhiều tile → bấm Fan → tile rời ô lệch nhau, mỗi tile một đường quanh quạt, đổi hình ở điểm xa nhất, nhanh dần về ô, chạm thì nén và lắc từng tile một, không khác trước; hỏng: đáp lệch ô, còn nghiêng khi đáp, cả nhóm cùng một đường, tile thật hiện dồn sau tile cuối |

## Không làm · Mở rộng sau

| | Phương án | Vì sao |
|---|---|---|
| bỏ | tween, chạy theo thời gian trong utility | một đồng hồ cho n vật rẻ hơn n tween; caller chèn việc giữa chừng theo từng vật (đổi hình ở đỉnh, trả vật thật lúc về) |
| bỏ | `UnityEngine.Random` bên trong | rút từ luồng chung dời mọi lần rút sau của caller; `Func<float>` cho test rút số định trước |
| bỏ | cú đáp (nén, lắc) trong `SwirlSpec` | phản hồi lúc chạm thuộc vật và caller (nén, lắc, âm), không thuộc đường bay |
| bỏ | số vòng không nguyên, tốc độ góc theo bán kính | chỉ vòng nguyên đưa vật về chỗ cũ |
| bỏ | trả `Matrix4x4` | caller nào cũng phải tách lại vị trí, góc, cỡ |
| bỏ | struct camelCase không mặc định như `ArcFlightSpec`, `SquashStretchSpec` | cần giá trị mặc định và giữ tên field bản tạm |
| bỏ | `CharmFlyArc`, `BezierCurveHelper` | đường một chiều tới đích, không quay quanh tâm |
| sau | thứ tự rời, về theo vị trí (sóng lan từ tâm) | khi có sự kiện mang tính lan, không phải xáo |
| sau | ease đoạn ra chọn được | OutQuad là cú "bị thổi bật khỏi chỗ"; khi có caller cần cử chỉ khác |
| sau | mặt phẳng khác XY | hiện quay quanh Z như `BezierCurveHelper`; khi có caller 3D |
