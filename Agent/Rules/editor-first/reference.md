# editor-first — tra cứu

## Wiring

> **Nền tảng** — dữ liệu serialize sửa không cần compile, ai trong team cũng chỉnh được, thiếu thì lộ ô trống thay vì nổ
> giữa gameplay, giá trị thật đọc được bằng mắt trên đối tượng.

**Sổ tay** — reference kéo vào ô · component add sẵn trên prefab · số tinh chỉnh phơi Inspector · preset là
`ScriptableObject` · wire sẵn trong prefab rồi `Instantiate` · `RectTransform` của chính object cũng là một ô thay cho cast.

- **Cặp đăng ký–huỷ:** tín hiệu phát ngay sau khi bật cây thì `Awake` đã chạy còn `Start` chưa, nên cặp là
  `Awake`/`OnDestroy`; view tự ẩn bằng tắt chính nó thì cặp bật/tắt gỡ nó khỏi chủ ngay lần ẩn đầu.
- Asset giữ phần code không chạm — ví dụ màu, khi code ghi độ đậm.

> **Nền tảng** — lúc thoát app, `OnApplicationQuit` của mọi object chạy trước `OnDestroy`: service tự quản đời (singleton
> bên thứ ba) có thể đã trả `null` khi vế huỷ chạy. Vế huỷ của object sống suốt phiên kiểm `null` trước khi gỡ. Cờ "đang
> thoát" có sẵn: `Application.exitCancellationToken` huỷ trước cả `Application.quitting`, lúc mọi object còn sống (đo khi dừng Play trong Editor) — không
> cần tự bật cờ ở `OnApplicationQuit`.

## Sửa asset qua công cụ

- **Lệnh lưu kéo theo mọi asset đang bẩn**, cả `EditorSceneManager.SaveScene(scene)` (đo 6000.0). `SaveAssetIfDirty` không ghi `PlayerSettings` (đo 2026-12): soát
  asset bẩn rồi `SaveAssets()`.
- **Ghi hàng loạt field vào asset** (chuyển dữ liệu khi dời field, điền field mới): eval
  `Horcrux.Editor.Utilities.AssetEdit.EditAll("t:<Type>", new[] { "<thư mục>" }, so => { …; return "<ghi chú>"; })` —
  lưu đúng asset đổi, ném khi asset khớp đang bẩn, edit chỉ gán giá trị đích thì chạy lại báo "không đổi". Thêm luật kiểm
  bắt buộc cho asset nội dung thì ghi dữ liệu vào mọi asset cùng bước, trước lượt verify (test quét asset thật đỏ tới lúc
  đó); fixture test dựng asset điền đủ mặc định ở một helper để test cũ không đỏ theo.
- **Sửa asset bằng text (shader, YAML) thì import lại file đó trước khi đọc qua API:** Editor chưa thấy file đổi thì trả bản
  cũ, không báo gì. Với scene đang mở khi sửa trên đĩa (nhất là trong lúc Play): thoát Play phục hồi snapshot bộ nhớ cũ chứ
  không tự nạp đĩa — gọi `EditorSceneManager.OpenScene(path, OpenSceneMode.Single)` để nạp lại. Component `HideInInspector`
  (như `*Initializer` của InitArgs) cũng ẩn ở chế độ Debug Inspector — kiểm bằng `PrefabDump.Dump` hoặc Normal Inspector.
- **Diff scene, prefab đọc bằng `--diff-algorithm=histogram`:** diff mặc định ghép nhầm các khối YAML na ná nhau, báo xoá
  cả dòng không đổi.
- **File mới do package tự sinh khi Editor chạm** (setting trong `Resources`) là cấu hình của build, không phải rác: thiếu
  nó build chạy mặc định trong code, khác Editor — so hai giá trị rồi hỏi commit.
- **`SaveAsPrefabAsset` ghi lại cả field chưa serialize và override thừa** trên prefab lồng nhau: gỡ một component thì sửa
  YAML từ bản đã commit (dòng `- component:` và khối `--- !u!114 &id`), diff chỉ còn đúng khối đó.
- **Bẫy ghi im lặng của API Editor:** `SaveAsPrefabAsset` đặt tên root theo tên file — đổi tên root là đổi tên file ·
  `uniqueID` sorting layer là `uint` mà YAML renderer ghi có dấu: gán qua `uintValue` (`intValue` âm thành 0), so hai phía
  quy về một kiểu · đổi kiểu field `[SerializeField]` tham chiếu lúc prefab dùng nó đang mở thì recompile nạp ref ra null
  và lần lưu kế ghi null xuống đĩa: đóng prefab trước, đổi xong kiểm ref trên đĩa.
- **Xoá asset thì hỏi "ai trỏ tới" bằng index có sẵn**, không viết vòng grep GUID: eval
  `Horcrux.Editor.Common.AssetReferenceIndex.GetReferencers(guid)` cho mỗi GUID trong thư mục (bỏ chỗ trỏ từ chính thư mục đó;
  index lệch sau thao tác ngoài Unity thì `Rebuild()` trước). Index chỉ thấy hard dependency: `AssetReference` soát thêm bằng
  `docs/Editor/UsageFinder.md` tab Addressable, tên hay đường dẫn nạp bằng chuỗi (`Resources.Load`, address) grep trong code.
  Xoá qua Editor (`AssetDatabase.DeleteAsset`) để `.meta`, cả `.meta` của thư mục, đi cùng.
- **Lệnh dựng lỗi giữa chừng mà asset chưa lưu** thì mở lại để bỏ phần dở rồi dựng từ đầu, không vá tiếp trên trạng thái
  không ai biết.
- **Sửa text YAML khi developer cũng đang làm:** kiểm asset có đang mở, đang bẩn trong Editor (Editor lưu sau sẽ đè); neo
  theo nội dung, không theo số dòng. Prefab mở trong Prefab Mode bật Auto Save ghi bản trong bộ nhớ đè file ở lần
  recompile, import hay lưu kế, kể cả khi prefab sạch trong git: kiểm `PrefabStageUtility.GetCurrentPrefabStage()` bằng
  eval trước khi sửa, đang mở thì hỏi developer đóng; developer commit xong thì soát phần mình bằng `git show <commit>:<path>`.

## Trùng GUID, script trong assembly Editor

> **Nền tảng** — hai asset trùng GUID (thư mục chép kèm `.meta` ngoài Editor) thì Unity giữ GUID cho bản nhập trước, cấp
> GUID mới cho bản sau và ghi lại `.meta` của nó. `.meta` đổi trong `git status` là Unity tự vá; khôi phục là tạo trùng lần
> nữa. Reference cũ vẫn trỏ bản gốc, nên thứ chép theo (atlas, ô trong asset cấu hình, entry Addressables) vẫn trỏ thư mục
> gốc: trỏ lại chúng vào bản chép là việc phải làm, rồi soát `AssetReference` gãy
> (`docs/Editor/AddressableReferenceAudit.md`).

> **Nền tảng** — Unity không gắn `MonoBehaviour` khai trong assembly Editor: test EditMode gọi `AddComponent` với nó biên
> dịch xanh rồi đỏ. Component giả cho test đặt trong assembly runtime có `defineConstraints: UNITY_INCLUDE_TESTS`, mỗi
> class một file đặt theo tên class để prefab lưu được tham chiếu script.

> **Nền tảng** — bỏ `*Initializer.cs.meta` của InitArgs vào `.gitignore` (né diff `executionOrder`) thì Unity sinh GUID mới, đứt
> ref và gỡ component lúc lưu scene. Dấu hiệu: `IInitializable` nổ `NullReferenceException` ở field tiêm, `Init()` không chạy dù
> component chính còn; `git diff` scene mất component `*Initializer` (`HideFlags: 2`). Không ignore `.cs.meta`; khôi phục GUID
> cũ từ git rồi nạp lại scene (đo 2026-12).

> **Nền tảng** — `executionOrder` của `*Initializer.cs.meta` tự đổi (InitArgs 1.5.5, đo 2026-12): mỗi lần import một
> Initializer, gói đánh số lại cả chuỗi theo class đứng cạnh, nên thêm class hay thêm phụ thuộc là số class khác dời theo. Gói
> chừa class có `[DefaultExecutionOrder(n)]`: ghi `n` bằng đúng số đang có trong `.meta` và **giữ** số đó. Đưa `.meta` về 0 thì
> class chưa gắn đứng cạnh bị kéo lên sát 0, chạy sau cả thứ cần nó. Initializer mới thì gắn luôn, số nhỏ hơn mọi class nhận
> client của nó. Kiểm: gọi `UpdateExecutionOrderOfAllInitializers` hai lần, số phải đứng yên.

## Eval và Play qua công cụ

> **Nền tảng** — `script_eval` của MCP, `script eval --code | --file` của CLI biên dịch bằng Roslyn ở assembly riêng (đo
> 2026-12, `com.unity.pipeline` 1.0.1): `using` đặt đầu script, `await` thẳng, hàm cục bộ, `out
> var`, pattern matching, tuple dùng được. `auto-import` chỉ thêm `using` cho tên type không tìm thấy, không thêm cho hàm mở
> rộng: `Query<T>()` cần `using UnityEngine.UIElements;`, thiếu thì CS1061. Type `internal` của dự án báo CS0122 kể cả bật
> `internals` (cờ đó chỉ mở module của Unity). `Object` mơ hồ giữa `System` và `UnityEngine` — luôn viết
> `UnityEngine.Object`. Component vắng trả object giả-null: `?.`, `??` bỏ qua phép so null của Unity, dùng
> `TryGetComponent` hoặc `x != null`. Bản trước 1.0 (xem `Packages/manifest.json`; MCP,
> `eval_file` như nhau) không nhận `using` ở đầu (`Identifier expected`), `await` thẳng: viết đủ namespace, LINQ qua `System.Linq.Enumerable`, chờ bằng hàm cục bộ `async UniTaskVoid` hoặc lượt eval sau.

> **Nền tảng** — Editor mất focus thì frame Play đứng: bật `Application.runInBackground` trong Play (`PlayFrom` của Probe
> tự bật). Scene đang mở có thay đổi chưa lưu thì vào Play hay chạy test bật hộp thoại hỏi lưu: Editor đứng, CLI chỉ thấy
> timeout.

> **Nền tảng** — lệnh tới Editor qua pipeline (MCP, CLI) xếp một hàng: lệnh chờ quá 60 s sau lệnh khác (verify, Play, eval
> dài, session khác dùng chung Editor) trả 504 *"did not start … waiting for another command to finish"* và **không chạy** —
> gửi lại không trùng tác dụng (đo 2026-12). Eval gửi ngay sau recompile thì rớt (`Connection reset`, `No Pipeline
> instance found`), MCP có lúc rút hết tool của Editor: `script_recompile` báo `completed` trước khi domain reload xong. Chờ
> `unity status` ra `ready` rồi gửi lại, đừng kết luận Editor đã tắt.

**Sổ tay** — gặp 504 thì tìm ai giữ hàng (lệnh nền của chính mình, `editor status` có `compiling`, `git status` có session
khác đang sửa) rồi chờ; câu hỏi YAML trả lời được thì đọc tĩnh, không chờ — đường dẫn Hierarchy: `docs/Editor/PrefabYaml.md`
› `path`. Lượt Play kẹt giữa chừng làm PlayerPrefs hỏng thì chạy lệnh trả tay `playrun.sh` in ra.

## Khuôn eval

**Sổ tay** —

- **Type `internal` của dự án:** `System.Type.GetType("Ns.Type, TênAssembly")` rồi `AddComponent(type)`; field
  `[SerializeField]` gán qua `SerializedObject.FindProperty(...)`.
- **Nối ô trong scene (ngoài Play):** `Horcrux.Editor.Utilities.SceneEdit` — `Edit(path, scene => …)` mở additive nếu chưa mở,
  lưu, đóng, ném khi scene đang mở có thay đổi chưa lưu (xem là gì: `SaveScene(scene, "Temp/x.unity", true)` rồi
  `git diff --no-index`). `Find(scene, "Root/Con")` nhận đường dẫn `prefab_yaml.py path` in; soát bằng `SceneEdit.Read` (scene
  chưa mở thì đọc bản trên đĩa) ở lượt eval sau, rồi `git diff` chỉ còn khối vừa thêm. Eval tự lưu sau `Undo.RecordObject` thì
  `Undo.FlushUndoRecordObjects()` trước, không thì khung sau scene lại bẩn.
- **Sửa prefab** qua helper Horcrux (`docs/Editor/UIReskin.md` › `PrefabEdit`); tự mở thì `UnloadPrefabContents` huỷ cây vừa sửa
  — giá trị cần trả dựng thành chuỗi trước khi dỡ; lỗi ở dòng `return` sau khi đã lưu thì soát file trên đĩa trước khi chạy lại.
- **Sau lượt Play qua công cụ có ghi vào `ScriptableObject`** nạp bằng `Resources.Load`: gọi `Resources.UnloadAsset` rồi
  `AssetDatabase.ImportAsset(path, ForceUpdate)` trước test EditMode, không thì test đọc bản bẩn trong bộ nhớ.
- **Script dài** viết file `.cs` để sửa rồi chạy lại; gọi từ Git Bash thì `MSYS_NO_PATHCONV=1` và đường dẫn Windows từ
  `cygpath -w` (MSYS đổi đối số trông như đường dẫn POSIX).

## Gói asset từ ngoài

Nhập cả gói là đè bản đang chạy bằng bản lệch. Gói của hoạ sĩ, của store hay đóng kèm runtime, plugin và mẫu mà dự án đã có bản khác; nhập đè không lỗi nào báo. Đọc phụ
thuộc từ prefab, scene đích trước, so phần còn lại với file dự án đang có, rồi mới tick. Tool:
`docs/Editor/UnityPackageAudit.md` (soát gói) · `docs/Editor/PrefabYaml.md` (chép giá trị, giữ fileID) ·
`docs/Editor/SpineJson.md` (tóm anim, event của skeleton hoạ sĩ giao) · `docs/Editor/ParticleCanvasMaterials.md` (material hạt
của gói cho canvas, khi dự án dùng UIParticle).

**Prefab hoạ sĩ xuất lại có thể đổi hết fileID nội bộ dù giữ guid** (đã đo: gói hiệu ứng giao lần hai, 0/12 fileID trùng bản
đang dùng). Prefab dự án lồng nó giữ override (Loop, Play On Awake) và ô `[SerializeField]` trỏ object con theo fileID nguồn:
import đè thì override rơi, ô thành null, không lỗi nào báo; `UnityPackageAudit` báo `GÃY` kèm file bị gãy. Bản mới chỉ đổi
giá trị thì chép vào prefab đang có, giữ fileID (`docs/Editor/PrefabYaml.md` › `copy`); đổi cấu trúc thì import rồi gán lại
override, ô tham chiếu và soát bằng mở prefab lồng nó.

## Màn splash

> **Nền tảng** — splash của Unity (đo 2026-12 trên player Windows, Unity 6000.0, màn dọc, ảnh logo vuông): logo vẽ theo rect
> của sprite, rộng khoảng 80% bề ngang màn ở mọi tỉ lệ đã đo; Pixels Per Unit không đổi cỡ, không có ô chỉnh cỡ. Lề trong
> suốt của ảnh vì vậy quyết định cỡ thấy được: muốn logo rộng p% màn thì cạnh ảnh = bề rộng logo × 80 / p. `Overlay Opacity`
> mặc định 1 phủ tối cả nền màu trơn (Light on Dark: mỗi kênh còn khoảng 90%), đặt 0 mới ra đúng mã màu. Bản không Pro vẫn
> tắt được `Show Unity Logo`.

> **Nền tảng** — Android khởi động qua hai chặng (đo 2026-12 trên máy Android 16, Unity 6000.0). ① Màn hệ thống của Android
> 12+: chỉ có `Background Color`, icon trong suốt, kể cả khi đặt `Background Image` hay ảnh tĩnh; khoảng 0,9 giây. ② Unity nạp
> tới scene đầu, khoảng 2 giây: tắt `Show Splash Screen` thì giữ nguyên màu nền, không khung đen; bật thì lộ nền đen lúc mới mở
> (developer thấy trên máy, chưa rõ cơ chế).

> **Nền tảng** — `Static Splash Image` (chỉ Android; đọc resource sinh ra, chưa quay trên máy): tắt `Show Splash Screen` ảnh
> vẫn vào gói. Hiện trong lúc nạp nên dài ngắn theo máy, `Logo Duration` không áp. `Scale to fit` đưa trọn ảnh vừa bề ngang màn
> dọc: logo rộng p% ảnh thì rộng p% màn, không nhân 80% như splash của Unity.

> **Nền tảng** — iOS `Launch Screen` (đọc tài liệu) là bộ ô riêng, để `Default` là hình xanh đen của Unity; kiểu `Image and
> background (relative size)` tính `Fill percentage` theo cạnh ngắn của màn: 100 bằng cỡ ảnh tĩnh `Scale to fit`, khoảng 80 bằng
> cỡ logo splash của Unity.

**Sổ tay** —

- **Chọn cách trên Android:** cần liền màu từ lúc chạm icon → ảnh tĩnh, tắt `Show Splash Screen`; cần logo hiện đủ số giây cố
  định → splash của Unity, quay máy thật xem chỗ nối trước khi chốt.
- **Trước khi đặt:** đo màu thật của ảnh nền so với mã màu được giao, lệch thì hỏi dùng bên nào; hỏi có demo không. Không
  có demo thì bàn giao kèm số *logo rộng bao nhiêu % màn* — đúng màu, đúng tâm vẫn có thể sai cỡ.
- **Ảnh dư lề:** cắt vuông quanh tâm, cạnh chia hết cho 4 (không thì Android để RGBA32). Quầng sáng bị cắt ngang lộ mép vuông:
  nhân alpha với smoothstep ở dải sát mép, dải không chạm phần đặc của logo. Chuẩn hơn là hoạ sĩ xuất lại.
- **Nhìn hình thật:** `SplashScreen.Draw()` vào RenderTexture trong Editor batchmode ra khung đen. Dựng dự án tạm ngoài repo, một
  scene trống, build player Windows; script chờ `SplashScreen.isFinished`, gọi `SplashScreen.Begin()`, mỗi `WaitForEndOfFrame`
  gọi `Draw()` rồi `ReadPixels`. Chạy với `-screen-width`, `-screen-height` đúng cỡ demo, đo bề ngang logo và màu góc trên cả
  hai ảnh. Máy thật vẫn là bước nghiệm thu cuối.

## Import/export và UX của tool

- **Export clone dữ liệu gốc rồi ghi đè đúng khoá tool sở hữu;** dữ liệu gốc đi theo đối tượng, không tra lại theo toạ độ hay vị trí
  mảng; Import và Export nằm chung một file.
- **Vai trò của vùng:** ghi dữ liệu / đổi cách xem / dùng mọi lúc.
- **Không giấu thứ có thật:** điều kiện vẽ là *"có dữ liệu"*, tra thiếu tài nguyên thì vẽ dạng lỗi kèm id; field chỉ-đọc vẫn hiện, khác
  kiểu field sửa được.

> **Nền tảng** — ghi nhiều asset rồi `AssetDatabase.SaveAssetIfDirty`: Ctrl+Z trả bản trong bộ nhớ, file trên đĩa giữ bản
> đã lưu tới lần lưu kế. Excel ở locale dùng dấu phẩy thập phân (vi-VN, de-DE…) lưu CSV phân cách bằng `;`.

**Sổ tay** — ghi nhiều asset: một Undo group; so bản serialize trước–sau, chỉ `RecordObject` và lưu asset đổi; Manual nói
phải lưu lại sau Ctrl+Z. Đọc–ghi CSV: dùng `DelimitedText` (`Runtime/Utilities/Common`):
`ReadLines` cho bảng dán hay CSV đơn giản (nhận tab và phẩy), `ReadCsv` khi ô có ngoặc kép, phẩy hay xuống dòng (CSV tải từ
bảng tính), `FormatCsvRow` để xuất dòng CSV khớp `ReadCsv`; lỗi tách cột thì nêu dấu phân cách đang thấy.

**Sổ tay** — tool ghi ngược dữ liệu từ asset về file người viết tay (hook lưu prefab, scene) chỉ ghi khi giá trị đổi, và ghi đúng
định dạng file đang có (thụt, dòng cuối). Ghi lại trọn file bằng định dạng của script thì lưu asset mà không đổi gì, `git status`
vẫn báo file đổi (đo 2026-12). Phép kiểm: gọi với dữ liệu không đổi trên file khác định dạng của script thì byte giữ nguyên;
bỏ phép so thì đỏ.

## IMGUI

> **Nền tảng** — IMGUI: một tương tác gây nhiều lần `OnGUI` cho **cùng một state**. `GUIStyle`, `GUIContent` có icon chỉ tồn
> tại sau khi `GUI.skin`, `EditorGUIUtility` sẵn sàng, không khởi tạo ở static initializer. Khi dự án dùng Odin với
> `EnableUIToolkitSupport`: `PropertyDrawer` có `CreatePropertyGUI` vẽ bằng UI Toolkit đè toạ độ IMGUI, lệch đúng chiều cao
> `IMGUIContainer` phía trên (khối Init của InitArgs) — tắt cờ trong `GeneralDrawerConfig`.

> **Nền tảng** — tool đọc dữ liệu qua đối tượng runtime nhận phụ thuộc bằng `Init` của InitArgs: ngoài Play chưa ai tiêm,
> getter ném `NullReferenceException`. Việc chỉ được làm khi không Play (xoá save) là nút riêng, nguồn lấy từ ô asset.

> **Nền tảng** — GUILayout ghi danh sách control ở `EventType.Layout` rồi dùng lại cho event kế của cùng lượt. Đổi state giữa
> một event (bấm nút, gõ vào ô làm đổi thứ sẽ vẽ) làm số control lệch: `ArgumentException: Getting control N's position in
> a group with only M controls`. Mở modal (`OpenFilePanel`, `DisplayDialog`, `SaveFilePanel`) trong layout group cho
> `EndLayoutGroup: BeginLayoutGroup must be called first`.

**Sổ tay** — `GUIUtility.ExitGUI()` ngay sau handler đổi state hay mở modal; thay đổi từ ô gõ thì bật cờ, dựng lại ở đầu
`OnGUI` khi `Event.current.type == EventType.Layout`.

**Sổ tay** — nhãn tự xuống dòng (`wordWrappedMiniLabel`) trong `HorizontalScope` vẫn giãn hết cửa sổ rộng dù đặt
`GUILayout.MaxWidth`, đẩy nút sang mép phải; `boldLabel` cùng option thì dừng đúng (đo 2026-12): thêm
`GUILayout.FlexibleSpace()` cuối hàng.

**Sổ tay** — cache IMGUI: `static readonly` cho bất biến (`Color`, `GUILayoutOption[]`, `GUIContent` chỉ text) · static
lazy trong `EnsureStyles()` cho thứ cần `GUI.skin` · dirty flag cho layout khi resize · tính nặng (filter, sort, format) ở
`EventType.Layout`, `Repaint` dùng lại.

> **Nền tảng** — mỗi `OnGUI`, `UnityEngine.Object.name` qua native bridge và cấp phát `string` mới; `SessionState.GetBool`/
> `SetBool` qua native bridge mỗi lần gọi. Danh sách vẽ bằng `GUILayout.BeginHorizontal` + nhiều `GUILayout.Button` sinh
> `GUILayoutGroup` và `GUILayoutEntry` mỗi dòng (đo Unity 6000.0 trên 38 dòng: ~31 KB, ~536 alloc/repaint). Cờ
> `[NonSerialized]` cho cache trong lớp `[Serializable]` dùng chiều dương mặc định `false` (`_namesCached`, `_foldoutLoaded`),
> tránh `_dirty = true` vì deserialization có thể giữ mặc định.

**Sổ tay** — danh sách cao cố định: 1 `GUILayoutUtility.GetRect(0f, totalHeight, ExpandWidth)`, thoát sớm khi `EventType.Layout`;
các event khác cắt `Rect` vẽ bằng `GUI.Button`/`EditorGUI.*` kèm culling theo `_scroll.y` + chiều cao view (`GetLastRect().height`
sau `EndScrollView` ở `Repaint`), dùng lại 1 `GUIContent`. Cache tên vào `List<string>` tái dùng buffer, đọc `SessionState` 1 lần
và ghi khi đổi, làm mới qua `projectChanged`/`sceneListChanged` (`OnEnable`/`OnDisable`), dùng `DelayedTextField` khi sửa tên.
Đo trước–sau `EditorWindow` bằng `WindowBench.Measure` (`docs/Editor/Probe.md`).

## UI Toolkit

> **Nền tảng** — UI Toolkit chạy retained mode (0 `OnGUI`, 0 C# khi tĩnh; `:hover`/`:active` qua CSS transition). Danh sách vài
> chục dòng: `ListView` 0 B mỗi dòng khi vẽ lại, bản IMGUI cấp phát hàng trăm KB và chậm gấp gần 9 lần (đo Unity 6000.0).

> **Nền tảng** — `border-radius` kẹp độc lập từng trục (`width/2`, `height/2`): `999px` trên khối chữ nhật ra bầu dục nhọn;
> đặt đúng nửa cạnh ngắn (`17px` cho cao `34px`, `13px` cho `26px`, `9px` cho `18px`, `3px` cho thanh trượt rộng `6px`).

> **Nền tảng** — biến USS (`--hx-*`) không gán từ `IStyle` C#; đổi theme/accent bằng class USS hoặc `.uss` ghi đè.
> `WindowShot.Save` mặc định tắt tạm `transition-duration` qua `ve.hierarchy` (gồm dòng ảo hoá `ListView` và shadow child
> `TextField`) rồi trả inline style — không tự viết vòng `Children()`.

> **Nền tảng** — Unity 6 đặt `-unity-font-definition` đè `style.unityFont`: font tùy biến (vd `Consolas`) gán qua
> `style.unityFontDefinition = FontDefinition.FromFont(font)`. `TextField.value = ...` chỉ phát `ChangeEvent` khi gắn `Panel`:
> test EditMode gắn control vào `EditorWindow` tạm (`Show()`/`Close()`), và giả lập click `Button` bằng `NavigationSubmitEvent` đã gán `evt.target = btn` rồi `btn.SendEvent(evt)` (không gán `target` sẽ không gọi `clicked`).

> **Nền tảng** — icon Unity `16×16` có lề trong suốt, glyph Unicode (`▸`, `▾`, `✎`) chiếm nửa `em-box`: đặt cỡ icon lớn hơn
> chữ kề bên (`16–18px` cho chữ `12.5–13px`) để cân khối.

> **Nền tảng** — Unity 6000.3 UI Toolkit: `background-repeat: repeat` cấp phát mảng quad mỗi repaint (`82–106 KB/rep` trên 19 ô caro); nướng sẵn 1 texture cache lớn (`512×512`, `background-repeat: no-repeat`) giữ `0 B/ô`. Container bọc `ListView` cần `height` xác định (chỉ đặt `max-height` làm đo lại mỗi repaint); đo `WindowBench.Measure` ngay sau đổi `window.position` qua breakpoint dùng `warmup >= 10`. Ở Light skin, `PopupField` cần ghi đè rõ `.unity-base-popup-field__text { color: var(--hx-text-primary); }`. Chụp hai chế độ Dark/Light dùng `WindowShot.SaveDarkLight`.

**Sổ tay** — dùng `Editor/UI/` (`docs/Editor/EditorUI.md`): `HorcruxTheme.Apply(root, accent)` nạp và cache token +
component, nhận `EditorGUIUtility.isProSkin`; nạp `.uss` cửa sổ bằng `HorcruxTheme.LoadRelativeStyleSheet(...)` theo
`[CallerFilePath]`. Nền canvas khớp Unity (`#383838` Dark / `#C8C8C8` Light), phân tầng `canvas → card → surface → hover`,
`inset` cho ô nhập và gợi ý rỗng. Nhãn dài đặt `overflow: hidden; text-overflow: ellipsis; white-space: nowrap; flex-shrink: 1`;
nút phụ dạng icon tròn, nút nguy hiểm chỉ đỏ khi `:hover`.

## UI Toolkit: vòng đời cửa sổ, danh sách, đo bố cục

> **Nền tảng** — domain reload giữ mọi field private kiểu serialize được của `EditorWindow` (không cần `[SerializeField]`), còn
> cây element thì mất, và `OnEnable` chạy **trước** `CreateGUI`. Field nói về UI đã dựng (cờ "đã dựng", giá trị vẽ lần trước để
> khỏi vẽ lại) phải `[NonSerialized]`: cờ sống sót làm `OnEnable` đụng element null, giá trị sống sót làm nhãn mới để trống. Đo
> Unity 6000.3: build, test xanh ở cả hai ca. Kiểm: để cửa sổ mở qua một lượt `verify.sh`, đọc dòng `console:`, nhìn lại cửa sổ.

> **Nền tảng** — `flex-grow: 1` ở một dòng chữ trong **cột** nằm giữa hàng cao cố định (`align-items: center`): chữ nhận phần
> dư của lượt đo rồi cột co về cỡ nội dung, dòng dưới bị đẩy khỏi khung cắt (đo hàng 42 px: chữ cao 27 thay vì 15, dòng dưới ở
> y=27 trong cột cao 30; `flex-shrink` không đổi gì). `flex-grow` chỉ đặt cho chữ trong **hàng**.

**Sổ tay** — ảnh thiếu chữ thì đo trước khi đoán dữ liệu rỗng: `WindowProbe.CutTexts` nêu chữ bị khung cắt, `WindowProbe.Layout`
in khung từng phần tử. Soát một cửa sổ là soát từng trang ở từng trạng thái (rỗng, có dữ liệu, form mở), cỡ hẹp và rộng, sáng và tối.

**Sổ tay** — kéo thả vào card: đăng ký `DragUpdated/Perform/Leave/ExitedEvent` trên `ScrollView`, dò đích bằng
`card.worldBound.Contains(evt.mousePosition)` tránh nhấp nháy; sửa tên dùng `TextField { isDelayed = true }`.

**Sổ tay** — bảng ảo hoá (`ListView`, `DynamicHeight`, `selectionType = None`): tạo `RowView` gắn `userData` và đăng ký
callback **một lần** ở `makeItem`; `bindItem` dùng `SetValueWithoutNotify` + cờ `_isBinding`; giữ map dòng đang bind để
sửa/revert tại chỗ (0 `RefreshItems`, giữ focus). Bù padding phải header thêm `10px` thanh cuộn dọc. Bố cục rộng/hẹp chia
2 track flex (`.meta`/`.edit`), bật `.compact` ở `GeometryChangedEvent` rồi `RefreshItems` khi đổi ngưỡng. Tách Model thuần
C# + `I*Provider` (cả ghi/xoá) để test EditMode chạy mock không đụng Registry/đĩa.
