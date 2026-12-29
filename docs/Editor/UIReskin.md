# UIReskin — dựng, soát, chụp và đo prefab UI theo demo

Code: `Editor/UIReskin/` · bản Python của `Layers`: `Editor/UIReskin/Tools~/layers.py`

Bộ hàm tĩnh cho agent khi dựng UI hay art world theo ảnh demo: sửa prefab và tạo variant, dựng node UGUI, soát override và
reference, đặt 9-slice, tạo sprite asset TMP, chụp canvas và vật world, đo ảnh. Mỗi hàm gọi được bằng **một dòng** từ eval của Editor (MCP
`execute_code`, Unity CLI `script eval`): khung lặp lại (nạp, lưu, dỡ, trả trạng thái) viết một lần ở đây, đã compile thật,
nên eval chỉ còn phần riêng của bài.

Cách dùng chúng trong một task reskin ở `Agent/Skills/ui-reskin/SKILL.md`. Đặt cỡ Game view và vào Play từ scene đầu ở
`docs/Editor/Probe.md` (`GameViewSize`, `PlayFrom`).

## Ngữ cảnh đã chốt

| Mục | Chốt |
|---|---|
| Người dùng | agent, qua eval; developer review code |
| Ranh giới | Horcrux giữ thao tác chung của UGUI, prefab, ảnh. Dự án giữ đường tới màn cần chụp (mở popup, đổi tab) |
| Chỗ đặt | `Editor/UIReskin/`, assembly `com.horcrux.editor`, namespace `Horcrux.Editor.UIReskin` |
| Phụ thuộc | UniText (`LightSide.UniText`) cho chữ; TMP (`Unity.TextMeshPro`) chỉ cho `TmpSpriteAssetBuilder`, dự án còn dùng TMP mới cần. `SpriteSlicing.SetBorder` cần package `com.unity.2d.sprite`: thiếu package thì hàm không compile (define `HORCRUX_SPRITE_EDITOR`), phần còn lại vẫn chạy |

**Cố ý KHÔNG làm**

| Không làm | Vì |
|---|---|
| Menu, cửa sổ Editor | người gọi là agent qua eval; developer làm tay đã có Prefab Mode |
| Vẽ chữ lên ảnh so sánh | cần font và shader; vạch lưới theo y tuyệt đối đủ để đọc số hàng |
| Chụp prefab chưa đặt vào scene | chưa có người dùng: popup cần dữ liệu của service mới hiện đúng, nên chụp trong Play |
| Tự gỡ override, tự sửa border khi soát | ghi đè thứ đã author là khó đảo ngược: hàm soát chỉ in, hàm gỡ mặc định chạy thử |

**Quyết định trái trực giác**

| Chỗ | Vì |
|---|---|
| Ảnh đo theo gốc **trên trái** | số đo khớp phần mềm ảnh và ảnh demo; `Texture2D` gốc dưới trái được lật một lần lúc nạp |
| `PrefabEdit.CreateVariant` lưu variant trống rồi sửa qua `Edit` | sửa trên instance trong scene mà không ghi lại modification thì mất khi lưu; sửa trong nội dung prefab thì thay đổi tự thành override |
| Override nhiễu xác định theo **component trên instance** (cha có LayoutGroup, chính nó có ContentSizeFitter), không theo tên property | cùng `m_AnchoredPosition` là ý đồ ở object tự do và là rác ở con của LayoutGroup |
| `UICapture.Canvas` tắt bật lại behaviour `[ExecuteAlways]` của dự án | fitter đọc bề rộng cha ở `Update`; chụp đồng bộ không có frame nào chạy giữa đổi cỡ và vẽ |
| `UICapture.Variants` chụp trên **copy** trong preview scene, không trên object gốc | nguồn hay là con của prefab asset (không nằm trong scene nào), và mọi giá trị `pose` đặt mất theo copy: không phải trả lại, không làm bẩn prefab đang mở Prefab Mode |
| `TmpSpriteAssetBuilder` ghi `m_Version` | asset version rỗng bị TMP nâng cấp lúc nạp và xoá bảng glyph |

## API

### `PrefabEdit`

| Member | Hợp đồng |
|---|---|
| `Edit(string prefabPath, Action<GameObject> edit)` | nạp nội dung prefab vào scene cô lập, gọi `edit(root)`, lưu, dỡ. `edit` ném thì không lưu, exception đi tiếp. Trả đường dẫn. Lưu là Unity ghi lại cả file: field không còn trong class bị xoá, object stripped của prefab lồng đổi fileID, khối `m_Modifications` đổi chỗ — diff có dòng xoá ngoài phần sửa. Cần diff chỉ mang phần sửa thì lấy bản HEAD, chèn khối object mới cùng dòng ref, dòng `m_Children` từ bản đã lưu, import lại rồi đọc ref qua engine |
| `CreateVariant(string basePath, string variantPath, Action<GameObject> edit = null)` | variant mới (tạo thư mục nếu thiếu), rồi `Edit` nếu có `edit`. Đã có file thì ném |
| `Child(GameObject root, string path)` | `Transform.Find` kể cả object tắt; không có thì ném kèm tên các con của cha gần nhất |
| `ReplaceWithPrefab(Transform old, GameObject prefab)` | gọi trong `edit`: instance của `prefab` thế chỗ `old` — cùng cha, tên, thứ tự, transform (rect đủ anchor, pivot, cỡ, vị trí), trạng thái bật; mọi ô trong cây (trừ `Transform`) trỏ vào `old` hay con của nó nối sang object cùng đường dẫn, cùng kiểu trên instance mới, rồi xoá `old`. Trả log `replace`/`remap`/`unmapped`; ô `unmapped` để trống — instance mới thiếu đích, đọc log trước khi lưu. Object mới lấy lại bằng `Child` cùng đường dẫn |
| `AssetByName<T>(string name, string folder = null)` | asset duy nhất đúng tên (kể cả sub-asset như sprite, material); không có hay trùng thì ném kèm đường dẫn |

### `UIBuild` — gọi trong `edit`

| Member | Hợp đồng |
|---|---|
| `Node(Transform parent, string name, Vector2 size = default, Vector2 anchoredPosition = default)` | `RectTransform` neo giữa, pivot giữa, layer UI |
| `Image(parent, name, Sprite sprite, size = default, anchoredPosition = default)` | Sliced khi sprite có border, không thì Simple; `size` zero lấy cỡ gốc; `raycastTarget` tắt |
| `Text(parent, name, string text, float fontSize, UniTextFontStack fontStack, StylePreset look = null, size, anchoredPosition)` | `UniText` một dòng, căn giữa, không xuống dòng, `raycastTarget` tắt; `look` là preset kiểu chữ (viền, bóng) gắn vào Style Presets |
| `Stretch(RectTransform rect)` | anchor 0–1, offset 0 |
| `SetText(Transform target, string text, float size = 0)` | chữ của UniText có sẵn trên `target`; `size > 0` đặt cỡ, chữ autosize thì đặt cả `MaxFontSize` (autosize co từ cỡ tối đa, bỏ qua cỡ thường). Không có UniText thì ném |

### `PrefabAudit`

| Member | Hợp đồng |
|---|---|
| `Report(string folder)` | mỗi prefab: `variant of`, số override từng instance ngoài cùng (`noise n`), `missing script`, `missing ref`, `listener` (UnityEvent lưu sẵn: object, method; target `null` là gãy) |
| `ListOverrides(string prefabPath, string filter = null)` | một dòng mỗi override (định dạng dưới), `+` object, component thêm vào, `-` component gỡ. Override bắt buộc (vị trí, tên root instance) không in |
| `RevertOverrides(string prefabPath, Func<string, bool> select, bool apply = false)` | gỡ override có dòng được `select` chọn; `apply` false chỉ in. Override bắt buộc không bao giờ gỡ |
| `PruneNoise(string prefabPath, bool apply = false)` | `RevertOverrides` với mọi dòng `~` |
| `TextFit(string folder)` | soát chữ đổi theo dữ liệu có co trong vùng art: mỗi prefab có UniText một khối, mỗi chữ `node \| size s \| auto min-max` (hay `auto off`) `\| set by Type.field`. Chữ do code ghi là chữ có script giữ reference tới nó hay GameObject của nó, hoặc script không phải UI cùng object. Dòng nghi mở đầu `!`: `fixed` (code ghi mà tắt autosize) · `image rect` (autosize mà phủ đúng rect Image cha, co trong cả art nên đè viền). Script ở prefab khác, scene, hay ghi qua `Find` thì không thấy: chữ không cờ chưa chắc tĩnh |
| `FitTexts(string prefabPath, string nodePath, IEnumerable<string> texts, UniTextFontStack fonts = null)` | đặt từng chuỗi vào chữ UniText ở `nodePath` (đường dẫn như dòng của `TextFit`), để chính UniText co và ngắt dòng, trả `List<TextFitSample>` theo đúng thứ tự; prefab không lưu. Dùng khi một khung nhận nhiều chuỗi: tên dài nhất, bản dịch, mọi ứng viên cần so số với nhau. `fonts` thay bộ font của nhãn lúc đo: chữ có ký tự chưa nhập thì đưa `LocalizationFonts.Stack`, không thì đo ra ô trống. Không có UniText ở đó thì `ArgumentException` |
| `FitProblems(string prefabPath, string nodePath, string source, IEnumerable<string> texts, float minRatio)` | so từng chuỗi với câu gốc `source` trong cùng khung; mỗi chuỗi nhỏ hơn `minRatio` lần câu gốc, tràn mà câu gốc không tràn, hay thiếu ký tự ra một dòng `chữ từng dòng \| size 61% \| overflow \| missing č`; rỗng là đạt. Dùng cho bản dịch, giá trong store: chữ autosize co nhỏ chứ không tràn, nhìn ảnh không thấy. Một câu hiện ở nhiều khung thì đo ở từng khung |
| `ApplyOverrides(string prefabPath, Func<string, bool> select, string targetPath, bool apply = false)` | đẩy override có dòng được `select` chọn lên `targetPath` trong chuỗi gốc (variant lên base, base tầng giữa): override rời `prefabPath`, mọi variant khác của target nhận giá trị. `apply` false chỉ in. `targetPath` ngoài chuỗi gốc của một dòng được chọn thì `ArgumentException` trước khi ghi. Sửa cho một nhóm variant thì đẩy lên gốc hẹp nhất phủ đúng nhóm; reference tới object chỉ có ở variant không đẩy được |

`TextFitSample`:

| Field | Nghĩa |
|---|---|
| `Scale` | cỡ vẽ ra chia cỡ author (cỡ tối đa khi autosize). UniText co tới khi **từ dài nhất** nguyên trên một dòng, nên một từ 15 chữ nhỏ hơn câu ba từ ngắn |
| `Lines` | chữ từng dòng. Dòng kết bằng U+00AD không được vẽ dấu gạch; cần chừa chỗ cho dấu gạch thì đo chuỗi đã thay U+00AD bằng `-` |
| `Overflows` | khối chữ vẫn lớn hơn khung dù đã co, đúng cả với chữ trong world chỉ rộng một hai đơn vị. UniText dừng co khi gần vừa, nên có chuỗi còn cao hơn khung chừng 2% dù cỡ chưa chạm mức nhỏ nhất (đo 2 trên 438 chuỗi): vẫn là tràn, rút ngắn chữ hay nới khung |
| `SplitsWord` | có dòng hết giữa hai chữ cái, không dấu gạch, không khoảng trắng: người đọc thấy một từ bị xé đôi. Đúng cả với chữ không có dấu cách như tiếng Nhật, nơi UniText bẻ ở bất kỳ ký tự nào. Nối các ký tự bằng U+2060 thì chữ co thay vì bẻ, trừ từ vừa khít bề ngang: UniText vẫn bẻ, và vẫn báo ở đây |
| `Missing` | ký tự không font nào trong font stack có; font hệ điều hành vẽ thay cũng tính là thiếu, vì máy người chơi có thể không có font đó |

### `TextFrameDiff` — khung chữ đổi thì chuỗi nào chịu

Bốn hàm trả chữ để đọc, không ghi prefab thật. Bản cũ lấy từ git, dựng thành prefab tạm ở `Assets/HorcruxTextFrameDiffTemp`, xoá khi đo xong.

| Member | Hợp đồng |
|---|---|
| `Report(string gitRef, string folder, Vector2 screen = default)` | nhãn UniText có khung, cỡ chữ, autosize đổi giữa `gitRef` và bản đang có, trong mọi prefab đổi hay chứa prefab đổi. `screen` là cỡ canvas của màn hẹp nhất, cho khung kéo theo mép màn |
| `Compare(string gitRef, string prefabPath, string nodePath, IEnumerable<string> texts, float readable = 0.8f, string oldNodePath = null)` | đo cùng bộ chuỗi trong khung cũ và khung mới. Đưa vào **mọi** chuỗi thật của nhãn, mọi ngôn ngữ. `oldNodePath` khi nhãn đã đổi tên, đổi chỗ |
| `CompareFrames(oldPath, oldNodePath, prefabPath, nodePath, texts, readable = 0.8f)` | như trên giữa hai nhãn đang có: thử trên bản chép trước khi sửa prefab thật |
| `RemovableBreaks(string prefabPath, IEnumerable<string> texts, params (string NodePath, float MinScale)[] frames)` | xuống dòng gõ tay mà bỏ đi vẫn đạt mức ở mọi khung. Khung khác nhau được đặt mức khác nhau |

Nhãn của `Report`: `! node \| 1.04x0.8 size 0.32 auto từ 0.1 → 1.4x0.819 size 0.35 auto từ 0.1 \| rộng 3.25 → 4em, cao 2.501 → 2.341em`

| Phần | Nghĩa |
|---|---|
| `!` | có chiều hẹp đi **so với cỡ chữ**, hay cỡ chữ nhỏ đi: chạy `Compare`. Không cờ là khung chỉ rộng ra: chạy `RemovableBreaks` |
| `+`, `-` | nhãn thêm, mất. Nhãn đổi tên ra một cặp |
| `1.04x0.8` | vùng chữ được nằm, đã trừ padding và nhân scale của cha. Scale lưu bằng 0 (chờ tween) tính là 1 |
| `rộng … em, cao … em` | khung chia cỡ chữ lớn nhất. Rộng quyết định cỡ của từ dài nhất, cao quyết định cỡ của chữ nhiều dòng |

Dòng của `Compare`, xấu nhất trước: `% a⏎b⏎c \| 73% → 68% \| size 0.234 → 0.239 \| 3 → 3 dòng`

| Cờ | Nghĩa | Làm |
|---|---|---|
| `!` | chữ thật nhỏ đi, hay nay tràn | rút ngắn chữ hoặc sửa khung |
| `%` | chỉ phần trăm giảm vì cỡ tối đa tăng, chữ thật không nhỏ hơn | xem lại ngưỡng tính theo phần trăm, không sửa chữ |

Dòng của `RemovableBreaks`: `Globo⏎de fiesta → Globo de fiesta \| 100% Globo de⏎fiesta · 97% Globo⏎de⏎fiesta`, một phần sau `\|` cho mỗi khung, kèm các dòng khi chữ vẫn
xuống dòng. Đây là ứng viên, người dịch chọn: chỗ ngắt tự động có thể xấu hơn, và `-` trước chỗ ngắt có thể là gạch thật nên ra hai dòng, một bỏ gạch, một giữ.

Giới hạn: chỉ UniText trong prefab, không đọc scene, không so prefab nằm trong submodule · prefab đổi tên thì không ghép được với bản cũ · bản cũ đo bằng font đang có · khung do
`ContentSizeFitter` co theo chữ thì phải đo trong Play. `Report` chạy vài giây tới nửa phút tuỳ số prefab: eval đặt `timeout` 120.

Dòng override: `~ variant | boosters/booster_1:RectTransform.m_AnchoredPosition.x = 12`

| Phần | Nghĩa |
|---|---|
| `~` | nhiễu: anchor, vị trí của con LayoutGroup · cỡ của con Grid hay của trục `childControl` · cỡ theo trục ContentSizeFitter không Unconstrained · `m_TextStyleHashCode` |
| trước `|` | instance ngoài cùng (root của variant in tên root) |
| sau `|` | object trên instance `:` component `.` property `=` giá trị (reference in tên object) |

### `HiddenArt` — art trên skin cũ đã tắt

Skin cũ tắt để giữ cây và merge với prefab gốc, nhưng sprite nó giữ vẫn nạp theo prefab, kéo cả trang atlas cũ. Reskin không
dùng lại art kiểu cũ: gỡ reference art, giữ object.

| Member | Hợp đồng |
|---|---|
| `List(string prefabPath)` | mỗi gốc tắt một dòng `gốc \| N ref \| texture, ...`: object tắt ngoài cùng (`""` khi chính root tắt), hay `object:Type` cho component tắt trên object đang bật |
| `Clear(string prefabPath, string[] roots, bool apply = false)` | gỡ mọi Sprite, Texture2D (kể cả phần tử mảng, như sprite của UV module ParticleSystem) mà component dưới các gốc giữ; object, component giữ nguyên. Gốc đang bật thì ném. Trên variant, gỡ thành override của variant. `apply` false chỉ in `object:Type.property = texture` |

Gốc tắt có thể là skin cũ, cũng có thể là trạng thái code bật lên (ô thưởng, nút chỉ hiện ở một màn): đọc `List` rồi chọn gốc
theo tay. Prefab gốc của variant còn giữ art; build nướng variant thành prefab đầy đủ nên art đã gỡ không theo vào bundle, và
`AtlasAudit.Usage` không đếm art đi qua prefab gốc.

### `SpriteSlicing`

| Member | Hợp đồng |
|---|---|
| `Report(string folder)` | mỗi texture Sprite: cỡ nguồn, `max`, `SHRUNK` khi nguồn vượt Max Size (rect và border đã co, số đo từ art gốc lệch), mode, PPU; từng mảnh với rect, border `(trái,dưới,phải,trên)` |
| `LargestSlice(string texturePath)` | mảnh lớn nhất. `LoadAssetAtPath<Sprite>` trả mảnh đầu, có khi là mảnh vụn |
| `MakeSingle(string texturePath)` | chuyển Single, xoá ba bảng của mảnh cũ trong `.meta` (`sprites`, `nameFileIdTable`, `internalIDToNameTable`), reimport; trả `đường dẫn: n mảnh cũ -> Single tên`. Chỉ đổi mode thì bảng cũ sót lại qua mọi lần reimport. Reference tới mảnh cũ gãy: tìm nơi dùng trước khi gọi. Không cần package 2D Sprite |
| `SetBorder(string texturePath, Vector4 border, string spriteName = null)` | Single hay Multiple; trả `tên: cũ -> mới` hoặc `(giữ)`. `spriteName` null chỉ khi có đúng một mảnh |
| `FitRectToTexture(string texturePath, Vector4? border = null, string spriteName = null)` | kéo rect mảnh về trọn texture đã import (sau khi thay đè PNG của sprite Multiple bằng ảnh cỡ khác, giữ nguyên `fileID` trên prefab), kèm đặt border và `FullRect` nếu có border |

### `SpriteSilhouette` — bản trắng của art

| Member | Hợp đồng |
|---|---|
| `Create(string sourceTexturePath, string destinationPath)` | ghi PNG RGB trắng, alpha từng pixel của file art gốc (không đọc texture đã nén); chép cài đặt import của nguồn (`TextureImporterSettings`, nén mặc định, override Standalone, Android, iPhone, WebGL), border và pivot của mảnh, đặt Single. Gọi lại cùng đích: pixel không đổi thì giữ file, đổi thì ghi đè; GUID giữ. Nguồn không phải Sprite, có khác một mảnh, mảnh không phủ cả ảnh, hay không có pixel trong suốt thì ném. Trả `đích: tên WxH border (l,b,r,t) \| atlas: …` (`none` khi chưa atlas nào pack) |

Dùng khi cần phủ màu phẳng theo đúng hình art: shader UI mặc định nhân màu Image với texture, Image dùng chính art ra bản tối
của art; Image dùng bản trắng ra đúng màu đặt trên Image. Bản trắng cùng thư mục art thì tự vào atlas của art, vẽ chung batch.

### `ComponentTransplant`

| Member | Hợp đồng |
|---|---|
| `CopyLogic(GameObject source, GameObject destination, Func<Component, bool> select = null)` | chép component (mặc định mọi `MonoBehaviour` không phải `UIBehaviour`), giữ giá trị; reference trỏ vào `source` nối lại tới bản chép, tới `destination`, hay tới component cùng kiểu trên `destination`. Trả dòng `copy`, `remap`, `unmapped`. Không tắt, không xoá `source` |

### `TmpSpriteAssetBuilder`

| Member | Hợp đồng |
|---|---|
| `Create(string texturePath, string assetPath)` | mỗi mảnh một glyph theo thứ tự (`<sprite=i>`); face info: point size bằng mảnh cao nhất, ascent 80%, descent −20%; glyph cách hai bên 3.5% chiều cao, mảnh thấp hơn căn giữa dọc; material `TextMeshPro/Sprite`; thiếu shader (dự án không có TMP Essential Resources) thì ném. Đã có file thì ném. Chữ UniText dùng catalog `UniTextSprites` + `SpriteModifier`, không dùng tool này |

### `UICapture`

| Member | Hợp đồng |
|---|---|
| `GameAsync(string pngPath, CancellationToken ct = default)` | Play: chờ cuối frame, ghi PNG đúng cỡ Game view, gồm canvas Overlay |
| `Game(string pngPath)` | như trên, không chờ: file có sau một frame (eval tiếp theo đọc được) |
| `Canvas(Canvas canvas, int width, int height, string pngPath)` | ngoài Play: canvas tạm sang Screen Space–Camera với camera tạm vẽ vào RenderTexture width×height, CanvasScaler tính theo cỡ đó; trả canvas như cũ ở mọi đường ra. Vì vẽ ở chế độ Camera, lỗi chỉ có ở Overlay (material hạt không dùng shader UI) không lộ: kiểm bằng `Game` trong Play. `UIParticle` ngoài Play chỉ bake một lần mỗi frame: dựng object và chụp ở hai eval |
| `Variants(GameObject source, int width, int height, Color background, int count, Action<GameObject, int> pose, string pngPath, int columns = 1)` | ngoài Play, không chạm scene đang mở: copy `source` (object trong prefab asset hay scene) lên canvas tạm, không CanvasScaler (1 đơn vị = 1 px), giữa khung; mỗi lượt `i` gọi `pose(copy, i)` trên **cùng một copy** rồi chụp (nếu `pose` `Instantiate` con tạm phải tự dọn trước lượt sau); ghép lưới như `FrameSheet.Compose`, ảnh 0 trên trái. Dùng để so một look ở vài giá trị thông số (lớp vẽ, độ toả, offset dải sáng, scale) mà không vào Play. Copy tách khỏi nguồn: modifier trong Styles riêng của chữ UniText đổi trên copy không lọt về asset; thứ copy chỉ tham chiếu (preset, material, ScriptableObject) thì `pose` sửa là sửa asset dùng chung |
| `World(GameObject source, int width, int height, float pixelsPerUnit, Color background, int count, Action<GameObject, int> pose, string pngPath, int columns = 1)` | ngoài Play, không chạm scene đang mở: copy `source` (prefab asset hay object trong scene, vật vẽ bằng renderer world) vào preview scene ở gốc toạ độ, camera trực giao `pixelsPerUnit` px mỗi unit world, giữa khung là tâm bounds mọi renderer của copy **trước** `pose` (mọi ảnh cùng khung). Mỗi lượt `pose(copy, i)` rồi chụp, ghép lưới như `Variants`. `Awake`, `Start` không chạy ngoài Play: `pose` gọi thứ cần (reflection tới `Awake`, gọi API đặt số). Đo theo demo: `pixelsPerUnit` = pixel demo trên một unit world của vật kề (ô, hộp) |

### `DemoCompare` — toạ độ gốc trên trái, `RectInt(x, y, width, height)` theo hệ đó

| Member | Hợp đồng |
|---|---|
| `SideBySide(string demoPath, string capturePath, string outPath, int y0 = 0, int y1 = -1)` | demo trái, ảnh chụp đưa về cỡ demo bên phải, khe 20 px hồng; dải hàng `y0..y1`; vạch vàng mỗi 100 px theo y tuyệt đối, dày 3 px ở mỗi 500 |
| `SideBySide(string demoPath, RectInt demoRegion, string capturePath, Vector2Int captureOrigin, string outPath, int zoom = 2)` | một khối: vùng `demoRegion` của demo trái, vùng cùng cỡ bắt đầu ở `captureOrigin` của ảnh chụp phải, không đổi cỡ; khe 20 px hồng; mỗi pixel phóng `zoom` lần không nội suy. Vùng ra ngoài ảnh thì ném |
| `BBox(string imagePath, RectInt region, Func<Color32, bool> match)` | `x0,y0 x1,y1 (w x h)`, góc tính vào; không có là `none` |
| `Near(Color32 color, int tolerance)` | điều kiện cho `BBox`: lệch từng kênh RGB ≤ tolerance |
| `Runs(string imagePath, bool vertical, int index, int from, int to, int tolerance = 30, int minLength = 3)` | dải màu liền dọc cột (hay hàng) `index`: `a-b r,g,b`; lệch tổng ba kênh so với pixel đầu dải quá tolerance là dải mới. Ruột gradient vỡ thành nhiều dải: tách lớp chữ art dùng `Layers` |
| `Layers(string imagePath, bool vertical, int index, int from, int to, int edge = 12, int blend = 1)` | lớp của chữ art, nút có viền và bóng dọc đường cắt: `a-b (dày) r,g,b`, gradient ghi `đầu→cuối`. Ranh lớp là hai pixel kề lệch tổng ba kênh quá `edge`, nên ruột gradient là một lớp; dải không quá `blend` px (khử răng cưa) bỏ, `blend` 0 giữ nét 1 px thật; hai lớp kề cùng màu (nhiễu cắt đôi) gộp; màu đo ở lõi dải, bỏ một pixel mỗi mép. Đường cắt qua nét dày từ nền vào ruột, kéo tiếp sang phía bóng |
| `LayerDiff(string demoPath, string capturePath, bool vertical, int index, int from, int to, int colourTolerance = 12, int thicknessTolerance = 1, int edge = 12, int blend = 1)` | nghiệm thu chữ art: `Layers` trên demo và ảnh chụp (đưa về cỡ demo), cùng đường cắt. Dòng đầu `khớp n lớp` · `lệch k/n lớp` · `lệch: demo n lớp, chụp m lớp` (thiếu bóng, thiếu viền); mỗi lớp `demo \| chụp \| Δmàu Δdày`, Δmàu là kênh lệch nhất, Δdày là px chụp trừ demo, vượt ngưỡng đánh `✗`. Khác số lớp thì ghép theo thứ tự: lớp giữa bị thiếu làm lệch mọi dòng sau, đọc cả hai cột |
| `InnerRegion(string imagePath, int tolerance = 24, int seedX = -1, int seedY = -1)` | lòng art, vùng chữ được phép nằm: `x0,y0 x1,y1 (w x h)`. Từ seed (mặc định tâm ảnh) đi bốn phía tới chỗ hai pixel kề lệch quá tolerance (tổng RGBA), nên lòng gradient vẫn liền một vùng, viền, gờ sáng, mép trong suốt cắt. Đo trên hàng và cột qua seed: góc bo nằm ngoài, chữ cao gần bằng lòng thì đo lại với `seedY` ở mép chữ. Lòng có icon thì đặt seed vào phần dành cho chữ. Số là px của art; Image đổi cỡ hay `pixelsPerUnitMultiplier` khác 1 thì quy đổi |
| `TemplateMatch(string artPath, string imagePath, RectInt region, float minScale, float maxScale, float step = 0.02f)` | chỗ và tỉ lệ đặt art (PNG có alpha) khớp nhất: `x,y w x h scale s rmse e`, x, y góc trên trái, `s` = w / bề rộng art; so pixel art alpha ≥ 128. Dò thô ở ảnh thu nhỏ (tới 8 lần, art thu còn ≥ 8 px) với bước `step`, rồi dò tinh quanh điểm thô, mỗi bề rộng nguyên trong ±step một lần. Vùng 700×600 với art ~300 px mất ~3 s. rmse cao mà vị trí đúng thường là chữ, số vẽ đè trên art trong demo |
| `ContactSheet(string folder, string outPath, int cell = 256, int columns = 6)` | ghép mọi PNG theo tên thành lưới (ô giữ tỉ lệ, nền xám); trả `i: tên WxH` theo thứ tự ô |
| `Diff(string demoPath, string capturePath, params RectInt[] exclude)` | ảnh chụp đưa về cỡ demo; mỗi pixel ngoài `exclude` lấy kênh RGB lệch nhất (0–255): `mean m p95 p max x at x,y (n px)`; không còn pixel là `none`. Số lệch còn lại để báo sau khi dựng |
| `Diff(string demoPath, RectInt demoRegion, string capturePath, Vector2Int captureOrigin, params RectInt[] exclude)` | như trên trên một khối, so 1:1 không đổi cỡ: khối nằm chỗ khác nhau trên hai ảnh (ảnh `Variants` có lề 4 px, bố cục đã dời). `exclude` và `at` tính trong khối, 0,0 là góc trên trái khối. Vùng ra ngoài ảnh thì ném |
| `FitRadialGlow(string demoPath, params RectInt[] exclude)` | dò thông số shader `Horcrux/ui_radial_glow` (`Shader/ui_radial_glow.shader`) từ demo mà rect nền phủ kín: trả `RadialGlowFit`. Fit trong không gian màu project (Linear thì linear, đúng chỗ shader nội suy): lưới thô trên ~1500 mẫu, dò mẫu trên ~40 000; màu tâm, mép giải đóng bằng hồi quy theo trọng số. Demo 363×783 mất ~13 s. Ngoài `exclude` còn dưới 16 pixel thì ném |
| `FitCoverGlow(string backgroundPath, params RectInt[] exclude)` | như trên, nhưng ảnh vào là nền mà game phóng phủ kín màn: dò thêm lõi phẳng `_Core`, luôn bật `_Smooth` (dải bắt đầu đột ngột để lại vòng mờ quanh lõi mà số lệch không bắt được), đặt `_CoverAspect` bằng tỉ lệ ảnh để vầng sáng co cùng ảnh ở mọi tỉ lệ màn. Rect dùng material phải phủ trọn màn, không nằm trong vùng an toàn. Dò mẫu trên ~2500 mẫu; ảnh 1080×2340 mất ~12 s |
| `Cover(string imagePath, int width, int height, string outPath)` | ảnh nền như người chơi thấy trên màn `width`×`height` khi game phóng phủ kín: giữ tỉ lệ, canh giữa, cắt phần thừa. Dùng làm demo cho `Diff`, `SideBySide` ở từng cỡ màn |
| `RadialGlowFit` | `Center` (uv gốc dưới trái), `Radius` (× chiều cao rect), `Falloff`, `CenterColor`, `EdgeColor` (màu Inspector), `FittedInLinear`, `ModelDiff` (bản render mô phỏng so với demo, định dạng `Diff`). `Core` (lõi phẳng, × chiều cao rect), `Smooth` (làm trơn dải chuyển), `CoverAspect` (co theo ảnh nền phủ kín màn) chỉ `FitCoverGlow` dò, `FitRadialGlow` để 0. `ApplyTo(Material)` ghi mọi ô, kể cả ô bằng 0, rồi lưu asset; material không dùng `ui_radial_glow` thì ném. `ToString()` in một dòng theo tên ô |
| `FitOverlayAlpha(Color32 overlay, Color32[] backgrounds, Color32[] observed)` | alpha cho lớp phủ màu `overlay` để, trộn trong không gian màu project lên `backgrounds[i]`, ra `observed[i]` đo trên demo; bình phương tối thiểu trên ba kênh của mọi mẫu. Số mẫu khác nhau hay 0, hoặc overlay trùng mọi background thì ném. Trả `OverlayAlphaFit` |
| `OverlayAlphaFit` | `Alpha` (cho project), `GammaAlpha` (trộn sRGB như tool thiết kế; khớp số hoạ sĩ đặt thì phép đo đúng), `FittedInLinear`, `MaxError` (kênh lệch nhất, 0–255: overlay khác sắc demo thì alpha không bù được, số này lớn) |
| `FitOverlay(string artPath, Color32 designerColor, float designerAlpha)` | màu **và** alpha cho lớp phủ lên art để project ra đúng phép trộn sRGB hoạ sĩ ghi (màu + %). Mẫu: mọi pixel đặc (alpha 255) của art; đích: trộn sRGB làm tròn lên từng pixel. Alpha dò lưới 0.01 rồi 0.001 trên tối đa 20 000 mẫu, chọn theo p99 lệch nhìn thấy; màu giải đóng mỗi alpha. Gamma ra lại số hoạ sĩ. Art gần một màu (độ sáng chênh < 8) thì ném: alpha không xác định, dùng `FitOverlayAlpha`. Trả `OverlayFit` |
| `OverlayFit` | `Color` (màu Inspector), `Alpha`, `ImageColor` (hai thứ gộp, gán thẳng vào Image), `FittedInLinear`, `Error` của bản fit và `AsIsError` khi đặt nguyên số hoạ sĩ, cùng dạng `mean m p99 p max x (n px)` theo kênh lệch nhất 0–255 |

`FitOverlayAlpha` hay `FitOverlay`: màu phủ đã chốt (đo được, hoạ sĩ không cho phép đổi) thì `FitOverlayAlpha`; chỉ có màu + %
của hoạ sĩ và lớp phủ đè lên art nhiều tông thì `FitOverlay` — trong Linear, một mình alpha không đưa được mọi tông về cùng lúc.

**Hai màn liền nhau, một màn vẽ nền bằng ảnh, màn kia bằng shader** (màn khởi động không nạp ảnh nặng): khớp hình ở một cỡ chưa đủ,
hai nền phải co cùng luật thì chuyển màn mới không nhảy hình. `FitCoverGlow` trên ảnh nền → `ApplyTo` → chụp màn shader bằng
`UICapture.Canvas` ở vài cỡ, có điện thoại cao, điện thoại ngắn, tablet → ở mỗi cỡ `Cover` ảnh nền ra đúng cỡ đó rồi `Diff`,
`SideBySide` với ảnh chụp. `ModelDiff` đã cao thì chỉnh số không cứu được, shader thiếu hình dạng của ảnh: xem `SideBySide` để biết
thiếu gì trước khi sửa shader; ô mới của shader mặc định giữ hình cũ, vì material khác đang dùng.

`exclude` của `Diff`, `FitRadialGlow`, `FitCoverGlow` gồm mọi thứ không phải nền: logo, chữ, cả **khung viền ảnh demo** — demo xuất từ tool thiết kế
có thể kèm viền xám dày khác nhau mỗi cạnh; đo bằng `Runs` ở mép trước khi tin số `max`. `GlowShape.Weight` là bản C# của frag
trong shader: sửa shader thì sửa theo; test của hai hàm fit dùng oracle viết riêng để bắt `Weight` lệch.

### `Layers` trong Python — `Tools~/layers.py`

Cho công cụ Python đọc lớp chữ art trên ảnh mà không mở Unity (đo hàng loạt ảnh, chạy trong pipeline ngoài Editor). Cùng thước,
cùng dạng dòng với `DemoCompare.Layers`; sửa một bản thì sửa bản kia cùng lần, selftest chép nguyên đáp án của
`DemoCompareLayersTests` để bắt hai bản trôi khỏi nhau.

| Gọi | Trả |
|---|---|
| `python -X utf8 -P Editor/UIReskin/Tools~/layers.py split <ảnh> --cut col\|row --index N [--from a --to b] [--edge 12 --blend 1]` | các dòng của `Layers(ảnh, cut == col, N, a, b, edge, blend)`, vị trí tính trong ảnh |
| `split_layers(line, edge=12, blend=1)` sau `sys.path.insert(0, <gốc Horcrux>/Editor/UIReskin/Tools~)` | list `Layer` (`start`, `end`, `first`, `last`, `mean`, `length`, `gradient`, `describe(offset)`) trên dãy pixel RGB bất kỳ: list tuple, mảng numpy N×3; vị trí tính từ đầu dãy |
| `step(a, b)`, `channel_delta(a, b)`, `FLAT_SPAN`, `EDGE`, `BLEND` | thước tổng lệch ba kênh, kênh lệch nhất, ngưỡng gradient và mặc định, như bản C# |
| `layers.py selftest` | các ca của test C# (khử răng cưa, gradient, nhiễu, `blend` 0), `--from`/`--to`, cắt theo hàng |

Ảnh nạp bằng OpenCV, bỏ alpha như `Texture2D.LoadImage` rồi đọc `Color32`; gốc trên trái. Người gọi cần nền trong suốt thành một
lớp (nhân alpha trước) thì tự nạp ảnh rồi gọi `split_layers` trên dãy của mình. Phụ thuộc `opencv-python-headless`, `numpy` (cài
như `docs/Editor/VideoDemo.md` › Cài đặt); `split_layers` một mình không cần thư viện nào. Chạy bằng `-P`, không `-I`, cùng lý do
ở VideoDemo. Phép kiểm đỏ được: Horcrux `MutateCheck` trên bản chép của file, mỗi bước (bỏ dải pha, gộp lớp, thước giữa hai pixel
kề, lõi bỏ mép, ngưỡng gradient, cộng `from`, đổi BGR sang RGB) bỏ đi thì selftest đỏ.

## Ví dụ eval

Eval của MCP: viết đủ namespace, `UnityEngine.Object` thay `Object`; type `internal` không gọi được.

```csharp
var art = "Assets/MyGame/Arts/UI/Popup/";
Horcrux.Editor.UIReskin.PrefabEdit.CreateVariant("Assets/MyGame/Popups/Parts/popup_btn.prefab",
    "Assets/MyGame/Popups/Parts/popup_btn_red.prefab", root =>
    {
        root.GetComponent<UnityEngine.UI.Image>().sprite = Horcrux.Editor.UIReskin.SpriteSlicing.LargestSlice(art + "btn_red.png");
    });
return Horcrux.Editor.UIReskin.PrefabAudit.Report("Assets/MyGame/Popups");
```

## Kiểm thử

`Tests/EditMode/DemoCompareLayersTests.cs`: `Layers` bỏ pixel khử răng cưa, giữ ruột gradient một lớp, gộp lớp bị nhiễu cắt;
`LayerDiff` bắt thiếu bóng và viền mỏng hơn. `Tests/EditMode/UIReskinTests.cs`: `BBox`, `Runs` theo gốc trên trái; `TemplateMatch` tìm đúng chỗ art đặt sẵn; `SideBySide` ghép
đúng cỡ; `Diff` chỉ đếm pixel ngoài `exclude`; `FitRadialGlow` lấy lại tâm, bán kính, falloff, hai màu (±1 trên 255) của vầng sáng
render bằng oracle riêng, có khối logo che giữa; `FitCoverGlow` lấy lại cả lõi phẳng, `ApplyTo` ghi đủ ba ô `_Core`, `_Smooth`, `_CoverAspect`;
`Cover` giữ tỉ lệ và canh giữa ở màn hẹp hơn, rộng hơn ảnh; `PruneNoise` gỡ vị trí do LayoutGroup ghi và giữ cỡ cố ý, chạy thử không đổi file; `SetBorder` trả giá trị cũ và ghi;
sprite asset TMP mang face info, metric, version; `CopyLogic` nối reference sang object mới; `World` đặt sprite pivot lệch giữa khung ở
đúng px/unit, `pose` chạy mỗi ảnh, object nguồn không đổi; `FitOverlayAlpha` lấy lại alpha trộn bằng `Color.linear` (oracle riêng),
alpha sRGB thấp hơn alpha Linear; `FitOverlay` trên art nhiều tông: Gamma ra lại 0.3, Linear cần alpha cao hơn và lệch p99 dưới một
phần tư lúc để nguyên số, art một màu và alpha 0 thì ném; `Diff`, `SideBySide` theo khối tìm đúng pixel lệch trong khối ở hai gốc khác
nhau, `exclude` tính trong khối, vùng ra ngoài ảnh thì ném, phóng không nội suy; `SpriteSilhouette.Create` ra RGB trắng đúng alpha,
chép PPU, border, override Android, gọi lại sau khi art đổi giữ GUID, nguồn đặc thì ném. Asset tạm ở
`Assets/HorcruxUIReskinTestTemp`, xoá sau mỗi test. `Tests/EditMode/TextFitAuditTests.cs`: `InnerRegion` ra đúng lòng gradient
trong viền (so với seed thay vì pixel kề thì lòng bị cắt), seed trên viền ra dải viền, seed ngoài ảnh thì ném; `TextFit` chỉ đánh
dấu chữ autosize phủ rect Image và chữ script giữ mà cỡ cố định, chữ autosize thụt vào và nhãn tĩnh không cờ; `FitTexts` co từ rộng hơn khung
mà không ngắt giữa từ, tách ở U+00AD, báo tràn và ký tự thiếu font, không báo tràn oan ở chữ cỡ world, không lưu prefab; `FitProblems` so với câu gốc chứ không với cỡ author; `TextFrameDiff.CompareFrames` tách chuỗi chỉ giảm phần trăm khỏi chuỗi nhỏ đi thật, prefab lưu ở scale 0 đo như scale 1; `RemovableBreaks` bỏ qua chuỗi vẫn ngắt y như cũ và chuỗi font thiếu chữ. Máy không có `arial.ttf` thì ca `FitTexts` bị bỏ qua. `Tests/EditMode/HiddenArtTests.cs`: `List` gom theo object tắt ngoài cùng;
`Clear` chạy thử không đổi, gỡ thật chỉ thành override của variant, từ chối gốc đang bật; art đã gỡ trên variant không còn trong
`AtlasAudit.Usage`.

Kiểm bằng chạy thật trên một dự án: `Report` 16 prefab popup; `ListOverrides` khớp override thấy trong Inspector; `Canvas` chụp
1080×2340 và 1536×2048; `FitOverlayAlpha` trên nền tối của một thanh world (art đen alpha 118, demo trên nền xanh): `GammaAlpha`
0.452 khớp 0.463 hoạ sĩ đặt, project Linear cần 0.722, `MaxError` 4; `TemplateMatch` tìm art tim trong demo khớp khung bao màu đỏ đo bằng `BBox`. `FitRadialGlow` trên demo
màn loading 363×783 (loại logo, chữ, khung viền): bản mô phỏng lệch mean 0.46, p95 1; material ghi số đó trên canvas Overlay, chụp
trong Play ở 1080×2340, `Diff` với demo mean 0.51, p95 1 — max 14 ở bóng logo sát vùng loại trừ, có ở cả hai. `HiddenArt.Clear` gỡ 280
reference art trên skin cũ của PopupShop, Pause, Setting, RefillLive: các popup thôi nạp hai atlas cũ (một trang 1024×2048 của
shop) và một texture lẻ; chụp trong Play không đổi hình, không lỗi mới. `FitOverlay` trên khung nút 182×188 (24 869 pixel đặc) với
màu + % hoạ sĩ `#001545` 30% trong project Linear: `#001350` alpha 0.448, lệch p99 2.79, max 3.72; để nguyên số hoạ sĩ lệch p99 14.9 —
cùng kết quả bản fit viết tay trước đó; đặt số fit lên Image, chụp trong Play, lòng khung lệch demo ≤ 2. `SpriteSilhouette.Create`
sinh lại bản trắng của khung đó: pixel trùng bản đã commit, file và `.meta` không đổi, tự vào atlas của khung. `Diff` theo khối giữa
nút khoá trên demo (477, 2063) và trong ảnh Play (479, 2026): mean 5.54, p95 23, max ở mép ổ khoá lệch 1 px; `SideBySide` theo khối
phóng 2 lần thay bốn script ghép ảnh viết tay. `TextFrameDiff.Report` với một commit nới một nhãn: ra đúng nhãn đó, đủ khung và cỡ chữ; với mốc
40 prefab đổi, có prefab lồng: 38 prefab trong 6–11 s, thư mục tạm không còn. `RemovableBreaks` ra đủ 109 chỗ bỏ ngắt mà lượt đo tay trước đó đã chọn. Phần lấy
bản cũ từ git không có test tự động. `FitCoverGlow` trên ảnh nền gameplay 1080×2340: vẽ bằng chính shader ngoài Play rồi `Diff` với `Cover`, mean 2.06,
1.96, 1.96, 1.82 ở 1080×2340, 1080×2160, 1080×2520, 1536×2048 (p95 4–5, max 9), ngang bản dò tay bằng Python nó thay (mean 1.79–2.15,
p95 5–6, max 11). Không lõi phẳng, không làm trơn thì chỉnh số tốt nhất vẫn lệch mean 5.0, max 17.

## Mở rộng sau

- `LayerDiff` trong `layers.py`, khi có công cụ Python cần so demo với ảnh chụp lớp theo lớp; hôm nay chỉ có người gọi `split_layers`.

- `FitRadialGlow` nhận vùng của rect nền trên demo, khi có nền không phủ kín demo (panel, popup). Bản hiện tại coi cả ảnh là rect.
- Fit cho shader gradient khác (`vertical_screen_gradient`) theo cùng khuôn `GlowShape` + hồi quy màu, khi có màn dựng bằng nó.

- `FitOverlay` nhận màu đo trên demo (art và demo căn theo `TemplateMatch`) thay cho màu + % hoạ sĩ, khi có demo mà hoạ sĩ không ghi số.
- `SpriteSilhouette.Create` cho art nhiều mảnh (chép bảng mảnh qua sprite data provider), khi có khung cần phủ nằm trong sheet.

- `PruneNoise` nhận thêm driver của dự án (fitter tự viết khai `DrivenRectTransformTracker`), khi override do chúng ghi xuất hiện.
