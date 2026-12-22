# editor-first — kinh nghiệm

### `m_LocalPosition` trong YAML đổi mà không ai chỉnh vị trí
`2026-10` · vấp 1 · đã đo
**Thấy:** so YAML prefab giữa hai mốc thấy `m_LocalPosition` lệch dù không ai chỉnh vị trí. **Vì:** object có `PositionConstraint` bật thì `m_LocalPosition` serialize giá trị constraint đánh giá lúc lưu, không phải giá trị authoring.
**Làm:** khi so prefab vẫn giữ `m_LocalPosition` trong diff; lệch ở object có constraint bật thì đọc là giá trị đánh giá, soát constraint trước khi coi là thay đổi thật.

### Dời một nhánh con từ prefab ra scene tưởng phải mổ YAML
`2026-11` · vấp 1 · đã đo
**Thấy:** cần đưa một nhánh con của prefab sang scene, giữ anchor, size và ref nội bộ giữa các object trong nhánh. **Vì:** `Object.Instantiate(prefabAsset.transform.Find(path).gameObject, parent, false)` cho bản sao không link prefab mà ref trong nhánh vẫn trỏ nội bộ.
**Làm:** instantiate như trên, đổi `name` bỏ "(Clone)", đặt sibling index, lưu scene; rồi `LoadPrefabContents` → xoá nhánh cũ → `SaveAsPrefabAsset`. Kiểm `GetObjectOverrides` và `GetAddedGameObjects` của instance prefab trong scene bằng 0, scene không còn fileID cũ.

### Tool Editor vẽ lại hoãn trông như không chạy
`2026-11` · vấp 1 · đã đo · đúng với Editor điều khiển qua MCP lúc không focus
**Thấy:** mở scene bằng script, object do tool Editor vẽ lại vẫn ở trạng thái mặc định của prefab — trông như tool hỏng. **Vì:** `EditorApplication.delayCall` xếp hàng mà không chạy khi Editor không focus, kể cả đã bật auto-tick; developer dùng Editor có focus thì hàng chạy bình thường.
**Làm:** trước khi kết luận, đọc `EditorApplication.delayCall.GetInvocationList()`; muốn kiểm hình vẽ thì gọi thẳng API vẽ của tool, không invoke cả hàng vì trong đó có callback của hệ khác.

### Tool nhập ghi theo bản xem trước dựng từ lúc nạp file
`2026-11` · vấp 1 · suy luận · đúng với tool xem trước rồi mới ghi
**Thấy:** bản xem trước (id, số lượng, hộp thoại xác nhận) dựng lúc nạp file; cửa sổ để dock, ai đó sửa asset đích hay Ctrl+Z rồi bấm Nhập — tool ghi theo bản cũ, phép kiểm khớp số bị bỏ qua. **Vì:** asset đích đổi được trong lúc cửa sổ mở; bản xem trước chỉ đúng ở lúc dựng.
**Làm:** dựng lại và kiểm lại ngay trước khi ghi, lỗi thì dừng; hộp thoại lấy số từ bản vừa dựng (`editor-first` › Import/export).

### Dòng dữ liệu đầu file biến mất không báo
`2026-11` · vấp 1 · suy luận
**Thấy:** parser coi dòng đầu "không đọc được số" là tiêu đề; dòng dữ liệu đầu gõ sai (`5a`, ô trống) bị bỏ im lặng, tổng ít đi một. **Vì:** đoán tiêu đề theo "không hợp lệ" biến lỗi dữ liệu thành tiêu đề.
**Làm:** nhận tiêu đề chỉ khi ô đầu khớp đúng nhãn (bỏ hoa thường, khoảng trắng ngoài); còn lại là dữ liệu, sai thì báo lỗi kèm số dòng (`editor-first` › Import/export).

### Tool kiểm dữ liệu báo nhẹ hơn hậu quả thật trong game
`2026-11` · vấp 1 · suy luận
**Thấy:** tool đếm ảnh theo một field, cảnh báo "game lặp ảnh"; game quyết bằng hàm khác (lấy max hai field) và từ chối hẳn khi 0. **Vì:** tool tự viết lại luật của game: hai nguồn cho một luật, lệch không gì báo.
**Làm:** tool gọi đúng hàm game dùng để quyết, tách thành hàm thuần dùng chung nếu game giữ riêng; mức báo (lỗi, cảnh báo) theo hậu quả trong game (`horcrux.md` NT6; `code-design` › Bất biến).

### Đổi hoa thường tên thư mục nguồn: git không thấy, tool sinh asset xoá nhầm
`2026-11` · vấp 1 · đã đo · đúng với Windows, macOS (ổ không phân biệt hoa thường)
**Thấy:** đổi `foo bar` → `Foo Bar` thì `git status` sạch; chạy tool sinh asset theo tên thư mục thì asset sinh ra (atlas) bị xoá như mồ côi, entry vẫn trỏ guid đã mất. **Vì:** `core.ignorecase=true` nên git bỏ qua đổi hoa thường; tool thấy `File.Exists` đúng nên giữ file cũ, rồi so tập đường dẫn ordinal nên coi file đó không thuộc tập giữ.
**Làm:** git: `git rm -r --cached <tên cũ>` rồi `git add <tên mới>`; commit có pathspec đọc lại đĩa nên thêm lại tên cũ (hai bản trùng guid) hoặc báo "file alias" — dựng commit bằng `read-tree HEAD` trên index tạm, `-c core.ignorecase=false rm --cached <tên cũ>`, `write-tree`, `commit-tree`, rồi `ls-tree` soát không còn tên cũ. Tool so đường dẫn hay tên asset với tập giữ thì dùng `StringComparer.OrdinalIgnoreCase`, cùng cách ổ đĩa so (`editor-first` › Import/export).

### Diff scene hay prefab có `m_Mesh: {fileID: 0}` override trên MeshFilter không ai chỉnh
`2026-11` · vấp 1 · đã đo · đúng với spine-unity, skeleton nằm trong prefab lồng
**Thấy:** lưu scene sau một sửa không liên quan, diff thêm khối override `m_Mesh` của MeshFilter skeleton lồng. **Vì:** `SkeletonRenderer` chạy cả ngoài Play, gán mesh dựng tạm vào MeshFilter; lúc lưu Unity so với prefab nguồn và ghi chênh thành override.
**Làm:** sau khi lưu scene, prefab chứa skeleton lồng, đọc diff và gỡ khối override `m_Mesh` đó khỏi YAML (Spine dựng lại mesh lúc chạy).

### Soát prefab, scene bằng đọc YAML sót, bằng eval thì hết giờ hay không thấy type
`2026-12` · vấp 1 · đã đo · đúng với MCP `script_eval`
**Thấy:** grep, awk trên YAML bỏ sót component ở prefab lồng và override; eval mở scene additive bị cắt ở hạn 30 s mặc định; eval nhắc tới class `internal` của dự án báo CS0122. **Vì:** YAML không chứa giá trị đã áp override; scene nặng nạp quá hạn; eval biên dịch ở assembly riêng.
**Làm:** soát bằng eval nạp asset, `timeout: 120` khi mở scene; type internal thì lọc qua interface hay type public; soát sẽ lặp lại thì viết thành test EditMode duyệt prefab.

### Eval đọc JSON ra object rỗng
`2026-11` · vấp 1 · đã đo · đúng với `script eval` của `com.unity.pipeline` 1.0
**Thấy:** `JsonUtility.FromJson<T>` với class `[Serializable]` khai trong script eval trả object mà mọi field là mặc định, kèm cảnh báo CS0649; dòng dùng field ném `NullReferenceException`. **Vì:** class khai trong script eval là nested type của class script, `JsonUtility` không điền.
**Làm:** kiểu dữ liệu đọc từ JSON đặt trong assembly của tool, eval chỉ gọi hàm; đo một lần thì đọc bằng regex.

### Scene vừa lưu có thêm object gốc lạ mang tên object của một test EditMode
`2026-12` · vấp 1 · đã đo · đúng với test EditMode gọi API Editor có ghi Undo (`ComponentUtility.PasteComponentAsNew`, `Undo.*`) trên object tạm
**Thấy:** test xanh và đã `DestroyImmediate` object trong `finally`, mà sau lượt chạy object đó nằm ở gốc scene đang mở, `isDirty` vẫn false; lần lưu scene kế tiếp ghi luôn nó vào file. **Vì:** Test Runner hoàn tác Undo sau khi chạy, dựng lại object mà thao tác Undo đó từng chạm *(suy luận; chạy riêng test ấy thì lặp lại được)*.
**Làm:** trước khi lưu scene sau một lượt test, nạp lại scene từ đĩa rồi mới sửa, và đọc diff tìm object gốc mới. Test dùng API có ghi Undo thì `Undo.ClearUndo` object tạm trước khi huỷ.

### Test hay tool quét mọi scene xanh mà sót scene có lỗi
`2026-12` · vấp 1 · đã đo · đúng với dự án nạp scene qua Addressables hay bundle
**Thấy:** test soát ô config trong scene xanh; gỡ cố ý dữ liệu mà ba scene dùng thì chỉ một scene bị báo. **Vì:** danh sách lấy từ `EditorBuildSettings.scenes`, ở đó chỉ có scene boot; scene nạp qua Addressables không nằm trong đó. Đòi "quét được ít nhất một ô" vẫn qua nhờ scene boot.
**Làm:** lấy scene bằng `FindAssets("t:Scene", <thư mục của game>)`; lượt đối chứng gỡ dữ liệu của mọi scene phải quét, rồi soát báo cáo có đủ tên từng scene.

### Component `IInitializable` nổ NRE ở field tiêm dù scene còn component chính
`2026-12` · vấp 1 · đã đo · đúng với Unity, InitArgs (`*Initializer.cs.meta`)
**Thấy:** `Init()` không chạy, `git diff` scene mất component `*Initializer` (`HideFlags: 2`). **Vì:** bỏ `*Initializer.cs.meta` vào `.gitignore` (né diff `executionOrder`) làm Unity sinh GUID mới, đứt ref và gỡ component lúc lưu.
**Làm:** không ignore `.cs.meta`; khôi phục GUID cũ từ git và nạp lại scene.
