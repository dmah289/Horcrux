# compile-check — kinh nghiệm

### File cấu hình dự án đổi sau verify mà task không chạm
`2026-12` · vấp 1 · đã đo · đúng với package có script `[InitializeOnLoad]` tự thêm define (Nice Vibrations, Odin Validator, nhiều SDK)
**Thấy:** sau `verify.sh`, `ProjectSettings.asset` đổi một dòng define của nền không phải target đang mở; task không chạm cấu hình. **Vì:** recompile nạp lại domain; script `[InitializeOnLoad]` ghi define vào `EditorUserBuildSettings.selectedBuildTargetGroup` (nền đang chọn ở cửa sổ Build), không phải target đang build; nền vừa được chọn thì define đó chưa từng commit.
**Làm:** commit theo pathspec, không mang file đó; báo developer script nào, nền nào, mtime khớp lượt verify. Revert vô ích vì lần nạp sau ghi lại: developer chọn commit define hay chọn lại nền.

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

### Test EditMode đọc asset cấu hình đổi kết quả sau một lượt Play, code không đổi
`2026-11` · vấp 2 · đã đo · đúng với ScriptableObject nạp qua `Resources.Load` mà game ghi giá trị lúc chạy, trừ collection remote config của Horcrux (tự nạp lại khi thoát Play)
**Thấy:** chạy `verify.sh` hai lần quanh một lượt Play qua công cụ: test so giá trị asset với spec đổi fail ↔ pass, `git status` của asset sạch, nhãn `(mới)` nhảy qua lại. **Vì:** lúc Play game ghi giá trị remote vào bản trong bộ nhớ của asset; thoát Play bản đó vẫn sống, test EditMode đọc bản bộ nhớ chứ không đọc đĩa.
**Làm:** sau lượt Play qua công cụ, `Resources.UnloadAsset` rồi `AssetDatabase.ImportAsset(path, ForceUpdate)` asset đó trước khi chạy test; fail còn lại sau khi nạp lại mới là dữ liệu trên đĩa (`compile-check` › Luật). Lượt mốc trước chạy trên bản bộ nhớ thì fail của dữ liệu đĩa mang nhãn `(mới)` tới khi test qua, hook chặn báo xong theo: báo kèm bằng chứng git (asset không đổi từ mốc), để developer sửa dữ liệu; không xoá mốc để lách.

### Verify lâu bất thường, developer phải hỏi vì sao lâu
`2026-12` · vấp 3 · đã đo · đúng với `verify.sh` gọi qua pipe, hoặc dòng note `→ chạy cả assembly`
**Thấy:** lần 1–2: một lượt 613 s (thường ~35 s), output qua `tail` mất dòng gây FAIL ("socket hang up"). Lần 3: task đổi 12 file mà verify chạy cả ba assembly test (một assembly 433 s), Editor timeout giữa lượt; developer hỏi trước khi agent báo, agent đoán sai lý do. **Vì:** pipe giữ mọi dòng tới khi lệnh xong · mốc `tested-at` cũ nhiều ngày nên commit của người khác (đổi `ProjectSettings`) kéo cả assembly vào lượt này; `git status` sạch che điều đó vì tool so với mốc. Lượt gửi lại sau "socket hang up" chờ đủ `--timeout` (suy luận).
**Làm:** chạy `verify.sh` nền, không pipe, đọc từ file output; dòng note `chạy cả assembly` hay lượt chờ quá một phút thì báo developer ngay phạm vi và lý do, lấy nguyên văn từ dòng note (đã nâng ① sửa gốc 2026-12: note in `chưa commit` hay `từ mốc <ngày> @<commit>, n commit`). Đang đề xuất ② máy canh: hook PreToolUse chặn `verify.sh … |`.

### Test EditMode `Assert.AreSame` hai Object Unity đỏ dù cùng một asset
`2026-12` · vấp 1 · đã đo · đúng với object lấy lại qua property của engine (`renderer.sharedMaterial`) sau khi tạo asset
**Thấy:** `AreSame(source, renderer.sharedMaterial)` đỏ, thông báo in hai tên giống nhau; `GetInstanceID()` hai bên bằng nhau. **Vì:** engine có thể trả wrapper C# khác cho cùng object native; `AreSame` so tham chiếu C#.
**Làm:** so Object Unity bằng `AreEqual` trên `GetInstanceID()` (hoặc `==` của Unity), không `AreSame`.

### Lượt đối chứng đỏ vẫn xanh, hoặc lượt xanh và lượt đỏ chạy số test khác nhau
`2026-12` · vấp 1 · đã đo · đúng với test runner chọn test theo file đổi
**Thấy:** tạm bỏ hai bước trong code để hai test mới đỏ: verify báo `2/2 pass — 2 lớp bị chạm`, lớp mang hai test ấy không chạy; lượt xanh chạy 4 test, lượt đỏ chạy lại 9. Xoá hẳn một field thì lỗi biên dịch ở file khác dùng nó. Hai thay đổi một lượt: thay đổi thứ hai chưa được chứng minh. **Vì:** lớp thứ hai của một assembly không chạy (lỗi stdin của `verify.sh`, đã sửa); dòng pass chỉ đếm.
**Làm:** đối chứng xanh thì soát tên test canh có trong kết quả; lượt xanh và lượt đỏ chạy cùng tập (`--all-tests` cả hai). Thay đổi đối chứng giữ chữ ký code khác dùng (`[NonSerialized]` thay vì xoá field). Mỗi điều cần chứng minh một lượt đỏ, hoặc nói điều nào chưa chứng minh.

### Test chạy ngay sau một lần recompile lỗi vẫn xanh hoặc đỏ như code cũ
`2026-12` · vấp 1 · đã đo · đúng với gọi `script recompile` rồi `test run` bằng tay, không qua `verify.sh`
**Thấy:** recompile báo lỗi biên dịch ở assembly test, `test run` kế tiếp vẫn chạy và trả kết quả: thiếu test vừa thêm, đỏ ở luật vừa sửa. **Vì:** biên dịch hỏng thì Editor giữ assembly cũ đang nạp, Test Runner chạy trên đó, không báo gì.
**Làm:** chỉ chạy test khi recompile trả `failed: false`, rồi so số test với lượt trước. Lượt đối chứng (cố ý làm hỏng code) càng phải soát: đỏ vì không biên dịch hay xanh vì assembly cũ đều không chứng minh gì.
