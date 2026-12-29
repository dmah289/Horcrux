# Probe — chạy script đo trong Play và đọc kết quả gọn

Bộ công cụ cho agent đo thứ developer **không cảm được** bằng chơi thử: trạng thái nội bộ, số đo hiệu năng, bố cục prefab, ảnh chụp
để tự kiểm lỗi hình. Một lệnh shell chạy script trong Play và in kết quả; phần khung lặp lại (vào Play, thử lại eval, bắt log lỗi, ghi
file, cờ xong) viết một lần ở đây.

**Không thay chơi thử.** Cảm giác, nhịp, độ "đã tay" developer nghiệm thu bằng tay. Thứ developer chơi là thấy (vị trí, bố cục) thì
kiểm tĩnh trước: `PrefabDump` không cần vào Play.

## Ngữ cảnh đã chốt

| Mục | Chốt |
|---|---|
| Người dùng | agent, khi chỉnh feeling, dò lỗi trình diễn, đo hiệu năng, dò một luồng runtime treo bằng trạng thái nội bộ; quy trình chọn công cụ ở `Agent/Skills/feel-tune/SKILL.md` |
| Ranh giới | Horcrux giữ runner, ghi kết quả, sao lưu PlayerPrefs quanh lượt chạy, tóm console của phiên đang mở, reflection, chờ scene, bấm nút, đặt và nhấc ngón qua raycast, dump prefab, ghép ảnh, cỡ Game view, máy trên Device Simulator, chạy lần lượt nhiều cỡ hay nhiều máy, file máy thật (`Editor/Probe/Devices/`), đo khung object trên màn, vào Play từ scene đầu, chụp cửa sổ Editor, đo GC và thời gian repaint cửa sổ Editor. Dự án giữ **đường tắt vào trạng thái cần đo** (bấm menu, chờ level, chọn entity), một class Editor của dự án |
| Chỗ đặt | C# ở `Editor/Probe/` (assembly `com.horcrux.editor`). Shell ở `Editor/Probe/Tools~/`: Unity không import, không vào build |
| Quan hệ với FeelTrace | `feeltrace.sh` chạy qua `playrun.sh`; `FeelTraceRecorder` dùng chung cờ `.done` |

**Cố ý KHÔNG làm**

| Không làm | Vì |
|---|---|
| Chạy từ menu Editor | eval của Unity CLI chạy được trong Play, đổi script không cần domain reload |
| Vẽ nhãn lên ảnh ghép | thứ tự ảnh cố định (trên trái, theo hàng) là đủ đọc; vẽ chữ cần font và shader |
| `PlayProbe` bọc `UniTask.WaitUntil`, `DelayFrame` | UniTask đã có, gọi thẳng. `SecondsUntilAsync` không phải lớp bọc: nó trả số giây đã chờ, `TimeoutWithoutException` chỉ cho biết đã quá giờ |

**Quyết định trái trực giác**

| Chỗ | Vì |
|---|---|
| `playrun.sh` in phần kết quả tối đa 4 KB, không in thân trace | kết quả đo nên là bản tóm tắt; trace đọc bằng `feeltrace.py stat`, không đổ vào ngữ cảnh |
| `playrun.sh` in `LOG` đã bỏ stack trace và gộp dòng lặp; file vẫn giữ đủ | lỗi có sẵn của game (thiếu remote config…) lặp hàng trăm dòng stack che mất kết quả; cần stack thì mở file |
| `PlayProbe.Field`, `SetField`, `Call` dò lên từng base | `GetField(NonPublic)` không thấy private khai trên base, script tự viết reflection hay quên |
| `SetField` tự trả giá trị cũ khi `Run` kết thúc | config là asset ScriptableObject: số thử còn trong bộ nhớ Editor sau lượt chạy, và vào file ở lần lưu asset kế tiếp; `try/finally` viết tay ở từng script hay sót một field |
| `PrefabDump` tính bounds từ `sprite.bounds`, không từ `Renderer.bounds` | prefab asset chưa instantiate thì renderer không có bounds thế giới |
| `GameViewSize` đi qua reflection | Unity CLI và API công khai không có lệnh đổi cỡ Game view; tên type, method nội bộ đã kiểm trên Unity 6, đổi version thì kiểm lại |
| `PlayFrom` nhớ scene khởi động cũ bằng `SessionState` | vào Play có domain reload: biến static mất, `SessionState` còn tới khi đóng Editor |
| `PlayProbe.Click` gửi thẳng tới object, không raycast | bấm theo tên object không phụ thuộc toạ độ màn và thứ che phía trên; kiểm nút có bị che thì `ClickReceiver` |
| `ClickReceiver` so handler của hit trên cùng với handler `Click(target)` tới, không so với chính target | chữ, ảnh con của nút là hit hợp lệ: bấm vào nhãn vẫn tới nút cha. Đã sai một lần: `onClick.Invoke()` xanh trong khi bàn phím PIN phủ cả panel, người bấm không tới |
| `Release` không gửi pointerClick | kịch bản giữ–nhả hay nhả trên một nút thật (mua, xem quảng cáo): click lọt vào là tác dụng phụ ngoài lượt đo. Bấm thật thì `Click`, kiểm nút có bị che thì `ClickReceiver` |
| `ScreenBox` gốc trên trái, trục y đi xuống | trùng hệ toạ độ ảnh chụp và ảnh demo: số đo so thẳng với `DemoCompare` (`docs/Editor/UIReskin.md`). Tự đổi bằng `WorldToScreenPoint` hay quên lật trục y |
| `ScreenBox` của object có RectTransform là rect của chính nó, không gộp con | chữ world có RectTransform mà không có Renderer; khung là ô chữ, không phải nét chữ. Cần cả cụm thì đo object cha không có RectTransform |
| `WindowShot` lấy cỡ từ view chứa cửa sổ, không từ `EditorWindow.position` | `position` không gồm thanh tab, mà vùng chụp tính từ góc dưới: lấy theo nó thì ảnh mất đúng chiều cao thanh tab ở mép trên |
| `WindowShot` cấp `RenderTexture` bằng `RenderTextureReadWrite.Linear` | `GrabPixels` đã chứa byte sRGB của màn hình; dùng `Default` trong project Linear ColorSpace bị chuyển gamma hai lần (`#383838` thành `#818181`) |
| `WindowShot.Save` mặc định tắt tạm CSS `transition-duration` qua `ve.hierarchy` rồi trả lại trong `finally` | chụp UI Toolkit ngay sau khi đổi theme/class bắt màu cũ ở t=0; `ve.Children()` bỏ sót dòng ảo hoá trong `ListView` và shadow child `TextField`; trả lại inline style để không làm mất animation hover của cửa sổ đang mở |
| `WindowBench` đo bằng `ProfilerRecorder` và ép chạy đối chứng 64 B | trên Mono Unity 6 `GC.GetAllocatedBytesForCurrentThread()` trả 0 và `GetMonoUsedSizeLong` bỏ sót burst nhỏ trong free block của Boehm GC; đối chứng đỏ ngay nếu đồng hồ hỏng |
| `SIZES` đặt cỡ trước khi vào Play, mỗi cỡ một lần Play | game đọc cỡ màn lúc khởi động; đổi giữa Play thì phần tính theo màn lúc boot vẫn theo cỡ cũ |
| Đo cả Game view lẫn Device Simulator | Game view có `Screen.safeArea` bằng cả màn: mọi thứ neo theo vùng an toàn (tai thỏ, thanh home) đứng đúng ở Game view mà lệch trên máy. Simulator giả cỡ màn, vùng an toàn, cutout của máy |
| `SimulatorDevice` đổi view Play chính bằng `PlayModeView.SwapMainWindow` qua reflection | không có API công khai chọn máy; swap trong cùng ô dock, Simulator nhớ máy đã chọn qua domain reload. Tên type, method nội bộ kiểm trên Unity 6 |
| `DEVICES` dừng lần chạy khi không chọn được máy | chạy tiếp là đo máy đang chọn từ trước mà file ra mang tên máy mới |
| `playrun.sh` mặc định chụp PlayerPrefs trước Play và trả sau khi thoát Play | lượt đo đi trên save thật của developer: thắng level, cộng tiền, mở tính năng là đổi tiến độ của họ. Trả **sau** khi thoát Play vì game flush save lúc thoát |
| `--cmd` hỏi `Application.isPlaying` rồi mới chạy lệnh, không tin mã thoát của lệnh vào Play | Editor còn biên dịch thì lệnh start bị bỏ qua, kịch bản sau đó đo ngoài Play mà trông như đo thật |
| `playrun.sh` in `EXIT` từ console, ngoài `LOG` | `LOG` đóng khi script xong; lỗi lúc thoát Play (`OnDestroy`, dọn lúc thoát) chỉ còn trong console Unity |

## Luồng dữ liệu

```
script .cs của agent (chứa __OUT__ đúng một lần, dòng cuối return "playrun";)
   │  playrun.sh: thay __OUT__ bằng đường dẫn file tạm kiểu Windows → run.cs
   ▼
Unity CLI: set_run_in_background, set_auto_tick → playmode stop → PrefsSnapshot.Take → start → script eval --file run.cs (thử lại tới 10 lần)
   │
   ▼  thân eval
PlayProbe.Run(outPath, async (sb, ct) => { vào trạng thái; đo; sb.Append(kết quả) })
   │  finally: ghi "<kết quả>\nLOG\n<lỗi console, exception>" và cờ <file>.done
   ▼
playrun.sh: thấy .done → nhớ cursor console → playmode stop → PrefsSnapshot.Restore → chuyển file về <file ra>
            → in đường dẫn, kết quả (≤ 4 KB), LOG gọn, EXIT (lỗi console sau cursor, qua console_digest.py)
```

## API

### C# — namespace `Horcrux.Editor.Probe`

| Member | Hợp đồng |
|---|---|
| `PlayProbe.Run(string outPath, Func<StringBuilder, CancellationToken, UniTask> body)` | chạy nền trong đời phiên Play (`Application.exitCancellationToken`). Body ném hay thoát Play vẫn ghi file và cờ `.done`; exception vào `LOG` dạng `probe: …` |
| `PlayProbe.DoneFlagPath(string outPath)` | `outPath + ".done"`; FeelTrace dùng chung |
| `PlayProbe.WaitForActiveAsync(string objectName, CancellationToken ct)` | trả GameObject active đầu tiên mang đúng tên; kiểm mỗi frame ở `Update` |
| `PlayProbe.WaitForComponentAsync<T>(CancellationToken ct)` · `WaitForComponentAsync(string typeName, CancellationToken ct)` | trả component đang bật đầu tiên của kiểu `T`, hay `MonoBehaviour` đầu tiên mang tên kiểu `typeName` (không kèm namespace). Bản theo tên cho kiểu `internal` của package, script không viết ra được: đọc, gọi tiếp bằng `Field`, `Call` |
| `PlayProbe.WaitForSceneAsync(string sceneName, CancellationToken ct)` | trả `Scene` khi scene đúng tên đã nạp xong. Gọi service của game trước khi scene chứa nó nạp là chạy trước boot |
| `PlayProbe.SecondsUntilAsync(Func<bool> condition, float timeout, CancellationToken ct)` | chờ `condition` đúng, trả số giây `Time.time` đã chờ; quá `timeout` thì trả `-1`, không ném — đo "bao lâu thì hiện" và kiểm "không bao giờ hiện" bằng cùng một hàm. Kiểm mỗi frame ở `PostLateUpdate`, sau khi tween ghi; `timeScale` 0 thì không hết giờ |
| `PlayProbe.Step(string what)` | ghi bước script đang làm; body ném hay bị huỷ thì `LOG` có dòng `probe: dừng ở bước "<what>" sau <n> s` trước exception. Mọi lỗi console lúc bước đang chạy mang nhãn `(<what>)` trong `LOG`: kịch bản nhiều ca gọi `Step` đầu mỗi ca thì biết lỗi thuộc ca nào, không cần tự bắt log. Các hàm `WaitFor…` tự ghi bước; vòng chờ tự viết (`UniTask.WaitUntil`, `while`) gọi `Step` trước vòng |
| `PlayProbe.Click(GameObject target)` | pointerDown, pointerUp, pointerClick vào handler gần nhất từ `target` lên cha; cần EventSystem |
| `PlayProbe.ClickReceiver(GameObject target)` | raycast mọi raycaster tại tâm `ScreenBox.Of(target)`, trả `ok: <target> tại (x,y) trúng <hit> → <handler>` khi handler click của hit trên cùng là handler `Click(target)` tới, không thì `CHẶN: … trúng <hit> → <handler>, Click(target) tới <…>` (hay `không trúng gì`). Toạ độ gốc dưới trái như EventSystem. Không có EventSystem thì ném `InvalidOperationException` |
| `PlayProbe.PointerPosition(GameObject target, float u = 0.5f, float v = 0.5f)` | điểm `(u, v)` trong `ScreenBox.Of(target)`, mặc định tâm, theo toạ độ EventSystem (gốc dưới trái); `u` từ trái, `v` từ dưới. Đưa vào `HitAt`, `Press`, `FrameSheet.PixelAsync`. Khung đọc lúc gọi: vật đang đổi cỡ thì gọi lại ngay trước khi chụp |
| `PlayProbe.HitAt(Vector2 point)` | object trên cùng mà chạm thật tại `point` gặp, qua mọi raycaster; không trúng gì thì `null`. Không có EventSystem thì ném `InvalidOperationException` |
| `PlayProbe.Press(Vector2 point, int pointerId = 0)` · `Release(PointerEventData press)` | ngón đặt xuống và nhấc lên như thật, cho kịch bản giữ, kéo ngón khác, đa chạm: `Press` raycast tại `point`, gửi pointerDown vào handler gần nhất từ hit lên cha (không có thì handler click, như EventSystem), trả `PointerEventData` mà `pointerPress` là object nhận (`null` khi không ai nhận); `pointerId` khác nhau là ngón khác nhau. `Release` gửi pointerUp tới `pointerPress`, **không gửi pointerClick** |
| `PlayProbe.SwipeAsync(Vector2 from, Vector2 to, float seconds, CancellationToken ct)` · `TapAsync(Vector2 point, CancellationToken ct)` · `TapAsync(GameObject target, CancellationToken ct)` | chạm, trượt đều trong `seconds` giây thật rồi nhấc, mỗi frame một mẫu, qua đường xử lý chạm của `StandaloneInputModule`: ngưỡng kéo, kéo thì huỷ click, `ScrollRect` giành ngón khỏi nút đúng như trên máy. Khác `Press`/`Release`: nhấc tại chỗ là **bấm thật**. Game tắt EventSystem lúc diễn thì tự chờ nó bật lại rồi mới đặt ngón; toạ độ đã tính từ trước lúc chờ. Bấm một nút thì dùng bản nhận `target`: chờ tới khi chạm thật tới được nút (đang hiện, không bị che) rồi chạm một lần; nút không bao giờ tới được thì lượt chạy dừng ở bước `chờ chạm được <tên>`. Input module khác thì ném `InvalidOperationException`. Cửa sổ IMGUI không nhận chạm này |
| `PrefsSnapshot.Take(string path)` · `Restore(string path)` | ngoài Play. `Take` ghi mọi key PlayerPrefs (int, float, string) ra JSON, trả `prefs: chụp N key`. `Restore` ghi lại key đã đổi hay đã mất, xoá key sinh sau lúc chụp, đọc lại để so, trả `prefs: trả N key, xoá M key mới, còn lệch K` — `K` khác 0 là có thứ ghi đè sau lệnh. Đọc registry qua `WindowsPlayerPrefsProvider` (Player Prefs Editor), nên chỉ Windows. Không lấy lại file trong `persistentDataPath` hay dữ liệu đã đẩy lên server. `playrun.sh` tự gọi; eval MCP rời vào Play thì gọi tay trước và sau |
| `GameViewSize.Set(int width, int height)` · `Restore()` · `Current()` | chọn cỡ cố định (chưa có thì thêm vào nhóm của platform đang chọn, lưu trong preference của máy), trả `index: nhãn`; `Restore` về cỡ trước lần `Set` đầu. Trong và ngoài Play; layout UI cập nhật vài frame sau |
| `SimulatorDevice.Set(string name)` · `Restore()` · `Current()` · `List()` | đưa Device Simulator lên làm view Play chính và chọn máy theo tên (không phân biệt hoa thường, tên trần khớp máy mẫu Unity có đuôi `" (WxH)"`), trả `index: tên rộng×cao safe x,y,w,h`; không thấy tên thì ném `ArgumentException` kèm danh sách. `Restore` về view và máy trước lần `Set` đầu; `List` mọi máy Simulator thấy. `GameViewSize` tự đưa Game view về trước khi đổi cỡ |
| `PlayFrom.FirstBuildScene()` · `Arm()` | đặt scene đầu Build Settings làm scene khởi động (`FirstBuildScene` vào Play luôn); về Edit mode thì trả scene khởi động cũ. Trong Play bật `Application.runInBackground` |
| `PlayProbe.Field<T>(object target, string fieldName)` · `Call(object target, string methodName, params object[] args)` | instance, public hay không, dò từ type thật lên base. Không có thì ném `MissingFieldException` / `MissingMethodException`; nhiều overload cùng tên thì `AmbiguousMatchException` |
| `PlayProbe.SetField(object target, string fieldName, object value)` | ghi field, dò như `Field`. `Run` trả mọi field về giá trị trước lần ghi đầu ở mọi đường ra (xong, ném, thoát Play), trước khi ghi cờ `.done`. `target` là struct thì chỉ bản boxed đổi |
| `PrefabDump.Dump(GameObject root, string pathFilter = null)` | một dòng mỗi object (xem "Đọc PrefabDump"); `pathFilter` giữ dòng có đường dẫn chứa chuỗi đó. Soát override, reference gãy của prefab UI ở `docs/Editor/UIReskin.md` |
| `PrefabDump.DumpAsset(string assetPath, string pathFilter = null)` | prefab nạp qua `AssetDatabase`, không instantiate, không cần Play |
| `PrefabDump.Refs(GameObject root, string pathFilter = null)` | một dòng mỗi ô reference của component logic (MonoBehaviour không phải UIBehaviour): `đường dẫn:Kiểu.ô -> đích (Kiểu)`; đích trong cây in đường dẫn, ngoài cây `asset tên`, ô trống `null`. Soát wiring sau khi sửa, thay khối, ghép prefab. Graphic, Selectable không in — ô của chúng là art, `Dump` đã có |
| `ScreenBox.Of(GameObject target)` | khung trên Game view theo pixel, gốc trên trái: `Left` `Top` `Right` `Bottom` `Width` `Height`, `ToString()` ra `y top-bottom x left-right`. RectTransform: rect của chính nó, canvas Overlay đọc thẳng, canvas Camera và World qua `worldCamera` (thiếu thì `Camera.main`), không canvas qua `Camera.main`. Còn lại: gộp bounds mọi Renderer con đang bật, chiếu tám góc qua `Camera.main`. Không có cả hai thì ném `InvalidOperationException`. Gọi trong Play, sau khi layout chạy |
| `ScreenBox.Of(Renderer renderer)` | khung của riêng renderer đó qua `Camera.main`, không gộp con: cho sprite nền có con nhô ra ngoài. Bounds gồm viền trong suốt của art: so với pixel demo thì lấy cột từ khung này rồi đo màu bằng `DemoCompare.Runs` trên cả demo lẫn ảnh chụp |
| `ScreenBox.Crop(int pad = 0)` | khung này thành `RectInt` cho `FrameSheet` (gốc dưới trái), nới `pad` pixel mỗi phía, kẹp trong Game view |
| `SortTies.Report(float minOverlap = 0.05f)` | mọi cặp renderer đang bật chồng lên nhau mà thứ tự vẽ **không cố định** (bỏ sprite trong suốt, hệ hạt đang không có hạt), gộp theo tên hai bên: `<layer> <order>: <A> ~ <B> ×<số cặp> · chồng tới <rộng>×<cao> · vd <đường dẫn>`. A, B là `SortingGroup` hay renderer ở chỗ hai nhánh tách nhau: đặt order khác nhau cho chúng là hết hoà |
| `SortTies.Find(IEnumerable<Renderer> renderers, float minOverlap)` | như trên, trả `List<Tie>` (`A`, `B`, `Overlap`) cho phép kiểm riêng |
| `StateLog.Start(StringBuilder sb, Func<string> state, CancellationToken ct)` | mỗi frame ở `PostLateUpdate` (sau Spine, Animator, tween) đọc `state()`, ghi `  t=<giây> <chuỗi>` vào `sb` khi chuỗi đổi; lần đọc đầu ở frame kế. Trả lời *chặng nào bắt đầu lúc nào* không cần ghi mỗi frame: chuỗi chỉ gồm thứ đổi theo chặng (tên clip, cờ, số đếm), không gồm vị trí. `state` ném thì ghi một dòng rồi dừng |
| `StateLog.Restart()` · `Note(string)` · `Elapsed` · `Dispose()` | `Restart` đặt t=0 về bây giờ và ghi lại trạng thái ở lần đọc kế — gọi trong `begin` của `FrameRecorder.RecordAsync` thì t trùng số frame ảnh ÷ 30 · `Note` ghi `  t=… * <chữ>` lên cùng dòng thời gian (thao tác script vừa gõ, vật vừa chạm) · `Dispose` dừng, gọi lại không sao |
| `TextDump.Active(params string[] skipPaths)` | mọi UniText đang bật trong các scene đã nạp, `List<ShownText>`: `Path` từ object gốc, `Text` là chữ người chơi thấy kèm thẻ định dạng, `Label` là chính UniText đó để đo tiếp. Xếp theo đường dẫn rồi theo chữ nên hai lượt so được bằng `diff`. Bỏ chữ có đường dẫn chứa một trong `skipPaths`. Không biết chữ bị che, canvas tắt, alpha 0 |
| `new SignalMeter(params (string name, Func<float> read)[] channels)` | đo vài đại lượng (scale, màu, alpha…) qua một lượt diễn mà không viết vòng lấy mẫu. Giá trị nghỉ đọc ngay lúc tạo: tạo **trước** khi kích hoạt. Kênh đầu dẫn lượt diễn |
| `SignalMeter.RecordAsync(float quietSeconds, CancellationToken ct)` | chờ kênh đầu rời nghỉ, lấy mẫu mỗi frame ở `PostLateUpdate` tới khi nó nghỉ liền `quietSeconds` (`Time.time`; phải dài hơn khoảng nghỉ giữa hai nhịp) |
| `SignalMeter.ToString()` · `Sample(float time)` | mỗi kênh có đổi một dòng `<tên>: nghỉ= đỉnh= nhịp= dài= lệch pha=`, kênh không đổi gom vào `đứng yên: <tên>=<giá trị>`. Đỉnh là giá trị xa nghỉ nhất, cả chiều xuống. Nhịp là số lần vượt nửa biên độ. Lệch pha là chênh lớn nhất với kênh đầu sau khi đưa mỗi kênh về 0 (nghỉ) tới 1 (đỉnh của chính nó), nên đổi biên độ không phải sửa script. `Sample` cho test hay vòng lặp riêng |
| `SignalMeter.SettleAsync(Func<float> read, float tolerance, float quietSeconds, CancellationToken ct)` · `Settle(samples, tolerance)` | static; giá trị đi từ chỗ này sang chỗ khác rồi đứng (trang lướt về đích, panel trượt vào), khác lượt diễn quay về nghỉ mà `RecordAsync` đo. Gọi ngay sau khi kích hoạt; lấy mẫu mỗi frame tới khi đứng liền `quietSeconds` giây thật, trả `<đầu> -> <cuối>, yên sau <s>, frame đi ngược=<n>`. Đi ngược là frame lùi quá `tolerance` so với chiều đầu → cuối: thẻ giật lùi, hay vọt quá đích rồi về. `Settle` cho test hay mẫu tự lấy |
| `new FrameSheet(RectInt crop, int shrink = 2)` | `crop` theo pixel Game view, gốc dưới trái, `width` 0 là cả màn; `shrink` thu nhỏ nguyên lần |
| `FrameSheet.CaptureAsync(CancellationToken ct)` | chờ cuối frame hiện tại rồi chụp Game view (gồm UI overlay). Gọi trong `Act` của FeelTrace là chụp đúng frame đó |
| `FrameSheet.PixelAsync(Vector2 point, CancellationToken ct)` | static; chờ cuối frame rồi trả màu Game view tại `point` (pixel, gốc dưới trái như `PointerPosition`, `WorldToScreenPoint`). Cho câu hỏi *hiệu ứng có lên hình không*: chụp lúc nghỉ và lúc diễn tại cùng điểm rồi so; property block, material đọc lại đúng chưa chứng minh được renderer vẽ ra. Ngoài màn thì ném `ArgumentOutOfRangeException` |
| `FrameSheet.ShootAsync(string pngPath, int shrink, CancellationToken ct)` | static; một ảnh cả màn, thu nhỏ, ghi ra `pngPath`; thư mục chưa có thì tạo |
| `FrameSheet.CompareAsync(string pngPath, RectInt crop, Action change, CancellationToken ct)` | static; dừng `timeScale`, chụp, gọi `change`, chụp lại cùng khung, ghi một PNG hai cột: trái trước, phải sau; trả `timeScale` ở mọi đường ra. Cho đối chứng một thay đổi (order, vật liệu, bật tắt) mà không lệ thuộc hai lượt chạy. Vật chạy theo thời gian không scale vẫn đi giữa hai ảnh; `change` người gọi tự trả |
| `FrameSheet.Save(string pngPath, int columns)` · `Count` · `Dispose()` | ghép lưới: ảnh 0 trên trái, đi theo hàng, khe 4 px xám; `Dispose` huỷ texture đã chụp |
| `FrameSheet.Shrink(...)` · `Compose(...)` | static, dùng khi ghép từ texture có sẵn; texture trả về do người gọi huỷ |
| `WindowShot.Save(EditorWindow window, string pngPath, bool settleTransitions = true)` · `SaveDarkLight(window, darkPng, lightPng, settleTransitions = true)` | chụp một cửa sổ Editor (cả thanh tab) ra PNG, trả `rộng×cao`; không cần Play, đúng cả khi Unity bị che hay không focus. Mặc định tắt tạm `transition-duration` trên toàn `hierarchy` của UI Toolkit để không bắt màu cũ ở t=0 rồi trả lại inline style gốc. `SaveDarkLight` chụp cả hai skin `.hx-dark`/`.hx-light` của `HorcruxTheme` và trả đúng skin ban đầu trong `finally`. Cửa sổ nằm sau tab khác thì ném `InvalidOperationException`: gọi `Show()` hay `Focus()` trước |
| `WindowProbe.Texts(EditorWindow window)` | mọi chữ đang hiện của cửa sổ UI Toolkit (nhãn, nút, ô tích, ô nhập), mỗi chữ một dòng: soát danh sách, thông báo mà không chụp ảnh. Phần tử bị ẩn không ra |
| `WindowProbe.Click(EditorWindow window, string text)` · `Click(Button button)` | bấm nút UI Toolkit của một cửa sổ Editor không cần focus: nút đang hiện duy nhất có chữ (kể cả `Label` con) bắt đầu bằng `text`. Không có, trùng nhiều nút, nút đang tắt thì ném `InvalidOperationException`; hai ca đầu kèm chữ mọi nút đang hiện. Xem, chụp trên một bản mở thêm (`ScriptableObject.CreateInstance(type)` rồi `Show()`), đóng khi xong, để không đổi cửa sổ developer đang mở |
| `WindowProbe.CutTexts(EditorWindow window, float tolerance = 3)` | chữ đang bật mà khung `overflow: hidden` tổ tiên cắt quá `tolerance` px, mỗi chữ một dòng: `"<chữ>" .<class> <rộng>×<cao>, cut <ngang>×<dọc>`; rỗng là không chữ nào. Chữ cuộn ra ngoài `ScrollView` không tính. Chữ tự rút gọn bằng `text-overflow: ellipsis` không ra, vì khung của nó nằm trọn trong cha |
| `WindowProbe.Layout(EditorWindow window, string className, int count = 1)` | cây con của `count` phần tử đang hiện đầu tiên mang class đó: kiểu, class, khung `x,y rộng×cao` trong cha, `hidden`, chữ. Dùng khi ảnh cho thấy sai mà chưa biết phần tử nào chiếm chỗ. Cả hai hàm vẽ lại cửa sổ trước khi đọc nên gọi được ngay sau khi đổi cỡ; cửa sổ nằm sau tab khác thì ném như `WindowShot` |
| `WindowBench.Measure(EditorWindow window, int repaints = 50, int warmup = 5)` | đo GC (`BytesPerRepaint`, `AllocsPerRepaint`) và `MsPerRepaint` của một `EditorWindow` qua `GUIView.RepaintImmediately` (delegate không cấp phát) + `ProfilerRecorder`, kèm mẫu đối chứng 64 B (`ControlBytes`, `ControlAllocs`). Cửa sổ bị tab khác che hoặc đối chứng trả 0 thì ném `InvalidOperationException` |
| `new CostMeter(params string[] markers)` · `Measure(Action)` · `ToString()` | chi phí một đoạn code gọi nhiều lần trong script đo: `ms mean/p95/max=…/…/… [<marker> <mean>, …] n=…`. Marker ghi đúng tên trong code, chỉ tính mẫu ở main thread; tên không có mẫu nào in `không có mẫu`. Tổng marker nhỏ hơn mean là phần không marker nào bọc — xem nó trước khi tối ưu phần có marker. Lần khởi động không muốn tính thì gọi thẳng action |
| `CostMeter.Ms(Action)` · `Allocations(Action)` | static; ms một lần chạy · số lần cấp phát managed trên thread đang gọi, không lẫn rác nền của Editor như `GC Allocated In Frame`; tự đếm thử mảng 64 B, bộ đếm hỏng thì ném `InvalidOperationException` |
| `CostMeter.HeldMemory(object owner)` | static; `<tổng> KB: <field>=<KB> …` các field (kể cả ở base) giữ: native container, mảng kiểu unmanaged, `GraphicsBuffer`, `ComputeBuffer`. Không đi vào object lồng; field dưới 1 KB chỉ vào tổng |
| `FrameRecorder.RecordAsync(string directory, int frameCount, Action begin, CancellationToken ct)` | khoá `Time.captureFramerate` = `FrameRecorder.Framerate` (30), gọi `begin`, chụp `frameCount` frame liền cỡ đủ Game view ra `<directory>/f_0000.png…` (frame 0 là frame `begin` chạy), trả `captureFramerate` về giá trị cũ ở mọi đường ra. Xoá `f_####.png` cũ trong thư mục trước khi ghi. Trả đường dẫn mẫu `…/f_%04d.png` cho `video_demo.py` (`docs/Editor/VideoDemo.md`). `directory` tuyệt đối, ngoài thư mục tạm của `playrun.sh` |

### Shell — `Editor/Probe/Tools~/playrun.sh`

```bash
bash "Assets/Horcrux/Editor/Probe/Tools~/playrun.sh" <script .cs> <file ra> [marker] [token] [timeout giây]
# Windows PowerShell (ngoài sandbox vì MSYS2 + Unity CLI):
python -X utf8 -I "Assets/Horcrux/Editor/CompileCheck/Tools~/run_bash.py" "Assets/Horcrux/Editor/Probe/Tools~/playrun.sh" <script .cs> <file ra>
```

| Tham số | Mặc định | Nghĩa |
|---|---|---|
| `marker` | `__OUT__` | chuỗi được thay bằng đường dẫn file ra kiểu Windows; phải xuất hiện đúng một lần, kể cả trong comment |
| `token` | `playrun` | script trả chuỗi này ở dòng cuối; runner dựa vào nó để biết eval đã chạy tới cuối |
| `timeout` | `240` | giây chờ cờ `.done`; hết giờ thì thoát Play, báo `timeout`, giữ thư mục tạm. File ra đã có mà đứng yên 30 giây không có cờ (script tự ghi file, không qua `PlayProbe.Run`) thì dừng sớm và nói rõ |

Chạy từ gốc project hoặc đặt `PROJECT_PATH`; `UNITY_CLI` đổi đường dẫn `unity.exe`; `PLAY_FROM_BUILD_SCENE=1` vào Play từ scene đầu Build
Settings qua `PlayFrom.Arm` (bỏ cờ này khi Editor đang mở scene trống `Untitled` thì script dừng ngay với thông báo thay vì vào Play treo tới timeout). Mã thoát khác 0 khi script lỗi compile (in đủ
lỗi, dừng ngay), không chạy, hay timeout.

Mặc định runner chụp PlayerPrefs trước Play và trả sau khi thoát Play, in dòng `prefs: …` của `PrefsSnapshot`; `KEEP_SAVE=1` giữ
save lượt chạy để lại (dựng trạng thái cho lượt sau). Cuối bản in là `EXIT:` khi console có lỗi từ lúc script xong tới khi thoát Play
hẳn — chỗ lỗi dọn lúc thoát hiện ra; không có lỗi thì không in.

`--cmd <lệnh…>` thay cho script và file ra: runner vào Play, chạy lệnh shell đó, thoát Play, trả PlayerPrefs; mã thoát là của lệnh. Dùng
khi kịch bản đo của dự án tự gọi Unity CLI nhiều lượt trong **một** phiên Play — quét nhiều giá trị của một núm, ghép ảnh giữa các lượt.
Không dùng cùng `SIZES`, `DEVICES`, `VARS`; không có `LOG`, chỉ có `EXIT`.

```bash
bash "Assets/Horcrux/Editor/Probe/Tools~/playrun.sh" --cmd bash <kịch bản đo của dự án>.sh <tham số>
```

`VARS="LANG=vi;LEVEL=12"` thay `__LANG__`, `__LEVEL__` trong script, cách nhau bằng `;`: một script chạy nhiều ca mà không sinh file
mới. Tên không có chỗ trong script, hay script còn `__TÊN__` chưa có giá trị, thì dừng trước khi vào Play.

`SIZES="1080x2340 1080x1920"` chạy cùng script một lần mỗi cỡ Game view, đặt cỡ trước khi vào Play. File ra thêm hậu tố cỡ trước đuôi
(`out.txt` → `out_1080x2340.txt`), mọi `__SIZE__` trong script thành cỡ đó (đặt tên ảnh chụp), xong trả Game view về cỡ trước lần đặt
đầu. Một cỡ hỏng thì vẫn chạy cỡ sau, mã thoát 1. Đặt cỡ, chọn máy, đặt scene khởi động mà Editor bận quá giờ (`EDITOR_TIMEOUT`, 504)
thì thử tới 3 lần; vẫn hỏng thì dừng trước khi vào Play, không đo ở cỡ khác dưới tên cỡ được yêu cầu.

```bash
SIZES="1080x2340 1080x2220 1080x1920" PLAY_FROM_BUILD_SCENE=1 bash "Assets/Horcrux/Editor/Probe/Tools~/playrun.sh" probe.cs out.txt
```

`DEVICES="Poco M7 Pro 5G;iOS Notch Device"` chạy một lần mỗi máy trên Device Simulator, tên cách nhau bằng `;`. File ra và `__SIZE__`
mang tên máy đã thay khoảng trắng bằng `_` (`out_Poco_M7_Pro_5G.txt`); xong trả view Play về như trước. Chọn máy hỏng thì in danh sách
máy và bỏ máy đó. Có cả `SIZES` thì chạy các cỡ Game view trước, rồi các máy.

```bash
SIZES="1080x2340" DEVICES="Poco M7 Pro 5G" bash "Assets/Horcrux/Editor/Probe/Tools~/playrun.sh" probe.cs out.txt
```

### Shell — `Editor/Probe/Tools~/console_digest.py`

Tóm console của Editor đang mở (hay JSON của `console get` đã lưu) thành dòng thời gian vài KB: dùng khi luồng dừng giữa chừng mà phiên
Play **không do `playrun.sh` chạy** — developer để nguyên Editor đang treo. Mỗi dòng `#seq giờ mức message` kèm frame của dự án
(`Type.Method @File.cs:dòng`, bỏ frame package và engine); dòng liền nhau trùng gộp `×n`; khoảng im từ `--gap` giây in `··· im Ns ···`;
cuối là bảng `LẶP` và `CUỐI` (dòng cuối, im bao lâu tới lúc đọc).

```bash
PROJECT_PATH=<project> python -X utf8 -I "Assets/Horcrux/Editor/Probe/Tools~/console_digest.py" --drop "^Tween" --drop "<log nhịp>"
python -X utf8 -I "Assets/Horcrux/Editor/Probe/Tools~/console_digest.py" <console_get.json> --level error --frames 3
```

| Tham số | Mặc định | Nghĩa |
|---|---|---|
| `file` | — | JSON của `console get` (MCP lưu khi kết quả quá cỡ, CLI `--result-only`); bỏ trống thì gọi `unity cmd console get` với `UNITY_CLI`, `PROJECT_PATH` như `playrun.sh` |
| `--tail` | `300` | số entry lấy khi gọi CLI |
| `--level` | `log` | mức thấp nhất giữ lại: `log`, `warn`, `error` |
| `--since` | — | chỉ entry có `seq` lớn hơn: đặt `cursor` của lần đọc trước để chỉ xem phần mới |
| `--drop` | — | regex trên message, khớp thì bỏ; lặp được |
| `--frames` | `2` | số frame của dự án dưới mỗi dòng |
| `--width` · `--gap` · `--max` | `160` · `5` · `120` | cắt message · giây im thì in mốc · giữ chừng ấy dòng cuối |

Đọc chỗ đứt: dòng cuối có nghĩa trước khoảng im dài là bước cuối còn chạy; bước kế không có log thì chuỗi chết ở giữa hai bước đó. Log
nhịp đều (đồng hồ phút, heartbeat) che mất `CUỐI`: bỏ bằng `--drop`.

## Thêm máy thật cho Simulator

Một file `.device` (JSON, định dạng Device Simulator của Unity) ở `Editor/Probe/Devices/`; Simulator nạp mọi file `.device` trong
`Assets`. Cần đúng: `friendlyName`, `screens[0]` `width` `height` `dpi`, `orientations` (1 là dọc) với `safeArea` và `cutouts` theo pixel
gốc **dưới** trái, `systemInfo.operatingSystem` (Android hay iOS). Vùng an toàn lấy từ thông số hãng, hoặc đo từ ảnh chụp máy: chạy
probe ở Game view đúng cỡ màn máy, so dải màu cùng cột với ảnh chụp (`DemoCompare.Runs`); mọi khối neo mép trên lệch cùng một số pixel
là inset trên. Kiểm file: chạy probe trên máy mới, ảnh chụp Simulator phải trùng ảnh máy theo từng dải màu.

| Máy | Màn | Vùng an toàn dọc | Nguồn |
|---|---|---|---|
| `Poco M7 Pro 5G` | 1080×2400, 395 dpi | trên 110 px, dưới 0 | đo từ ảnh chụp máy; cutout chỉ ước lượng vị trí lỗ camera |

## Hợp đồng script

Script là một file C# do `script eval --file` (Pipeline trước 1.0: `eval_file`) biên dịch: `using` đặt đầu file, còn lại là
thân hàm. Viết không `using`, mọi type đủ namespace thì chạy được trên cả hai bản; type trong ví dụ viết như vậy để chép vào
script nào cũng chạy.

```csharp
var outPath = @"__OUT__";
Horcrux.Editor.Probe.PlayProbe.Run(outPath, async (sb, ct) =>
{
    var director = await MyGame.Editor.Probe.MyGameProbe.EnterLevelAsync(1, ct);   // đường tắt của dự án
    await Cysharp.Threading.Tasks.UniTask.DelayFrame(90, cancellationToken: ct);
    var box = UnityEngine.Object.FindFirstObjectByType<MyGame.Box>();
    sb.Append("lidY=").Append(Horcrux.Editor.Probe.PlayProbe.Field<UnityEngine.Transform>(box, "lid").localPosition.y);
});
return "playrun";
```

Kết quả viết thành **bản tóm tắt** (vài dòng số đã tính), không đổ log mỗi frame. Vài đại lượng của một lượt diễn (nhún mấy nhịp,
sáng tới đâu, hai kênh có cùng pha không) thì `SignalMeter`; so trước–sau mọi entity thì FeelTrace rồi `feeltrace.py stat`.

## Đọc PrefabDump

```
sprite_offset/box_anim/lid OFF p=0,0.762,0 s=1,1,1 r=0 | sr target_1_0 Default#30 a=1 root c=0,0.762 size=2.26,2.05
header/txt_title on p=20,-105,0 s=1,1,1 r=0 | rt a=20,8 sd=660,130 anc=0.5,0.5-0.5,0.5 pv=0.5,0.5 | ut "Title" 92 auto Text Outline-Blue
```

| Phần | Nghĩa |
|---|---|
| đường dẫn | từ root, root in tên root |
| `on` / `OFF` | `activeSelf` |
| `p` `s` `r` | `localPosition`, `localScale`, `localEulerAngles.z` |
| `rt a sd anc pv` | RectTransform: `anchoredPosition`, `sizeDelta`, `anchorMin-anchorMax`, `pivot` |
| `sr` | SpriteRenderer: `OFF` khi tắt, tên sprite, `sortingLayer#order`, alpha, `drawMode size` khi không Simple, `root c size` là tâm và cỡ khung bao trong hệ toạ độ root |
| `sg` | SortingGroup `layer#order` |
| `img` | Image: `OFF` khi tắt, sprite, kiểu, `ppum` khi khác 1, `c` khi khác trắng, `ray` khi nhận raycast |
| `ut` | chữ UniText: nội dung (24 ký tự đầu), cỡ, `auto` khi auto size, tên StylePreset nối bằng `+` (`-` khi không có), `c` khi khác trắng |
| `hlg` `vlg` `grid` | LayoutGroup: spacing, `ctrl` trục điều khiển cỡ con (grid: cell, constraint), `pad` trái, phải, trên, dưới, căn |
| `csf` `le` | ContentSizeFitter ngang, dọc · LayoutElement `ignore`, `pref`, `min` |
| `prefab` | root của prefab instance: prefab nguồn trực tiếp; `ov` số override trừ override bắt buộc, chỉ ở instance ngoài cùng |
| cuối dòng | component còn lại; `Missing` là script mất |

## Trước khi chạy

| # | Việc | Thiếu thì |
|---|---|---|
| 1 | Unity Editor mở project; Unity CLI và package `com.unity.pipeline` đã cài (đo ở 1.0.1 và 0.9.0-exp.1); `unity status --project-path <project>` báo `ready` | runner báo `pipeline not ready` |
| 2 | Không có lỗi compile trong project | Editor vào Safe Mode, pipeline không nạp |
| 3 | Scene khởi động của game đang mở, hoặc chạy với `PLAY_FROM_BUILD_SCENE=1`, nếu script vào level qua menu | script chờ mãi, runner báo timeout |
| 4 | Game view giữ một độ phân giải cho mọi lần đo so với nhau, và cho mọi `crop` của `FrameSheet`: chạy với `SIZES` hay `DEVICES`, hoặc script gọi `GameViewSize.Set`, `SimulatorDevice.Set` trước khi đo | toạ độ, vùng cắt lệch |

Run In Background và auto-tick runner tự bật, và trả lại khi thoát ở mọi đường ra (override ghi vào `ProjectSettings/Packages/com.unity.pipeline`).

## Bẫy

- **File phụ đặt cạnh file ra (`Path.GetDirectoryName(outPath)`)**: `__OUT__` nằm trong thư mục tạm của `playrun.sh`, xong lượt thì
  bị dọn. `.png`, `.jpg` ở ngay thư mục đó được dời về cạnh file ra, trùng tên thì đè; loại khác hay thư mục con (`FrameRecorder`)
  mất, ghi vào đường dẫn tuyệt đối viết thẳng trong script.
- **Gọi `Service.Get`, `TryGet` trong script trước `WaitForSceneAsync`**: service `FindFromScene` + `LazyInit` chưa có scene thì InitArgs
  ghi nhận không thấy và không tìm lại cả phiên Play. Lỗi sau đó (thiếu phụ thuộc, `NullReferenceException` ở client khác) là của
  script đo, không của game. Kết quả lạ ngay sau một lần thăm dò thì chạy lại phiên Play sạch trước khi kết luận.
- **Probe đổi dữ liệu lưu nằm ngoài PlayerPrefs (file, cloud) để dựng ca**: runner chỉ trả PlayerPrefs, lần chơi sau của developer
  mang số của probe. Ghi giá trị đầu ngay sau `WaitForSceneAsync`, trả lại qua đúng API ghi của game trong `finally` của body.
- **Đóng quảng cáo giả khi dự án dùng AppLovin MAX**: Editor dựng canvas `Interstitial(Clone)`, `Rewarded(Clone)`, `BannerBottom(Clone)`
  ở DontDestroyOnLoad; đóng bằng `Button.onClick` của `MaxInterstitialCloseButton`, rewarded bấm `MaxRewardButton` rồi
  `MaxRewardedCloseButton`. Có canvas `BannerBottom(Clone)` là banner đang hiện.

- **Kịch bản báo game treo mà chơi tay thì không**: thao tác đặt sau một số giây cố định rơi vào lúc nút, cửa sổ chưa hiện. Chờ chính thứ sắp
  chạm: `TapAsync(target, ct)`, `WaitForComponentAsync`. Không chạm lặp theo toạ độ cho tới khi trúng: nó che việc chạm hụt, và màn
  vừa đóng thì cú chạm kế trúng nút của màn bên dưới. *Đã sai hai lần:* bấm Cancel trước khi store mở; bấm nút nhận thưởng lúc game còn giấu nó.
- **Kiểm đường thanh toán hỏng của Unity IAP**: cheat mua của game thường trả thành công ngay, không đi qua đường hỏng, nên tắt cheat cho
  ca này. Cửa sổ Fake Store trong Editor vẽ bằng IMGUI, không chạm được qua EventSystem: chờ
  `WaitForComponentAsync("UIFakeStoreWindow", ct)` rồi `Call(store, "OnCancelClicked")`. Xếp ca này cuối kịch bản.
- **Runner hết giờ, `LOG` chỉ có `OperationCanceledException`**: script chờ một thứ không bao giờ tới. Đọc dòng `dừng ở bước` ngay trên
  exception; script thiếu `Step` trước vòng chờ tự viết thì chỉ thấy bước trước đó. Hay gặp nhất là đường tắt vào trạng thái của dự án
  bám vào UI (nút menu) mà luồng boot đã đổi, game tự vào thẳng màn chơi. *Đã sai một lần:* ba phiên Play hết giờ mới biết probe chờ
  nút menu không còn tồn tại.
- **`SortTies` báo cặp mà nhìn không thấy lỗi**: phần chồng đo theo `Renderer.bounds`, gồm viền trong suốt; hai vật cùng màu ở chỗ chồng
  cũng không ai thấy. Danh sách là ứng viên: chốt bằng `FrameSheet.CompareAsync` với order **đảo ngược** (cho bằng nhau có thể ngã đúng phía
  không lỗi). Vật chỉ chồng khi trượt tới thì gọi `Report` ở lúc nó chồng. Camera phải nhìn dọc trục z; Canvas không quét.
- **Eval hay rớt ngay sau khi vào Play** ("domain reloading" hay chưa có kết quả): runner thử lại tới 10 lần. Script có tác dụng phụ trước
  `PlayProbe.Run` (ghi file, đổi state) thì phải chịu được chạy hai lần.
- **Lệnh Unity CLI đổi cài đặt Editor ghi vào file của project**: override Run In Background nằm trong
  `ProjectSettings/Packages/com.unity.pipeline/EditorPipelineConfig.json`. *Đã sai một lần:* runner bật mà không trả, file hiện trong
  `git status` của dự án sau mỗi lần đo. Runner trả lại bằng `trap … EXIT`; thêm lệnh cài đặt mới thì trả lại cùng chỗ. Giá trị đã về
  như cũ mà file vẫn hiện trong `git status`: Unity ghi lại nó với xuống dòng LF. Runner chép lại bản trước khi chạy khi hai bản chỉ khác
  xuống dòng; khác giá trị thì giữ bản Unity ghi và in một dòng báo. Trong lượt chạy file mang giá trị tạm: ai stage lúc đó (app git bấm
  *Stage all*) thì index giữ giá trị tạm dù đĩa đã trả về. Cuối lượt runner báo khi file đang nằm trong index: soát `git diff --cached`, bỏ
  stage file đó nếu là giá trị tạm.
- **Scene đang mở có thay đổi chưa lưu**: Editor hỏi lưu khi vào Play hay khi chạy test và đứng chờ hộp thoại; CLI chỉ thấy timeout,
  `unity status` báo `unreachable`. Lưu hoặc bỏ thay đổi trước khi chạy.
- **Đúng ở Game view, lệch trên máy thật**: Game view không có tai thỏ, thanh home. Khối neo theo vùng an toàn chỉ lộ lệch trên Simulator
  với máy có inset; kiểm cả hai trước khi build.
- **Ảnh Inspector chỉ có thanh tab, thân trống**: Inspector dựng lại ở lượt cập nhật kế, mà Editor không focus thì lượt đó chưa tới. Trong
  một eval: nhớ `Selection.objects`, chọn object, `ActiveEditorTracker.sharedTracker.ForceRebuild()`,
  `PlayProbe.Call(inspector, "RebuildContentsContainers")`, `WindowShot.Save`, trả lại selection. Đo được với cửa sổ Inspector đang dock, có
  khối Odin; cửa sổ mở bằng `EditorUtility.OpenPropertyEditor` vẫn trống dù đã gọi `RebuildContentsContainers`.
- **`WindowProbe.Click` báo 0 nút ngay sau khi mở cửa sổ hay đổi tab, danh sách kèm theo chỉ có khung**: nội dung nạp nền (tiến trình con,
  async) chưa về trong cùng eval. Mở ở một eval, bấm ở eval sau. Cửa sổ nhớ tab trong `EditorPrefs` thì ghi giá trị cũ rồi trả lại.
- **`FindObjectsByType` mỗi frame cấp phát**: trong script đo GC, gom danh sách một lần lúc vào level.
- **`Time.captureFramerate` còn khoá sau khi script tự đặt**: `PlayProbe.Run` không trả về 0; script đặt thì tự trả, hoặc dùng
  `FeelTraceRecorder`, `FrameRecorder` (tự trả về giá trị trước đó ở mọi đường ra).
- **Lệnh gọi ngay sau một lần đổi trạng thái không có tác dụng, trông như tính năng hỏng**: trên màn trạng thái đã đổi mà cờ chặn của hệ
  còn bật thêm một quãng (cờ "đã kết thúc" tắt muộn hơn một giây), lệnh bị bỏ qua im lặng. Chờ đúng cờ mà caller thật của game chờ bằng
  `UniTask.WaitUntil`, không chờ số giây. *Đã sai một lần.*

## Tìm chữ viết cứng, không qua bảng dịch

Đọc prefab hay grep code đều sót: chữ có thể đến từ asset config, từ code ghép chuỗi, từ scene. `LocalizationProbe`
(`LocalizationAudit.md`) đọc thẳng thứ đang hiện. Chữ của mọi màn trong build, kể cả màn chưa mở: `TextInventory`.

## Kiểm thử

`StateLog` kiểm bằng chạy thật: probe một vật Spine nối nhiều clip in đúng thứ tự clip, mỗi đổi một dòng, mốc `Note`
xen đúng chỗ; chuỗi có vị trí thì ra mỗi frame một dòng (lý do câu "không gồm vị trí" ở bảng API).

`Tests/EditMode/ProbeTests.cs`: `Field`, `Call`, `SetField` với private khai trên base, tên không có thì ném; field ghi hai lần về đúng giá trị
đầu cả khi body ném lẫn khi xong; `SecondsUntilAsync` điều kiện đúng sẵn thì trả 0; `Shrink` lấy trung bình trong vùng
cắt; `Compose` đặt ảnh 0 trên trái theo hàng; `TextDump.Active` xếp theo đường dẫn, bỏ chữ tắt, object tắt, đường dẫn trong `skipPaths`; `Dump` tính bounds trong hệ toạ độ root và đánh dấu object tắt.

Runner kiểm bằng chạy thật: trace quay qua `playrun.sh` khớp 0 chênh với trace cùng chữ ký quay bằng runner trước nó; một probe vào
level, tap, chụp bốn ảnh ghép một sheet, đọc field private, in kết quả ba dòng. `--cmd` kiểm bằng chạy thật: một kịch bản quét ba cảnh ra cùng mọi số đếm với lượt vào–thoát Play bằng tay; lệnh con trả 3 thì runner trả 3.
Trên `com.unity.pipeline` 1.0.1, đường script, `SIZES`, chọn sai máy, script lỗi compile đều chạy lại đúng; trên 0.9.0-exp.1,
đường script, `SIZES`, `--cmd` rơi về lệnh và cờ cũ, chạy đúng. `ScreenBox` và `SIZES` kiểm cùng một lần chạy hai cỡ:
khung sprite và ô chữ world khớp số tự tính bằng `WorldToScreenPoint`, rect UI Overlay co theo cỡ màn, Game view về cỡ cũ, `git status`
của dự án sạch. `SimulatorDevice` và `DEVICES` kiểm bằng một máy đo từ ảnh chụp: ảnh Simulator trùng ảnh máy theo từng dải màu ở
mọi khối neo mép trên; tên máy sai thì runner dừng và in danh sách; tên trần chọn đúng máy mẫu; view Play về Game view sau lần chạy.
`Press`, `Release`, `HitAt` kiểm bằng chạy thật: một probe giữ–nhả vùng phủ của popup (giữ, chạm nhanh, ngón thứ hai, tắt giữa lúc mờ,
giữ trên nút) ra cùng object nhận, cùng hit và cùng trạng thái lúc mờ hẳn, lúc hiện lại với bản viết tay bằng `RaycastAll`, `ExecuteEvents` trước đó.
`WaitForComponentAsync`, `SettleAsync`, `TapAsync(target)` kiểm bằng chạy thật: một kịch bản lướt trang, mua hàng, mở màn đè lên ra cùng trạng thái,
cùng điểm đầu cuối, cùng số frame đi ngược với bản viết tay trước đó; `Settle` có test EditMode trên mẫu tính tay (vọt quá đích, rung dưới dung sai, đứng yên).
Thử lại khi quá giờ và dòng báo stage kiểm bằng `unity` giả: 504 một lần thì đặt lại rồi vào Play; 504 mãi thì gọi 3 lần, mã thoát 1, không vào Play;
file stage với giá trị tạm thì in dòng báo, không stage thì im; file ra không kèm cờ thì dừng sau 30 giây, file ghi dần mỗi 10 giây thì chờ tiếp tới khi có cờ.
`PixelAsync` và nhãn bước trong `LOG` kiểm bằng chạy thật: một probe năm ca trên sprite đổi màu qua property block ra cùng số với bản viết tay bằng `CaptureScreenshotAsTexture`, `logMessageReceived` trước đó; lỗi cố ý ở ca cuối mang đúng nhãn ca cuối.
`SetField`, `SecondsUntilAsync` kiểm bằng chạy thật: hai kịch bản đo chu kỳ và nhịp nhún viết lại bằng chúng ra số giây lệch tối đa một frame so với bản tự viết
reflection và vòng chờ; bốn field đổi trong lượt chạy (hai trên component, hai trên config) về đúng giá trị cũ khi có cờ `.done`.
`SignalMeter` có test EditMode trên sóng tính tay (kênh tối đi, kênh trễ, kênh đứng yên); chạy thật trên hai hiệu ứng nhịp (sprite, UI) ra cùng đỉnh, số nhịp, lệch pha với hai vòng lấy mẫu viết tay trước đó, độ dài hơn đúng một frame (vòng viết tay dò lúc bắt đầu ở `Update`, trước khi tween ghi ở `LateUpdate`).
`WindowShot` kiểm bằng chạy thật trên Unity 6000.0, Direct3D 11: ảnh một cửa sổ IMGUI trùng từng pixel với bản chụp viết tay trước đó (lệch 0
trên 760×420; so với bản lật ngược thì lệch 75 nghìn pixel), Inspector có khối Odin ra đủ field, cửa sổ nằm sau tab khác bị từ chối; `ProbeTests.WindowShot_PreservesExactSrgbColor` kiểm giữ đúng byte sRGB `#383838` trong project Linear ColorSpace; `WindowShot_SettlesTransitions_AndRestoresInlineStyle` kiểm chụp đúng màu đích sau khi đổi màu có transition 0.5 s (đối chứng `settleTransitions: false` bắt màu cũ) và trả lại `transitionDuration`.
`WindowProbe.CutTexts`, `Layout` kiểm bằng `ProbeTests.WindowProbe_CutTexts_FindsTheLinePushedOutOfAFixedRow` (dòng bị đẩy khỏi hàng cao cố
định ra đúng một chữ, hàng vừa khung và hàng cuộn khỏi `ScrollView` không ra) và chạy thật trên Unity 6000.3: năm hàng khác `flex-grow`,
`flex-shrink`, `align-items` ra cùng mọi số với bản in `layout` viết tay trước đó; bốn trang cửa sổ thật ở rộng 1500 và 900 không báo nhầm chữ nào.
`TextDump`, `ShootAsync`, `VARS` kiểm bằng chạy thật: một kịch bản mở 35 màn ra cùng 585 dòng chữ với bản viết tay trước đó, chỉ lệch
đồng hồ; màn tĩnh trùng ảnh 0,00% nên dấu `U+2060` không làm lệch bố cục; một chữ viết cứng cài thêm bị in ra. `VARS` thiếu hay sai tên:
mã thoát 1, Editor không vào Play.
`SortTies` có test EditMode: hai group cùng order chồng nhau ra một cặp; khác order, khác z ở ngoài cùng, chồng dưới ngưỡng, sprite trong suốt thì
không; trong một group khác z vẫn ra cặp. `SortTies`, `CompareAsync`, `Crop` chạy thật trên một bàn có vật trượt dưới hàng trên: cho mọi hàng
cùng order thì báo cặp hàng ~ hàng, order đúng thì không; ảnh đảo order cho cùng kết quả với bản chụp viết tay trước đó.
`PrefsSnapshot` kiểm ngoài Play: chụp, đổi một key, thêm key int và float, trả — key đổi về giá trị cũ, key thêm bị xoá, còn lệch 0.
Trong runner: một lượt vào Play từ scene đầu, ghi một key thử rồi thoát — `prefs: trả 10 key, xoá 1 key mới, còn lệch 0` (game boot đổi
10 key), key thử không còn; hai `LogError` đặt ở `Application.quitting` và `exitCancellationToken` hiện ở `EXIT`, không ở `LOG`.

`CostMeter` có test EditMode (`CostMeterTests.cs`): đếm đúng 0 và 3 lần cấp phát, cộng đúng bộ nhớ native, managed, GPU kể cả field ở base, tách marker khỏi
toàn phần và nêu marker không có mẫu. Chạy thật trên một mô phỏng hạt: cùng ms, cùng số lần cấp phát với script viết tay nó thay; bộ nhớ hơn 4 KB vì script cũ bỏ sót `NativeList`.

## Mở rộng sau

- Ghép ảnh kèm nhãn frame, nếu đọc lưới theo thứ tự không đủ.
