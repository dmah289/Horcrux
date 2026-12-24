# compile-check — kinh nghiệm

### File cấu hình dự án đổi sau verify mà task không chạm
`2026-12` · vấp 1 · đã đo · đúng với package có script `[InitializeOnLoad]` tự thêm define (Nice Vibrations, Odin Validator, nhiều SDK)
**Thấy:** sau `verify.sh`, `ProjectSettings.asset` đổi một dòng define của nền không phải target đang mở; task không chạm cấu hình. **Vì:** recompile nạp lại domain; script `[InitializeOnLoad]` ghi define vào `EditorUserBuildSettings.selectedBuildTargetGroup` (nền đang chọn ở cửa sổ Build), không phải target đang build; nền vừa được chọn thì define đó chưa từng commit.
**Làm:** commit theo pathspec, không mang file đó; báo developer script nào, nền nào, mtime khớp lượt verify. Revert vô ích vì lần nạp sau ghi lại: developer chọn commit define hay chọn lại nền.

### Công cụ ngoài đổi câu báo, tên lệnh hay định dạng, script bọc nó không lỗi mà ra kết quả sai
`2026-12` · vấp 3 · đã đo · đúng với script gọi lệnh, nhận tình huống bằng câu chữ của CLI, bỏ output bằng `>/dev/null 2>&1`, hoặc đọc file do chương trình khác ghi
**Thấy:** một nhánh xử lý có trong tài liệu (chạy lại khi quá hạn) không bao giờ vào, hoặc bộ đọc đếm một lỗi thành nhiều, xếp dòng vào sai loại; không lỗi nào báo. **Vì:** nhánh so câu chữ của CLI, bản mới viết câu khác (`timed out` thành `did not complete within`); file do chương trình khác ghi thêm loại dòng mới, bộ đọc không giới hạn loại dòng nên đọc luôn. Lần 2 và 3 (một lần nâng, vấp riêng trên hai máy): gói điều khiển Editor lên bản 1.0 bỏ `script eval_file` (thành `script eval --file`), đổi cờ `--enable` thành `--enabled` và thôi bọc kết quả trong `"success": true`; lệnh sai tên trả mã 2 nhưng script không xem mã thoát. Script chạy đo trong Play gọi tên cũ ở chín chỗ, vẫn vào–thoát Play bình thường, thử lại mười lần rồi báo "script không chạy"; bước sai tên cờ không báo gì; nhánh chọn máy luôn kết luận không thấy máy. Không ai biết tới khi gõ tay lệnh đó.
**Làm:** lời gọi công cụ ngoài gom về một hàm, thành hay hỏng xét bằng mã thoát; script đọc đầu ra của công cụ ngoài ưu tiên mã lỗi, trường có cấu trúc; buộc so câu chữ thì giữ nguyên văn câu thật làm ca kiểm; đọc file nhiều loại dòng thì chỉ nhận loại đã biết. Nâng bản công cụ ngoài thì đọc mục *Removed* của changelog, grep tên lệnh bị bỏ, chạy tay mỗi lệnh script gọi một lần và xem mã thoát (gói điều khiển Editor: 2 là sai tên lệnh, tên cờ; 6 là lệnh chạy mà lỗi). Lệnh không tồn tại thì dừng ngay, không thử lại; cần đỡ cả hai bản thì thử lệnh mới, gặp mã 2 mới gọi lệnh cũ.

### Cần chạy test mà Editor không mở project
`2026-10` · vấp 1 · đã đo · đúng với Editor không mở project đó
**Thấy:** cần kết quả test PlayMode hay EditMode nhưng không có Editor nào mở project, CLI và MCP không có gì để nối. **Vì:** test runner chạy trong Editor; Editor đang mở thì khoá project (`Temp/UnityLockfile`), nên chạy batchmode song song sẽ hỏng.
**Làm:** kiểm không có `Unity.exe` nào mở project, rồi chạy nền `Unity.exe -batchmode -projectPath <p> -runTests -testPlatform <PlayMode|EditMode> -testFilter <lớp test> -testResults <xml> -logFile <log>` (vài phút vì compile và ILPP); đọc `test-run` total/passed/failed, `test-case` `result`, `failure/message` trong XML. Editor đang mở thì PlayMode do developer chạy (`compile-check` › Luật).

### Assembly test vừa thêm reference vẫn báo thiếu type khi build bằng dotnet
`2026-10` · vấp 1 · đã đo · đúng với Editor đóng, csproj chưa sinh lại
**Thấy:** asmdef test thêm reference (UniTask) mà `dotnet build` csproj cùng tên vẫn báo thiếu type. **Vì:** csproj ở gốc do Editor sinh và không vào git; asmdef đổi mà Editor chưa chạy thì csproj vẫn là bản cũ.
**Làm:** Editor mở thì để `verify.sh` Refresh (`compile-check` › Luật); Editor đóng thì tạm thêm `<Reference Include="UniTask"><HintPath>Library/ScriptAssemblies/UniTask.dll</HintPath></Reference>` vào csproj local, lần Editor sinh lại sẽ thay.

### Grep tên báo không còn caller mà xoá đi lại vỡ, hoặc ngược lại
`2026-10` · vấp 1 · đã đo
**Thấy:** grep tên type để tìm code chết báo sai hai chiều. **Vì:** extension method không gọi tên class ở call site · type trùng tên ở namespace khác làm grep dương tính giả.
**Làm:** chép csproj ra bản dự phòng, bỏ dòng `<Compile Include>` của ứng viên, build mọi csproj tham chiếu assembly đó: sạch mới là không caller trong code; lời gọi từ asset (`m_MethodName` của UnityEvent) và reflection vẫn phải grep riêng (`workflow` › Nghiệm thu).

### Verify xanh mà commit vừa làm có thể không compile
`2026-11` · vấp 1 · suy luận · đúng với nhiều phiên cùng sửa một checkout
**Thấy:** verify xanh, review phát hiện asmdef ở HEAD thiếu reference mà code mới cần (CS0012: đọc member của type có lớp cha ở assembly khác); dòng reference chỉ có trong working tree, do phiên khác thêm, chưa commit. **Vì:** verify build working tree, commit theo pathspec chỉ mang file của task; phần chưa commit của người khác che lỗi của bản commit.
**Làm:** trước khi báo xong, `git status` các file build (asmdef, csproj, `Packages/manifest.json`) có thay đổi chưa commit thì soát code mới có dựa vào nó không; có thì commit riêng đúng dòng đó và báo developer (`workflow` › tra cứu › Git).

### Test EditMode `Assert.AreSame` hai Object Unity đỏ dù cùng một asset
`2026-12` · vấp 1 · đã đo · đúng với object lấy lại qua property của engine (`renderer.sharedMaterial`) sau khi tạo asset
**Thấy:** `AreSame(source, renderer.sharedMaterial)` đỏ, thông báo in hai tên giống nhau; `GetInstanceID()` hai bên bằng nhau. **Vì:** engine có thể trả wrapper C# khác cho cùng object native; `AreSame` so tham chiếu C#.
**Làm:** so Object Unity bằng `AreEqual` trên `GetInstanceID()` (hoặc `==` của Unity), không `AreSame`.

### Test chạy ngay sau một lần recompile lỗi vẫn xanh hoặc đỏ như code cũ
`2026-12` · vấp 1 · đã đo · đúng với gọi `script recompile` rồi `test run` bằng tay, không qua `verify.sh`
**Thấy:** recompile báo lỗi biên dịch ở assembly test, `test run` kế tiếp vẫn chạy và trả kết quả: thiếu test vừa thêm, đỏ ở luật vừa sửa. **Vì:** biên dịch hỏng thì Editor giữ assembly cũ đang nạp, Test Runner chạy trên đó, không báo gì.
**Làm:** chỉ chạy test khi recompile trả `failed: false`, rồi so số test với lượt trước. Lượt đối chứng (cố ý làm hỏng code) càng phải soát: đỏ vì không biên dịch hay xanh vì assembly cũ đều không chứng minh gì.

### Cài package công cụ cho agent xong, Editor báo đang chờ nạp mãi, lệnh nào cũng không tới
`2026-12` · vấp 1 · đã đo · đúng với `unity pipeline install` lấy bản mới nhất; gặp ở `com.unity.pipeline` 1.2.0 trên 6000.3.10f1
**Thấy:** `unity status` đứng ở `STATUS_PIPELINE_LOAD_PENDING`, trông như Editor không focus; `Library/ScriptAssemblies` thiếu `Unity.Pipeline.Editor.dll`. **Vì:** bản mới nhất gọi API mà bản Editor này chưa mở, package không compile nên cả dự án đỏ. **Làm:** đọc lỗi compile trong `Library/Bee/tundra.log.json` trước khi đụng cửa sổ Editor (`Editor.log` dùng chung với Editor khác đang mở, dễ đọc nhầm); hạ về bản đã chạy trên Editor gần nhất (1.0.1), ghim đúng số đó.
