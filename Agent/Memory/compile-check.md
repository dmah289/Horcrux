# compile-check — kinh nghiệm

### File cấu hình dự án đổi sau verify mà task không chạm
`2026-12` · vấp 1 · đã đo · đúng với package có `[InitializeOnLoad]` tự ghi define (Nice Vibrations, Odin, SDK)
**Thấy:** sau `verify.sh`, `ProjectSettings.asset` tự thêm define ở nền khác target đang mở. **Vì:** domain reload kích `[InitializeOnLoad]` ghi vào `selectedBuildTargetGroup` chưa từng commit.
**Làm:** commit theo pathspec bỏ file đó và báo developer (revert vô ích vì reload sau sẽ ghi lại).

### Cần chạy test mà Editor không mở project
`2026-10` · vấp 1 · đã đo · đúng với Editor không mở project đó
**Thấy:** cần kết quả test nhưng không có Editor mở để nối CLI/MCP. **Vì:** test runner sống trong Editor, còn nếu Editor đang mở thì giữ `Temp/UnityLockfile` chặn batchmode.
**Làm:** xác nhận không có `Unity.exe` mở project rồi chạy nền `-batchmode -projectPath <p> -runTests -testPlatform <EditMode|PlayMode> -testFilter <lớp> -testResults <xml> -logFile <log>`; Editor đang mở thì PlayMode giao developer (`compile-check` › Tư tưởng).

### Assembly test vừa thêm reference vẫn báo thiếu type khi build bằng dotnet
`2026-10` · vấp 1 · đã đo · đúng với Editor đóng, csproj chưa sinh lại
**Thấy:** thêm reference vào `.asmdef` nhưng `dotnet build` vẫn báo thiếu type. **Vì:** `.csproj` do Editor sinh và chưa được cập nhật khi Editor đóng.
**Làm:** Editor mở thì chạy `verify.sh` Refresh (`compile-check` › Tư tưởng); Editor đóng thì chèn tạm `<Reference>` trỏ `Library/ScriptAssemblies/<Tên>.dll` vào csproj local.

### Grep tên báo không còn caller mà xoá đi lại vỡ, hoặc ngược lại
`2026-10` · vấp 1 · đã đo
**Thấy:** grep tên type tìm code chết báo sai cả hai chiều. **Vì:** extension method không gọi tên class ở call site, còn type trùng tên khác namespace gây dương tính giả.
**Làm:** sao lưu csproj, thử bỏ `<Compile Include>` của file rồi build mọi csproj tham chiếu nó; đồng thời grep riêng `m_MethodName` trong YAML và reflection (`workflow` › Nghiệm thu).

### Verify xanh mà commit vừa làm có thể không compile
`2026-11` · vấp 1 · suy luận · đúng với nhiều phiên cùng sửa một checkout
**Thấy:** `verify.sh` xanh trên working tree nhưng bản commit bị lỗi CS0012 ở `HEAD`. **Vì:** code mới dựa vào dòng reference trong `.asmdef` do phiên khác sửa dở chưa commit.
**Làm:** trước khi báo xong, soát `git status` các file `.asmdef`, `Packages/manifest.json` xem code mới có phụ thuộc phần chưa commit không (`workflow` › tra cứu › Git).

### Test EditMode `Assert.AreSame` hai Object Unity đỏ dù cùng một asset
`2026-12` · vấp 1 · đã đo · đúng với object đọc lại qua property engine (`renderer.sharedMaterial`)
**Thấy:** `Assert.AreSame` đỏ dù hai bên cùng tên và cùng `GetInstanceID()`. **Vì:** engine có thể bọc cùng object native bằng hai wrapper C# khác nhau.
**Làm:** so bằng `GetInstanceID()` hoặc toán tử `==` của Unity, không dùng `AreSame`.

### Test chạy ngay sau một lần recompile lỗi vẫn xanh hoặc đỏ như code cũ
`2026-12` · vấp 1 · đã đo · đúng với gọi lẻ `script recompile` rồi `test run` ngoài `verify.sh`
**Thấy:** recompile đỏ nhưng `test run` vẫn chạy và trả kết quả của code cũ. **Vì:** khi biên dịch lỗi, Editor giữ nguyên assembly cũ trong bộ nhớ và chạy test trên đó.
**Làm:** chỉ chạy test khi recompile trả `failed: false`, `isCompiling` đã tắt và mtime DLL trong `Library/ScriptAssemblies` mới hơn lần sửa cuối.

### Cài package công cụ cho agent xong, Editor báo đang chờ nạp mãi, lệnh nào cũng không tới
`2026-12` · vấp 1 · đã đo · đúng với `unity pipeline install` kéo bản mới không tương thích Editor
**Thấy:** `unity status` treo ở `STATUS_PIPELINE_LOAD_PENDING`, thiếu `Unity.Pipeline.Editor.dll`. **Vì:** bản package mới gọi API chưa có trên bản Editor đang mở làm đỏ biên dịch.
**Làm:** đọc lỗi biên dịch ở `Library/Bee/tundra.log.json` (tránh `Editor.log` lẫn Editor khác) và hạ/ghim về bản package đã chạy ổn.

### Lượt test báo pass hết nhưng số test ít hơn hẳn lượt trước, hoặc gửi lại sau khi hết giờ thì chậm gấp mấy lần
`2026-12` · vấp 1 · đã đo · đúng với gọi tay `test run` / `test cancel` của `com.unity.pipeline`
**Thấy:** sau timeout gửi lại `test run` chỉ nhận được một phần kết quả (`92` trong khi `summary.total` là `430`). **Vì:** `test cancel` chỉ ngắt đầu chờ, lượt cũ trong Editor vẫn chạy và xả phần đuôi sang lệnh sau.
**Làm:** luôn qua `verify.sh` / `run_editmode.py` (huỷ thật bằng `TestRunnerApi.CancelTestRun`) và đối chiếu số kết quả khớp `summary.total`.

### Phép canh mới xanh trong selftest, chạy với chương trình thật thì chưa lần nào có tác dụng
`2026-12` · vấp 1 · đã đo · đúng với selftest mock tiến trình ngoài (Editor, CLI, server)
**Thấy:** phép canh treo xanh mọi ca với Editor giả nhưng luôn timeout trên Editor thật. **Vì:** bản giả trả lời ngay cả lúc bận, trái hành vi khoá hàng chờ thật của Editor.
**Làm:** ghi lại phản hồi của chương trình thật ngay lúc đang bận/treo trước khi dựng mock, và chỉ chốt khi thấy phép canh đọc được số thật ít nhất một lần.

### Dữ liệu đã commit sai nhiều ngày dù có sẵn phép soát bắt được nó
`2026-12` · vấp 1 · đã đo · đúng với phép soát rời chưa nối vào cổng tự động
**Thấy:** dữ liệu lỗi nằm trong git nhiều ngày dù lệnh soát gõ tay bắt được ngay. **Vì:** lệnh soát chỉ ghi trong tài liệu nhắc nhớ mà không được cổng commit/push gọi.
**Làm:** nối thẳng phép soát mới vào cổng đang chạy, kiểm ca sạch qua trọn cổng rồi cho ca sai đi qua và xác nhận dòng đỏ gọi đúng tên phép soát đó (hỏi hook bằng `context_audit.py hook-ask`).
