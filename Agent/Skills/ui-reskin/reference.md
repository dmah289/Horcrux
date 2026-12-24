# ui-reskin — tra cứu

## Chọn công cụ

| Câu hỏi | Công cụ |
|---|---|
| cây, override, wiring của prefab trước và sau khi sửa | `PrefabDump`, `PrefabAudit` |
| sửa, thay khối, tạo variant prefab | `PrefabEdit` |
| bố cục ngoài Play; một look ở vài giá trị; vật world | `UICapture` |
| vùng chữ được phép nằm, lớp của chữ art, số lệch với demo | `DemoCompare` |
| chữ có tràn khung không, cả thư mục | `PrefabAudit.TextFit` |
| khung hay cỡ chữ vừa đổi: nhãn nào, chuỗi nào nhỏ đi, chỗ ngắt nào bỏ được | `TextFrameDiff` |
| chuyển chữ TMP sang UniText giữ kiểu viền bóng | `TmpToUniText` |
| atlas thiếu, trùng, trang thưa; art cũ object tắt còn giữ | `AtlasAudit`, `SpriteAtlasBuilder`, `HiddenArt` |
| màn cần service, nhiều cỡ màn | `playrun.sh` với `SIZES` (`Probe`) |

Lệnh, API: `docs/Editor/UIReskin.md`, `TmpToUniText.md`, `SpriteAtlasBuilder.md`, `Probe.md`; hạt và Spine trên canvas khi dự án dùng hai thư viện đó: `docs/ToolUsage/UIParticle.md`, `Spine.md`.

## Đổi khung chữ

Khung, cỡ tối đa, padding hay scale của cha đổi thì mọi chuỗi từng được chỉnh theo khung cũ đều phải xét lại, cả khi khung rộng ra.

- **Phần trăm và cỡ thật là hai số khác nhau.** Autosize co theo tỉ số khung trên cỡ tối đa: bề rộng theo em quyết định cỡ của từ dài nhất, chiều cao
  theo em quyết định cỡ của chữ nhiều dòng. Khung to hơn mà cỡ tối đa tăng nhanh hơn thì phần trăm giảm dù chữ thật không nhỏ đi.
- **Tìm nhãn đổi bằng công cụ, không theo trí nhớ:** prefab lồng và variant đổi theo mà diff của chúng trống.
- **Đo bằng mọi chuỗi thật** của nhãn, mọi ngôn ngữ; một chuỗi hiện ở nhiều khung thì khung không được nới là giới hạn.
- **Khung hẹp lại:** chuỗi nhỏ đi thật thì rút ngắn, theo `localize` › tra cứu › Rút ngắn cho vừa khung, hoặc báo developer sửa khung.
- **Khung rộng ra:** gỡ nhượng bộ của khung cũ: chỗ ngắt gõ tay, dấu gạch chỉ để ngắt, từ chọn vì ngắn chứ không vì đúng, ngoại lệ đã ghi. Chỗ ngắt
  tự động có thể xấu hơn chỗ gõ tay, nên máy chỉ nêu ứng viên.
- **Ngưỡng tính theo phần trăm** (test, mức chặn, ngân sách chữ) chọn cho cỡ tối đa cũ: đưa developer cỡ thật ở ngưỡng trước–sau để chọn lại. Test
  đỏ vì ngưỡng lệch thì không đi tìm chuỗi mẫu khác cho xanh.
- **Kiểm lại vừa đủ:** chỉ bỏ chỗ ngắt thì đo lại là xong; đổi từ thì kiểm mù lại, kèm các tên dễ lẫn. Số ngân sách chữ ghi trong tài liệu, ngữ cảnh dịch
  sửa cùng lượt.
- **Chưa sửa prefab** thì thử trên bản chép và so hai bản trước, vì chọn khung lúc này rẻ hơn dịch lại.

## Dựng prefab

- **Skin trên prefab có hành vi:** script, address, reference đã nối là hợp đồng với code; dựng lại là nối lại từng ô và mất
  override. Cây hình cũ **tắt** thay vì xoá để merge với prefab gốc không vỡ; **cây giữ, art cũ thì gỡ** (art khác style
  không quay lại).
- **Nguồn hình:** màu, nhãn skin cũ gán theo ý nghĩa cũng là skin cũ, nền đổi tông thì soát viền của chữ nằm trên nó; vai tham chiếu không có hình cho thì hỏi.
- **Art cũ còn vẽ ở đâu** (theo GUID): bản sao trong tool thiết kế, preview, prefab song song — nêu từng nơi cho developer quyết.
- **Khối dùng chung, variant:** đổi kiểu ở một chỗ thì mọi chỗ theo; thêm mục mới là *thêm*, không chép.
- **Tắt cây skin cũ:** `GetComponentInChildren`, `GetComponentsInChildren(false)` bỏ qua object tắt, reference kéo thả thì
  không — soát code với tới object nào trước khi tắt. Dạng thường gặp là variant của prefab gốc.
- **Override cho một nhóm variant** đặt tại gốc tầng giữa (`PrefabAudit.ApplyOverrides`); chép sang từng variant là n bản
  buộc khớp, đặt ở gốc rộng hơn kéo theo nhóm khác.
- **Nhiễu layout:** LayoutGroup, ContentSizeFitter ghi đè vị trí, cỡ mỗi lần tính; override đó che thay đổi của prefab gốc —
  gỡ bằng `PrefabAudit.PruneNoise`, xem danh sách trước: cùng một property có thể là ý đồ.
- **Số đo trên demo:** một pixel demo là một đơn vị UI khi reference resolution bằng cỡ demo. Rect của art gồm cả bóng và
  viền trong suốt, nên khung đo trên demo nhỏ hơn rect.
- **Chữ co:** khung co là vùng chữ được phép nằm (lòng trừ viền, gờ, icon), không phải rect của Image; phần chạy theo nhịp
  (chấm, số đếm) neo về phía phần đứng yên. Mỗi lần thay art xét từng chữ — chữ có thể đổi thì bật autosize, cỡ tối đa là cỡ demo. Đo vùng chữ được phép
  nằm trên art (`DemoCompare.InnerRegion`), đặt rect của chữ đúng vùng, soát cả thư mục prefab bằng `PrefabAudit.TextFit`.
  Khung mọc cao theo số dòng thì bề ngang vẫn theo lòng. Khung chữ trên demo là trạng thái dài nhất. Mỗi loại chữ co
  theo chiều nào: `async-presentation` › tra cứu › Renderer và chữ.
- **Thanh co giãn có trang trí:** co kéo méo trang trí và trượt vạch; cắt giữ art đứng yên. Bước k/tổng nằm ở tâm vạch k để
  mỗi lần dừng đầu ruột chạm đúng một vạch. Cắt hay che một renderer thì làm trong chính nó (shader, tham số theo renderer);
  mask dùng chung kéo theo mọi renderer khác cùng dải.
- **Khung nổi:** nằm trọn vùng an toàn và chỉ đúng vật là ràng buộc cứng; phía ưu tiên, mũi tên giữa hộp nhường khi thiếu
  chỗ.
- **9-slice:** đọc border hiện có trước khi ghi. Art hai màu (thân và chân khác màu) chỉ đổi cạnh trên, dưới để vạch chia không bị kéo giãn; chân dày mỏng khác
  art thì chỉnh `pixelsPerUnitMultiplier` trên Image, không sửa border.
- **Neo theo màn:** nền phủ ra ngoài safe area, nội dung bấm được nằm trong; khối thiết kế theo một bề rộng thì giữ bề rộng
  đó. Màn hẹp hơn bề rộng thiết kế thì thu nhỏ đều, rộng hơn (tablet) thì nằm giữa. Art vẽ sẵn chi tiết (bóng
  sàn, khe) thì con đặt theo pixel của ảnh và phóng cùng ảnh. Fitter chạy trong Editor khai giá trị nó ghi là driven
  (`DrivenRectTransformTracker`, `overrideSprite`) để đổi Game view không làm bẩn asset.

## Soát prefab

- **Nhìn trước khi sửa:** dump cây và override (`PrefabDump`, `PrefabAudit.ListOverrides`), contact sheet art
  (`DemoCompare.ContactSheet`), báo cáo sprite (`SpriteSlicing.Report`). Sau khi thay khối (`PrefabEdit.ReplaceWithPrefab`)
  hay ghép prefab, soát wiring bằng `PrefabDump.Refs`: ô trỏ sai chỗ không lỗi nào báo tới lúc bấm.
- **Edit mode cho dựng và soát; Play cho thứ cần dữ liệu thật.** Bố cục khối chụp canvas ngoài Play (`UICapture.Canvas`);
  một look ở vài giá trị chụp copy, mỗi ô một giá trị (`UICapture.Variants`; vật world `UICapture.World`, đúng px mỗi unit
  của demo). Màn cần service thì vào Play; nhiều cỡ gom một lần `playrun.sh` với `SIZES`.
- **Hình đúng ở Prefab Mode mà sai ở Play:** liệt kê điều kiện vẽ khác nhau giữa hai nơi (chế độ render canvas, camera,
  mask, quality), lật từng cái trên bản chạy, không lưu, tới khi gọi tên được nguyên nhân rồi mới sửa asset.

## Chữ art

Kiểu chữ có sẵn chỉ dùng khi khớp số từng lớp; sửa kiểu dùng chung là đổi mọi chữ khác đang dùng nó. Màu đặt đúng mà ảnh
ra khác thì tìm khâu đổi màu, không chỉnh mò.

**Sổ tay** — cắt một đường qua nét dày từ nền vào tới ruột, kéo tiếp sang phía bóng; mỗi dải màu là một lớp, cho màu và bề
dày px (`DemoCompare.Layers`). Màu lấy ở lõi dải, không ở pixel mép (khử răng cưa trộn màu lớp kề); ruột gradient đo cả hai
đầu. Bề dày đo bằng px ở cỡ demo rồi mới đổi ra đơn vị của kiểu chữ — đơn vị tương đối theo cỡ chữ thì đổi cỡ là đổi bề dày.
Bóng đổ cho chữ khối nổi: thiếu nó chữ dẹt dù màu và khung đều đúng. Nghiệm thu: cùng đường cắt trên demo và ảnh chụp ra cùng
số dải, màu và bề dày từng dải khớp (`DemoCompare.LayerDiff`). Khâu đổi màu hay gặp: không gian màu, alpha cha, tint, lớp đè.

## Atlas

- **Soát, dựng:** `AtlasAudit` mỗi khi thêm art UI, dựng bằng `SpriteAtlasBuilder` (`docs/Editor/SpriteAtlasBuilder.md`).
- **Chỗ đặt:** một màn vẽ từ ít atlas nhất, không nạp trang mà phần lớn nó không dùng. Art của một màn vào atlas của màn; art nhiều màn cùng dùng vào atlas chung hoặc atlas của bên luôn có mặt
  (khung popup mở trên mọi màn). Thư mục art là packable của atlas để art mới thả vào tự vào atlas; thứ không nên pack dời
  sang thư mục khác — GUID giữ, nhưng đường dẫn viết bằng chữ trong code, bảng layout thì vỡ: grep đường dẫn cũ sau mỗi lần dời.
- **Để lẻ hay pack:** sprite to hơn trang thì để lẻ. Nền theo loại máy (mobile, tablet) chỉ một bản hiện, pack chung là nạp cả hai. Sprite to mà vừa trang
  (`BIG`): so trang nhỏ hơn cộng texture lẻ với trang lớn chứa nó — texture lẻ cỡ lẻ trên Android rơi về format nặng hơn nên
  thường thua. Art của scene nằm sẵn trong build (boot, loading) mà atlas đi Addressables: scene kéo cả trang vào build thêm một
  bản và giữ trang suốt lúc scene sống — để lẻ, hoặc atlas riêng không đi Addressables; soát bằng Addressables Analyze, rule
  `Check Scene to Addressable Duplicate Dependencies`.
- **Entry tường minh:** atlas nhiều bundle cùng dùng không là entry thì mỗi bundle chép một bản (`DUP`). Thứ mọi màn dùng nạp
  lúc boot, thứ của một màn đi với màn; khai ở bảng layout của dự án (`AddressablesLayout`). Cài đặt importer theo spec atlas
  sẵn có của dự án.
- **Dependency ẩn:** ô của chế độ đang tắt (mesh trên renderer hạt vẽ Billboard, material của lớp tắt) vẫn kéo asset vào
  bundle; thêm VFX hay prefab bên thứ ba thì đọc `GetDependencies` của prefab nhận, gỡ ô thừa.
- **Gỡ art cũ, giữ cây:** skin cũ tắt mà còn giữ sprite kéo theo cả trang atlas cũ — `Usage` báo `off`. Gỡ reference art,
  giữ object (`HiddenArt`, `docs/Editor/UIReskin.md`); trên variant gỡ là override, prefab gốc không đổi. Gốc tắt không phải
  lúc nào cũng là skin cũ (ô thưởng, nút chỉ hiện ở một màn, trạng thái code bật lên): chọn gốc từ `List` theo tay, rồi vào
  Play mở từng màn đã gỡ, xem hình và console.
- **Số nghiệm thu:** batch trong Play (`UnityEditor.UnityStats.batches`), số trang và fill (`AtlasAudit.Atlases`), không còn
  `DUP`, texture lẻ ngoài thứ cố ý để lẻ, atlas cũ chỉ object tắt giữ; ảnh trước–sau sai khác ~0.

## Hành vi UGUI, prefab, sprite cần biết

| Triệu chứng | Nguyên nhân · cách tránh |
|---|---|
| Thay đổi trên instance trong scene mất sau khi lưu thành prefab | modification không được ghi lại · sửa trong nội dung prefab (`PrefabEdit.Edit`) hoặc gọi `RecordPrefabInstancePropertyModifications` |
| Sửa prefab gốc mà màn không đổi | override lồng ở variant hay instance che giá trị gốc · `ListOverrides` trên chuỗi variant, gỡ đúng dòng |
| Prefab mở riêng thành khung 0×0; diff có anchor, size, vị trí root về 0 | Apply từ instance là con LayoutGroup ghi cả rect layout đang điều khiển · apply theo từng property, không Apply All; trả rect root về bản commit |
| Border đặt xong vẫn như cũ | sprite Multiple bỏ qua `spriteBorder` của importer · `SpriteSlicing.SetBorder` (đi qua sprite data provider) |
| Đường dẫn của sprite đã pack là file `.spriteatlasv2` | `sprite.texture` trả trang atlas · lấy nguồn bằng `AssetDatabase.GetAssetPath(sprite)` |
| Art đã vào atlas mà bundle vẫn chứa texture nguồn | RawImage, material, sprite asset TMP giữ thẳng texture, không qua atlas · chấp nhận khi nhỏ, hoặc tách art đó ra |
| Sprite lấy ra là mảnh vụn | `LoadAssetAtPath<Sprite>` trả mảnh đầu · `SpriteSlicing.LargestSlice`; art một mảnh mà importer Multiple tự cắt thì `SpriteSlicing.MakeSingle` — đổi mode tay để lại bảng mảnh cũ trong `.meta` |
| Số đo pixel lệch đều một tỉ lệ | texture nguồn vượt Max Size nên bị thu lúc import · `SpriteSlicing.Report` báo `SHRUNK`, nâng Max Size |
| Diff prefab sau khi lưu qua `PrefabEdit` có dòng mình không sửa | Unity ghi lại field mới có mặc định, cờ nội bộ (`m_WasSpriteAssigned`) · đọc diff trước khi commit để biết, không gỡ tay |
| Đổi `SpriteRenderer` từ Sliced, Tiled sang Simple qua script, sprite phóng méo gấp nhiều lần | Editor quy `size` cũ vào `localScale` khi đổi `drawMode` · đặt scale sau khi đổi mode, đọc `bounds` trước khi lưu |
| Ghi giá trị vào SerializedProperty ném lỗi kiểu, hoặc lưu xong giá trị vẫn như cũ | property là Float mà ghi `intValue`; Vector2 mà ghi `vector3Value` thì bỏ qua im lặng, lần lưu prefab vẫn kéo theo nhiễu serialize · đọc `propertyType` trước, đọc lại giá trị sau khi lưu |
| Atlas đã dựng mà màn vẫn vẽ từ texture lẻ; `AtlasAudit.Atlases` không có dòng `page` | Sprite Packer của dự án đang `Disabled` · Project Settings › Editor › Sprite Packer › Mode `Sprite Atlas V2 - Enabled` |
| Atlas variant: sprite biến mất, hay lúc chạy Unity chọn bản ngẫu nhiên | cả master và variant bật Include in Build thì Unity chọn một bản ngẫu nhiên · tắt ở bản không dùng; tắt Include in Build mà không cấp atlas qua `SpriteAtlasManager.atlasRequested` thì sprite biến mất |

## Hành vi hạt, shader, chữ, Canvas

| Triệu chứng | Nguyên nhân · cách tránh |
|---|---|
| Hạt trên canvas vẽ thành khối màu đặc ở Play, Prefab Mode và ảnh chụp canvas vẫn đúng | material hạt dùng shader không dành cho UI, cần dữ liệu camera mà canvas Overlay không có · hạt bake vào canvas (UIParticle) dùng shader UI, kiểm trong Play ở đúng chế độ render của game |
| Hạt UI phải phủ một khối rộng mà vẫn bung từ một điểm; đổi Shape sang Box thì hạt như đứng yên | Shape tính theo đơn vị thế giới, nhân scale bake (UIParticle) và scale các node — đổi ra px theo khung cần phủ trước khi đặt · Box phát dọc trục Z của shape, nhìn từ camera là bay vào màn: Spherical Direction để hạt toả trong mặt phẳng màn |
| Console báo material "doesn't have a texture property '_MainTex'" từ `Canvas.SendWillRenderCanvases` | Graphic gán texture của nó vào `_MainTex` mỗi lần canvas dựng lại, kể cả khi shader không lấy mẫu texture · shader UI viết tay khai `[PerRendererData] _MainTex`; nằm dưới Mask, RectMask2D thì cần thêm khối stencil, `_ColorMask` và `_ClipRect` như `UI/Default`, thiếu thì không bị cắt |
| Lớp phủ màu đặt cùng sprite với art ra bản tối của art, không ra màu phủ | shader UI mặc định nhân màu Image với texture · phủ bằng bản trắng của art giữ nguyên alpha (`SpriteSilhouette.Create`, art đổi thì gọi lại), hoặc shader thay màu giữ alpha — material khác thì tách batch; màu + % hoạ sĩ fit lại theo `Memory/demo-compare.md` |
| Glow màu trên nền màu đậm ra trắng, hồng | blend cộng cộng cả màu nền · glow cần giữ màu dùng alpha blend; cộng chỉ cho ánh sáng trên nền tối |
| Chữ TMP có `<sprite=0>` không hiện gì, không lỗi | sprite asset có face info bằng 0 · `TmpSpriteAssetBuilder.Create` |
| Không chữ UniText nào được vẽ, ảnh chụp có số batches thấp bất thường | plugin GPU của UniText tách khi package cập nhật lúc Editor chạy · khởi động lại Editor trước mọi phép chụp, đo |
| Đổi preset kiểu chữ UniText bằng `SerializedObject`, dữ liệu đúng mà hình giữ viền cũ | component đang sống không nghe thay đổi serialize từ ngoài (`OnValidate` rỗng) · đổi qua `StylePresets.Clear`, `Add` |
| Ảnh chụp ngay sau đổi cỡ Game view vẫn bố cục cũ | layout và fitter cập nhật vài frame sau · chờ vài frame, hoặc chụp canvas ngoài Play |
| Một phần tử đổi làm cả Canvas dựng lại | Canvas dựng lại mọi Graphic của nó khi một phần tử đổi · phần tử động (đồng hồ, thanh chạy) đặt trên sub-Canvas riêng |
| Graphic không tương tác vẫn chặn raycast, tốn chi phí input | `Raycast Target` mặc định bật · tắt trên mọi Graphic không tương tác |
| Image Sliced vẽ cả phần giữa dù đã bị che; `Use Sprite Mesh` không có tác dụng | `Use Sprite Mesh` chỉ chạy khi sprite import Mesh Type = Tight (ít vùng trong suốt hơn, nhiều đỉnh hơn), sprite 9-slice vẫn cần Full Rect *(tên field chưa kiểm trên Unity 6)* · tắt `Fill Center` trên Image Sliced có phần giữa bị che *(chưa kiểm)* |
