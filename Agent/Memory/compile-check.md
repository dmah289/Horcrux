# compile-check — kinh nghiệm

### File cấu hình dự án đổi sau verify mà task không chạm
`2026-12` · vấp 1 · đã đo · đúng với package có script `[InitializeOnLoad]` tự thêm define (Nice Vibrations, Odin Validator, nhiều SDK)
**Thấy:** sau `verify.sh`, `ProjectSettings.asset` đổi một dòng define của nền không phải target đang mở; task không chạm cấu hình. **Vì:** recompile nạp lại domain; script `[InitializeOnLoad]` ghi define vào `EditorUserBuildSettings.selectedBuildTargetGroup` (nền đang chọn ở cửa sổ Build), không phải target đang build; nền vừa được chọn thì define đó chưa từng commit.
**Làm:** commit theo pathspec, không mang file đó; báo developer script nào, nền nào, mtime khớp lượt verify. Revert vô ích vì lần nạp sau ghi lại: developer chọn commit define hay chọn lại nền.

### Cần chạy test mà Editor không mở project
`2026-10` · vấp 1 · đã đo · đúng với Editor không mở project đó
**Thấy:** cần kết quả test PlayMode hay EditMode nhưng không có Editor nào mở project, CLI và MCP không có gì để nối. **Vì:** test runner chạy trong Editor; Editor đang mở thì khoá project (`Temp/UnityLockfile`), nên chạy batchmode song song sẽ hỏng.
**Làm:** kiểm không có `Unity.exe` nào mở project, rồi chạy nền `Unity.exe -batchmode -projectPath <p> -runTests -testPlatform <PlayMode|EditMode> -testFilter <lớp test> -testResults <xml> -logFile <log>` (vài phút vì compile và ILPP); đọc `test-run` total/passed/failed, `test-case` `result`, `failure/message` trong XML. Editor đang mở thì PlayMode do developer chạy (`compile-check` › Tư tưởng).

### Assembly test vừa thêm reference vẫn báo thiếu type khi build bằng dotnet
`2026-10` · vấp 1 · đã đo · đúng với Editor đóng, csproj chưa sinh lại
**Thấy:** asmdef test thêm reference (UniTask) mà `dotnet build` csproj cùng tên vẫn báo thiếu type. **Vì:** csproj ở gốc do Editor sinh và không vào git; asmdef đổi mà Editor chưa chạy thì csproj vẫn là bản cũ.
**Làm:** Editor mở thì để `verify.sh` Refresh (`compile-check` › Tư tưởng); Editor đóng thì tạm thêm `<Reference Include="UniTask"><HintPath>Library/ScriptAssemblies/UniTask.dll</HintPath></Reference>` vào csproj local, lần Editor sinh lại sẽ thay.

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
**Làm:** chỉ chạy test khi recompile trả `failed: false`, rồi so số test với lượt trước. Lệnh trả hết giờ thì chưa biết gì: Editor còn biên dịch, đợi `EditorApplication.isCompiling` tắt và DLL trong `Library/ScriptAssemblies` mới hơn lần sửa cuối. Lượt đối chứng (cố ý làm hỏng code) càng phải soát: đỏ vì không biên dịch hay xanh vì assembly cũ đều không chứng minh gì.

### Cài package công cụ cho agent xong, Editor báo đang chờ nạp mãi, lệnh nào cũng không tới
`2026-12` · vấp 1 · đã đo · đúng với `unity pipeline install` lấy bản mới nhất; gặp ở `com.unity.pipeline` 1.2.0 trên 6000.3.10f1
**Thấy:** `unity status` đứng ở `STATUS_PIPELINE_LOAD_PENDING`, trông như Editor không focus; `Library/ScriptAssemblies` thiếu `Unity.Pipeline.Editor.dll`. **Vì:** bản mới nhất gọi API mà bản Editor này chưa mở, package không compile nên cả dự án đỏ. **Làm:** đọc lỗi compile trong `Library/Bee/tundra.log.json` trước khi đụng cửa sổ Editor (`Editor.log` dùng chung với Editor khác đang mở, dễ đọc nhầm); hạ về bản đã chạy trên Editor gần nhất (1.0.1), ghim đúng số đó.

### Lượt test báo pass hết nhưng số test ít hơn hẳn lượt trước, hoặc gửi lại sau khi hết giờ thì chậm gấp mấy lần
`2026-12` · vấp 1 · đã đo · đúng với gọi `test run`, `test cancel` của `com.unity.pipeline` bằng tay hay qua MCP, không qua `verify.sh`
**Thấy:** `test run` hết hạn, gửi lại thì trả `success`, 92 kết quả đều pass, trong khi `summary.total` ghi 430. **Vì:** hết hạn và `test cancel` chỉ bỏ nơi nhận kết quả, lượt trong Editor vẫn chạy; lượt gửi sau chen vào và nhận phần đuôi của lượt trước. Editor chạy lệnh CLI lần lượt sau một khoá nên trong lúc `test run` đứng chờ, lệnh hỏi tiến độ và lệnh huỷ cũng không tới nơi.
**Làm:** chạy test qua `verify.sh` hay `run_editmode.py`: gửi kiểu không chờ, canh số test đã xong, huỷ bằng `TestRunnerApi.CancelTestRun`. Buộc gọi tay thì chờ Editor hết lượt cũ rồi mới gửi, và so số kết quả với `summary.total` trước khi tin chữ pass.

### Phép canh mới xanh trong selftest, chạy với chương trình thật thì chưa lần nào có tác dụng
`2026-12` · vấp 1 · đã đo · đúng với selftest dùng bản giả của một chương trình ngoài (Editor, CLI, server)
**Thấy:** phép canh lượt test treo qua mọi ca và mọi đột biến với Editor giả; trên Editor thật mọi câu hỏi tiến độ đều hết hạn, phép canh không bao giờ biết gì. **Vì:** bản giả trả lời ngay cả lúc đang bận, theo điều người viết tưởng; đột biến chỉ chứng minh code khớp bản giả.
**Làm:** trước khi viết bản giả, hỏi chương trình thật đúng câu đó ở đúng lúc sẽ hỏi (đang bận, đang nạp lại, đang có hộp thoại), rồi dựng bản giả theo câu trả lời. Phép canh mới chỉ coi là xong khi đã thấy nó đọc được số thật một lần.

### Dữ liệu đã commit sai nhiều ngày dù có sẵn phép soát bắt được nó
`2026-12` · vấp 1 · đã đo · đúng với repo có cổng commit, push gọi một danh sách phép soát
**Thấy:** ba dòng dữ liệu sai nằm trong git 11 ngày; lệnh soát báo đỏ ngay khi có người gõ. **Vì:** lệnh chỉ nằm trong danh sách "gõ trước khi báo xong", cổng không gọi, nên không ai biết nó đỏ.
**Làm:** viết phép soát mới thì chỉ ra cổng nào gọi nó, rồi cho một dòng sai đi qua chính cổng đó và thấy đỏ. Lệnh soát chỉ gõ tay thì gộp vào lệnh cổng đang chạy. Cổng gồm nhiều phép soát dừng ở phép đỏ đầu tiên: ca sạch phải qua trọn cổng trước, và lần đỏ chỉ tính khi dòng báo nêu đúng phép đang thử (đo: ca sai bị chặn ngay lượt đầu, nhưng bởi một phép đứng trước, nên lượt đó chưa chứng minh gì). Cổng là hook của harness thì hỏi nó bằng `context_audit.py hook-ask` (`--settings` khi hỏi hook của một bản chép), không viết script dựng lời gọi giả.
