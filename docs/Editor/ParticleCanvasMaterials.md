Code: `Editor/ParticleCanvas/`

# ParticleCanvasMaterials — material hạt cho canvas

Khi dự án dùng UIParticle (com.coffee.ui-particle): hạt có material `Particles/Standard Unlit` (hay gặp ở gói store) bake lên
canvas thì không hiện hoặc thành ô vuông đen (`docs/ToolUsage/UIParticle.md` › Bẫy). Tool đổi từng slot material đó sang bản
`Mobile/Particles/*` cùng texture, cùng phép blend, đặt ở thư mục của dự án. Material và prefab của gói giữ nguyên: trên
instance lồng, renderer nhận bản mới thành override. Tool không tham chiếu UIParticle, dự án không cài package vẫn compile.

## Ngữ cảnh đã chốt

| Mục | Chốt |
|---|---|
| Người dùng | agent qua eval khi nhận gói VFX dùng trên canvas · developer qua menu chuột phải |
| Đầu vào | một GameObject gốc (con của nó gồm cả object tắt) và thư mục đích trong `Assets` |
| Đầu ra | material `<tên gốc>_UI.mat` trong thư mục đích; slot `m_Materials` của mỗi `ParticleSystemRenderer` (gồm slot trail) trỏ sang bản đó; một dòng báo mỗi slot đã xử lý |
| Ranh giới | chỉ slot dùng đúng shader `Particles/Standard Unlit`; chỉ chép texture, tiling, offset của `_MainTex` |

## Dùng

```csharp
// eval: sửa prefab qua PrefabEdit để kết quả là asset đã lưu
string log = null;
Horcrux.Editor.UIReskin.PrefabEdit.Edit("Assets/Game/UI/PopupX.prefab", root =>
    log = Horcrux.Editor.ParticleCanvas.ParticleCanvasMaterials.Convert(
        Horcrux.Editor.UIReskin.PrefabEdit.Child(root, "content/vfx").gameObject, "Assets/Game/VFX/Materials/PopupX"));
```

Menu: chọn object (Hierarchy hay Prefab Mode) → chuột phải → **Horcrux › Particle Materials For Canvas** → chọn thư mục trong
`Assets`. Kết quả in ở Console; đổi slot đi qua Undo, prefab đang mở cần lưu.

## Blend → shader

| `_SrcBlend` / `_DstBlend` của gốc | Shader của bản sao |
|---|---|
| 5 / 1 (SrcAlpha, One — additive) | `Mobile/Particles/Additive` |
| 5 / 10 (SrcAlpha, OneMinusSrcAlpha — alpha blend) | `Mobile/Particles/Alpha Blended` |
| khác | không đổi, dòng `bỏ qua`; thêm hàng vào `CanvasShaderFor` khi có material thật cần |

## Đọc kết quả

| Dòng | Nghĩa | Làm |
|---|---|---|
| `tạo <đường dẫn>[slot] <gốc> → <bản sao> (<shader>)` | bản sao mới, slot đã trỏ sang | lưu prefab, xem trong Play |
| `dùng lại …` | đã có bản sao cùng tên, cùng texture và shader | — |
| `bỏ qua …: blend a/b …` | phép blend chưa có shader Mobile tương ứng | chọn shader tay, hoặc mở rộng bảng |
| `bỏ qua …: … đã có nhưng khác texture hoặc shader` | hai gói có material trùng tên | đổi thư mục đích cho gói này |
| `cảnh báo …: tint _Color …` | gốc có tint khác trắng; shader Mobile chỉ nhân màu hạt | đưa màu vào Start Color / Color over Lifetime bằng override |
| `không slot nào dùng Particles/Standard Unlit` | không có gì để đổi | — |

## Bẫy

| Thấy | Vì |
|---|---|
| Material Standard Unlit dựng bằng script có blend 1/0 dù đã `SetFloat` | `AssetDatabase.CreateAsset` đặt lại `_SrcBlend`, `_DstBlend` của shader này; gán blend sau khi tạo asset (test làm vậy) |

Test: `Tests/EditMode/ParticleCanvasMaterialsTests.cs`.
