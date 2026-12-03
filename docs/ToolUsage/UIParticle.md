# UIParticle — khi dự án dùng com.coffee.ui-particle (ParticleEffectForUGUI)

Ghi chú đặt hiệu ứng hạt lên canvas uGUI. Đã kiểm trên UIParticle 4.11.2, Unity 6, Built-in RP, canvas Overlay. Bản khác thì
mở `Runtime/UIParticle.cs` đối chiếu trước khi tin.

## Khi nào cần

Canvas **Overlay** vẽ sau mọi camera: ParticleSystem thường không hiện lên trên UI dù sorting order cao. UIParticle bake hạt
thành mesh của canvas, nên hạt xếp lớp theo thứ tự con như mọi Graphic. Canvas Camera hay World thì cân nhắc sorting order
trước khi thêm UIParticle.

## Dựng

```
<node UI> [RectTransform, UIParticle]          scale, Position Mode, Auto Scaling Mode
└── offset [Transform]                         dời gốc hiệu ứng về chỗ cần trên màn
    ├── <hệ hạt của dự án>                     bù thứ gói thiếu (vd. lõi sáng khi texture gói rỗng giữa); đứng trước thì vẽ sau lưng
    └── <prefab VFX gốc>                       không sửa; khác biệt đặt bằng override trên instance
```

UIParticle lưu danh sách hệ hạt (`m_Particles`) trên asset; `OnEnable` dùng nguyên danh sách đã lưu khi nó không rỗng. Thêm,
bớt, đổi thứ tự hệ hạt con thì gọi `RefreshParticles()` (hoặc nút Refresh ở inspector) rồi mới lưu prefab — không thì hệ mới
không vẽ, im lặng. Thứ tự trong danh sách là thứ tự vẽ.

| Ô | Chọn | Vì |
|---|---|---|
| `scale` | số pixel mỗi unit của camera mà hiệu ứng được dựng cho (thường 100) | hiệu ứng dựng bằng unit thế giới; ra pixel canvas phải nhân lại đúng tỉ lệ đó |
| `Position Mode` | `Relative` | hạt bám theo node như con của UI; `Absolute` dùng toạ độ thế giới |
| `Auto Scaling Mode` | xem bảng dưới | quyết hạt co theo màn thế nào |
| offset | vị trí tâm hiệu ứng đo trên demo, quy về unit của hiệu ứng | hiệu ứng tác giả đặt quanh tâm camera của họ, không quanh gốc prefab |

**Auto Scaling Mode:**

| Chế độ | Làm gì | Hệ quả khi màn khác cỡ thiết kế |
|---|---|---|
| `Transform` (mặc định) | ép `lossyScale` của node về (1, 1, 1), nhưng lúc bake nhân lại `lossyScale` của cha (gồm hệ số canvas) | hạt co cùng bố cục canvas. Đã đo: khung bao mesh hạt tính theo đơn vị canvas trùng nhau ở 1080×2340, 1080×1920, 1440×3120, 1536×2048 |
| `UIParticle` | nhân `scale` với nghịch đảo scale của canvas gốc, thêm hệ số canvas khi hệ hạt dùng Scaling Mode `Local` | chưa đo; đổi sang chế độ này thì đo lại như dòng trên |
| `None` | không làm gì | scale theo cây node như thường |

Hiệu ứng phải giữ tỉ lệ với bố cục trên mọi máy thì đo ở vài cỡ màn (`demo-compare`), không chỉ ở cỡ thiết kế. **Sổ tay** —
cố định `randomSeed` mọi hệ hạt, khoá `Time.captureFramerate`, đọc `_lastBounds` của từng `UIParticleRenderer` (reflection), đổi
sang đơn vị canvas tương đối với một mốc bố cục; mỗi cỡ màn ra cùng số là hạt co theo canvas. Vùng phát hạt dựng theo bề rộng
thiết kế thì màn rộng hơn (tablet) để trống hai bên dù cỡ hạt đúng.

## Điều khiển

| Muốn | Gọi | Đừng gọi |
|---|---|---|
| Bắt đầu, phát lại từ đầu | `StartEmission()` rồi `Play()` (mô phỏng lại từ giây 0) | |
| Thôi phát, hạt đang bay rơi nốt | `StopEmission()` | `Stop()`: dừng phát **và** đặt `isPaused`, hạt đang bay đứng hình giữa màn |
| Đóng băng tạm rồi chạy tiếp | `Pause()`, rồi `Resume()` | `Play()` để chạy tiếp: nó phát lại từ đầu |
| Cả hiệu ứng chậm, nhanh hơn, giữ dáng | ô `Time Scale Multiplier` (`timeScaleMultiplier`, < 1 là chậm): UIParticle nhân deltaTime mô phỏng của mọi hệ con với nó, vẫn theo Unscaled Time | `Simulation Speed` trên prefab gói: sửa đồ của gói, và chưa kiểm có ăn khi UIParticle tự mô phỏng |

Hạt bay nốt rồi mới tắt object: chờ hết `startLifetime` lớn nhất sau `StopEmission()`, hoặc tắt sau khi lớp phủ khác đã che.

## Bẫy

| Triệu chứng | Nguyên nhân · cách tránh |
|---|---|
| Hạt hiện thành ô vuông đặc (đỏ, hồng) qua UIParticle, trong Scene view vẫn đúng | emitter dùng material mặc định (`Particles/Standard Unlit`) hay shader cần dữ liệu camera · gán material hạt có texture và shader hợp canvas; prefab VFX gốc giữ nguyên, đổi bằng override trên instance |
| Hạt qua UIParticle không hiện, hoặc hiện thành ô vuông đen, dù hệ hạt có hạt (`particleCount` > 0; `isPlaying` false, `isPaused` true là bình thường vì UIParticle tự mô phỏng) | material dùng `Particles/Standard Unlit` (hay gặp ở gói store). Đã đo: bật soft particle thì không hiện, tắt thì ô vuông đen · tạo bản material ở dự án cùng texture, cùng phép blend, shader `Mobile/Particles/*` (`_SrcBlend` 5, `_DstBlend` 1 là additive → `Mobile/Particles/Additive`); gán bằng override trên instance, không sửa material của gói — `docs/Editor/ParticleCanvasMaterials.md` làm việc này |
| Hạt lệch chỗ hay lệch cỡ so với demo dù khung tĩnh đã khớp | thiếu `scale` hoặc offset theo khung của tác giả · đo tâm, cỡ hiệu ứng trên demo, quy về unit rồi đặt |
| Kiểm bằng ảnh chụp canvas ngoài Play ra đúng mà trong game sai | ảnh chụp đổi canvas sang chế độ render khác · kiểm trong Play ở chế độ render của game (`workflow` › Nghiệm thu) |
| Shape Box phủ rộng mà hạt như đứng yên | đã ghi ở `ui-reskin` › tra cứu › Hành vi UGUI, prefab, sprite cần biết |
