# editor-first — kinh nghiệm

### `m_LocalPosition` trong YAML đổi mà không ai chỉnh vị trí
`2026-10` · vấp 1 · đã đo
**Thấy:** diff YAML prefab lệch `m_LocalPosition` dù không ai sửa vị trí. **Vì:** `PositionConstraint` đang bật làm Unity serialize giá trị đánh giá lúc lưu thay vì giá trị authoring.
**Làm:** vẫn giữ `m_LocalPosition` trong diff; thấy lệch ở object bật constraint thì soát constraint trước khi coi là sửa thật.

### Dời một nhánh con từ prefab ra scene tưởng phải mổ YAML
`2026-11` · vấp 1 · đã đo
**Thấy:** cần tách nhánh con khỏi prefab sang scene mà vẫn giữ anchor, size và ref nội bộ. **Vì:** `Object.Instantiate(prefabAsset.transform.Find(path).gameObject, parent, false)` tạo bản sao độc lập nhưng giữ nguyên ref nội bộ trong nhánh.
**Làm:** instantiate như trên, bỏ `"(Clone)"`, đặt sibling index, lưu scene; sau đó `LoadPrefabContents` → xoá nhánh cũ → `SaveAsPrefabAsset` và kiểm `GetObjectOverrides` / `GetAddedGameObjects` bằng 0.

### Tool Editor vẽ lại hoãn trông như không chạy
`2026-11` · vấp 1 · đã đo · đúng với Editor điều khiển qua MCP lúc không focus
**Thấy:** mở scene bằng script thấy object do tool vẽ vẫn ở mặc định prefab. **Vì:** `EditorApplication.delayCall` không xả hàng khi Editor mất focus (dù bật auto-tick).
**Làm:** đọc `EditorApplication.delayCall.GetInvocationList()`; muốn kiểm hình vẽ thì gọi thẳng API vẽ của tool, không invoke cả hàng.

### Tool nhập ghi theo bản xem trước dựng từ lúc nạp file
`2026-11` · vấp 1 · suy luận · đúng với tool xem trước rồi mới ghi
**Thấy:** cửa sổ dock mở lâu, ai đó sửa asset đích hay Ctrl+Z rồi bấm Nhập thì tool ghi đè theo bản xem trước cũ. **Vì:** asset đích đổi được trong lúc cửa sổ đang mở.
**Làm:** dựng và kiểm lại dữ liệu ngay trước bước ghi, lấy số hộp thoại từ bản vừa dựng (`editor-first` › Import/export).

### Agent khuyên bỏ vài dòng, người duyệt vẫn duyệt đủ cả form
`2026-12` · vấp 1 · đã đo · đúng với form nhiều dòng có nút duyệt hàng loạt
**Thấy:** agent nêu trong chat các dòng sai nên bỏ, nhưng người duyệt bấm duyệt hàng loạt trên form làm dòng sai vẫn vào kho. **Vì:** lời khuyên nằm ở chat tách rời form, không có cờ trên dữ liệu dòng để chặn nút hàng loạt.
**Làm:** ghi cảnh báo/câu sửa gợi ý thẳng vào dữ liệu dòng để đưa lên đầu form và loại khỏi nút duyệt hàng loạt; ô tự do ghi "không rõ / có thể…" không được nhận như khẳng định.

### Dòng dữ liệu đầu file biến mất không báo
`2026-11` · vấp 1 · suy luận
**Thấy:** dòng dữ liệu đầu gõ lỗi (`5a`, trống) bị parser nuốt mất không báo. **Vì:** parser đoán tiêu đề theo kiểu "ô đầu không phải số".
**Làm:** chỉ coi là tiêu đề khi khớp đúng nhãn cột (bỏ hoa thường/khoảng trắng); còn lại là dữ liệu, lỗi thì báo kèm số dòng (`editor-first` › Import/export).

### Tool kiểm dữ liệu báo nhẹ hơn hậu quả thật trong game
`2026-11` · vấp 1 · suy luận
**Thấy:** tool chỉ cảnh báo nhẹ trong khi runtime từ chối hẳn dữ liệu đó. **Vì:** tool tự viết lại luật kiểm khác hàm runtime dùng.
**Làm:** tách hàm thuần dùng chung cho cả runtime và tool, đặt mức báo theo đúng hậu quả trong game (`code-design` › Bất biến).

### Đổi hoa thường tên thư mục nguồn: git không thấy, tool sinh asset xoá nhầm
`2026-11` · vấp 1 · đã đo · đúng với Windows, macOS (ổ không phân biệt hoa thường)
**Thấy:** đổi `foo bar` → `Foo Bar` thì `git status` sạch, còn tool sinh asset xoá nhầm atlas như mồ côi. **Vì:** `core.ignorecase=true` che git, còn tool kiểm `File.Exists` không phân biệt hoa thường nhưng lọc tập giữ bằng ordinal.
**Làm:** ghi git qua index tạm với `-c core.ignorecase=false rm -r --cached <tên cũ>` rồi soát `ls-tree`; trong tool so đường dẫn bằng `StringComparer.OrdinalIgnoreCase` (`editor-first` › Import/export).

### Diff scene hay prefab có `m_Mesh: {fileID: 0}` override trên MeshFilter không ai chỉnh
`2026-11` · vấp 1 · đã đo · đúng với spine-unity, skeleton nằm trong prefab lồng
**Thấy:** lưu scene phát sinh override `m_Mesh` trên `MeshFilter` của skeleton Spine lồng. **Vì:** `SkeletonRenderer` gán mesh tạm ngoài Play làm Unity ghi chênh với prefab nguồn.
**Làm:** đọc diff sau khi lưu và gỡ khối override `m_Mesh` khỏi YAML.

### Soát prefab, scene bằng đọc YAML sót, bằng eval thì hết giờ hay không thấy type
`2026-12` · vấp 1 · đã đo · đúng với MCP `script_eval`
**Thấy:** grep YAML sót prefab lồng/override; `script_eval` mở scene quá hạn 30 s hoặc vướng CS0122 ở type `internal`. **Vì:** YAML chưa áp override, scene nặng nạp lâu và eval biên dịch ở assembly riêng.
**Làm:** nạp asset qua eval với `timeout: 120`, lọc type `internal` qua interface/type public; phép soát lặp lại viết thành test EditMode.

### Eval đọc JSON ra object rỗng
`2026-11` · vấp 1 · đã đo · đúng với `script eval` của `com.unity.pipeline` 1.0
**Thấy:** `JsonUtility.FromJson<T>` với class `[Serializable]` khai trong eval trả toàn giá trị mặc định. **Vì:** class trong eval biên dịch thành nested type mà `JsonUtility` bỏ qua.
**Làm:** đặt DTO trong assembly của tool (hoặc tách một lần bằng regex).

### Scene vừa lưu có thêm object gốc lạ mang tên object của một test EditMode
`2026-12` · vấp 1 · đã đo · đúng với test EditMode gọi API có ghi Undo trên object tạm
**Thấy:** test đã `DestroyImmediate` trong `finally` nhưng sau khi chạy object tạm vẫn mọc ở gốc scene đang mở (`isDirty` false) và dính vào lần lưu kế. **Vì:** Test Runner hoàn tác Undo sau lượt chạy nên dựng lại object.
**Làm:** gọi `Undo.ClearUndo` trên object tạm trước khi huỷ; sau khi chạy test thì nạp lại scene từ đĩa trước khi sửa/lưu.

### Test hay tool quét mọi scene xanh mà sót scene có lỗi
`2026-12` · vấp 1 · đã đo · đúng với dự án nạp scene qua Addressables hay bundle
**Thấy:** phép quét scene chỉ kiểm scene boot, bỏ lọt lỗi ở các scene gameplay. **Vì:** lấy danh sách từ `EditorBuildSettings.scenes` không chứa scene nạp qua Addressables.
**Làm:** quét bằng `FindAssets("t:Scene", <thư mục game>)` và đối chứng báo cáo có đủ tên từng scene.

### Cấu hình trong repo đúng mà bản từ hệ build ngoài chạy như một cấu hình khác
`2026-12` · vấp 1 · đã đo · đúng với hệ build tự gán `PlayerSettings` trước khi gọi `BuildPlayer`
**Thấy:** logo splash không hiện ở bản tải về dù commit của tag build bật splash; soát asset, atlas, nhánh git đều không ra. **Vì:** hệ build tắt cờ trong lúc chạy, không để dấu nào trong repo.
**Làm:** đọc giá trị đã đóng gói trước khi soát repo, so ba bên: gói cài · commit của tag · bản build thử cùng cấu hình. Splash nằm ở `assets/bin/Data/globalgamemanagers`: ngay sau màu nền (4 float) là hai byte `show`, `showUnityLogo` (Unity 6000.0). Cần đè lại thì `IPreprocessBuildWithReport` với `callbackOrder` lớn nhất thắng cả giá trị gán trước build lẫn hook khác.

### Cờ đóng gói đã đúng mà màn khởi động trên máy vẫn phải làm lại
`2026-12` · vấp 1 · suy luận · đúng với màn khởi động, splash trên Android
**Thấy:** bản sửa splash nghiệm thu bằng cờ trong bản build thử, đã commit; developer mở trên máy thật thấy nền đen lúc mới mở app nên phải bỏ và đổi cách. **Vì:** khởi động là chuỗi nhiều chặng của hệ điều hành rồi engine; cờ chỉ cho biết một chặng có chạy, không cho biết chỗ nối trông ra sao.
**Làm:** quay màn hình máy thật từ lúc chạm icon tới scene đầu rồi soát từng chặng trước khi chốt cách; nhiều cách cùng ra logo thì bày hình ở từng chặng để chọn (`editor-first` › tra cứu › Màn splash).
