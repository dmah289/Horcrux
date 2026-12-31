# workflow — tra cứu

## Git

- **Commit chỉ mang phần của việc mình** (pathspec), không đụng thứ developer đã stage, không `stash` khi còn đường khác · việc nhiều bước chia commit theo nhóm bước theo thứ tự phụ thuộc, mỗi commit compile sạch.
- **File đổi giữa phiên mà mình không chạm** thì đọc `git log -- <file>`, `git status` trước khi gán nguyên nhân, và trước khi trả nó về: developer và phiên khác sửa song song, bản họ đã commit thắng bản mình. Nghi lệnh của chính mình thì so mtime của file với giờ các lệnh đã chạy; asset Unity thì `Editor.log` ghi lần import ngay sau lệnh gây ra.
- **Con trỏ submodule** ở dự án chỉ commit khi developer yêu cầu; commit trong Horcrux không kéo theo nó. Chưa commit thì Bàn giao nêu dự án còn trỏ bản cũ (máy khác, nhánh khác đọc bản đó). Chạy `agent_hooks.py install --check` **trước** commit trong Horcrux: để tới commit con trỏ mới thấy lệch thì nửa cặp đã vào, nửa kia bị chặn; diff nó in có dòng bớt hook canh agent thì đưa developer tự chạy `install`. Submodule đứng ở detached HEAD thì sau khi commit đưa nhánh lên commit đó.
- **File trùng với sửa dở của developer hoặc file chung nhiều phiên** thì luôn tách theo hunk qua index tạm (kể cả khi lúc soát chỉ thấy phần mình, vì `git commit -- <file>` đọc lại đĩa lúc ghi nên dễ cuốn hàng phiên khác vừa thêm) và soát ngay `git show --stat` sau mỗi commit. Công cụ: `docs/Editor/PartialCommit.md` (số hunk trôi vì họ sửa tiếp: `save`, `locate`). Merge khi index có file đã stage: `merge-audit`.
- **Developer thao tác git song song** (GUI pull, push, trả stash, commit hay stage giữa lượt): sau lượt chờ dài, trước bước ghi ra ngoài đọc lại `status`, `reflog`, nhánh remote. Trước báo cáo cuối đọc `git log` từ đầu lượt và cột index của `git status --short` ở dự án lẫn submodule để nêu rõ phần nào đã vào commit, phần nào đã stage, phần nào còn ngoài.
- **Pathspec:** cây có file, con trỏ của người hay phiên khác thì chạy `partial_commit.py changed --exclude <của họ>` ra danh sách, soát, rồi `commit --whole @<danh sách>` (`docs/Editor/PartialCommit.md`) để nhận đủ file mới, file xoá và cả hai tên của file dời (tự gọi `git commit -- <paths>` trượt ở file chưa `git add` hoặc file đã xoá). Không chạy commit nền.
- **Git báo `index.lock` tồn tại** (Windows, thường do lệnh git nền bị ngắt): `partial_commit.py lock` kiểm khoá còn chủ hay mồ côi kèm lệnh dời cho cả submodule; không tự xoá khoá, dời xong báo developer. Lệnh `commit` đã báo *ĐÃ THÀNH* thì không commit lại.
- **Đưa file ra khỏi git, giữ trên đĩa:** `partial_commit.py commit --untrack` (`git rm --cached` rồi commit theo pathspec làm file vào lại). Trước `git rm`, soát `git status --short` các đường dẫn sẽ xoá để không mất sửa dở `M` ngoài lịch sử.
- **Dời thư mục trên Windows báo `Permission denied` dù không file nào mở:** Windows khoá thư mục đang là cwd của tiến trình khác; tự `cd` ra ngoài và nhờ các phiên chung dự án về gốc trước khi `git mv`.
- **Gộp commit khi việc xong:** chỉ gộp commit của chính việc đó, chưa push, liền nhau, không xen commit phiên khác, và giữ mọi commit submodule đã được nhánh/worktree/commit đã push của dự án trỏ tới. Gộp submodule trước rồi dự án trỏ tới commit gộp đó bằng `merge_audit.py squash` (`docs/Editor/MergeAudit.md`, chạy `--dry-run` trước và nêu phần giữ, phần gộp). Gom cả lịch sử đã push (`regroup`, cùng tài liệu) chỉ khi developer bảo và nhánh không ai khác dùng; developer chạy lệnh đẩy đè.

## File nhiễu, worktree

- **File nhiễu:** vào Play hay import làm đổi file ngoài task (config, scene khởi động, đuôi dòng, `.meta` texture Unity tự chèn mục platform): chỉ stage theo danh sách file của task. Với file thường nhiễu như group Addressables vẫn phải **đọc diff trước khi bỏ**: hash/thời điểm là nhiễu, nhưng entry (`guid`, `address`) task vừa sinh hay `.meta` của sprite, atlas, thư mục **mới** mà prefab/scene trỏ tới là phần bắt buộc của task — bỏ lại thì máy khác mất asset im lặng. Trước push hay bàn giao chạy `merge_audit.py refs` (`docs/Editor/MergeAudit.md`).
- **Session mở trong git worktree:** Editor và MCP chỉ mở trên checkout chính; worktree thiếu submodule, art chưa track và `Library/`. Việc cần Editor thì hỏi ngay đầu task làm ở đâu; làm trên checkout chính thì giữ nguyên kiểu xuống dòng của file gốc và không tự commit khi developer chưa bảo.

## Đối chiếu

- **Hai câu trả lời chọi nhau:** đưa một ví dụ số mà hai cách hiểu cho hai kết quả khác nhau — hỏi lại bằng lời trừu tượng chỉ nhận về hai câu cũ.
- **Chữ người chơi thấy là hành vi quan sát được:** đổi logic không tự tiện đổi nhãn UI dù nhãn cũ nghe lệch nghĩa; thấy lệch thì nêu một dòng.
- **Đổi vai của một khái niệm là đổi mô hình:** rà mọi cờ, khoá, tên field, nhánh riêng sinh từ vai cũ để thiết kế trên mô hình mới; chỉ đổi tên mà giữ cơ chế cũ là chưa đổi.
- **Thêm dạng, thêm ô hay đổi nghĩa bản ghi nhiều nơi đọc:** trước khi sửa nơi đầu, grep tên ô, hàm đọc kho và mọi caller của hàm bọc trả về ô ấy để kê đủ nơi in, nhập, lọc, brief, gộp, xoá; sửa trọn một việc, cách hiển thị quy về một hàm chung. Đưa một mục thật đi qua từng nơi đọc để bắt giả định ngầm của code cũ: lấy theo vị trí (`[0]`, `First`) hoặc một cờ gánh hai nghĩa ở dạng cũ (tách cờ, không chèn `if` theo tên dạng). Ô nhập nào cũng phải chỉ ra nơi đọc; bước mọi dạng cũ có mà dạng mới thiếu thì hỏi cố ý hay sót, cố ý thì khai thành dữ liệu cạnh dạng.
- **So số và nhánh biên dịch:** số từ hai file YAML chỉ so sau khi quy cùng kiểu hoặc đọc qua API engine · nhánh `#if` đang chạy phải kiểm trên assembly đã compile (define toàn cục và theo phiên bản package chồng nhau khác điều source gợi ý) · hiệu ứng sẵn có nhưng asset tắt, thiếu sprite hay sai sorting layer thì báo trước khi dựng bản mới trên nó.
- **Giá trị sống ngoài repo** (remote config, server): bản ngoài mới là bản đang chạy, bản trong repo chỉ là lưới đỡ — nêu cả hai và giao developer đối chiếu bằng công cụ diff. Không báo lại lỗi đã sửa để giữ độ tin cậy cho phát hiện còn đúng.

## Thiết kế

**Ngữ cảnh đã chốt** — mở đầu tài liệu hệ và đề xuất trước khi viết Plan: người dùng · mục tiêu · ranh giới · chỗ đặt · **thứ cố ý KHÔNG làm, kèm lý do** · **quyết định trái trực giác** · **"Mở rộng sau"** (mỗi dòng một hướng đã tính nhưng chưa làm, kèm bản tạm và Plan nếu có).

**Đề xuất công cụ** một dòng: *việc gì · lặp mấy lần · hình dạng công cụ · chỗ đặt · công viết · tiết kiệm mỗi lần*. Developer duyệt thì viết công cụ, tài liệu tool, cập nhật skill hoặc thêm hàng vào bảng chỉ dẫn.

## Config nháp

Số trong asset, bảng cấu hình, remote config là **nháp của developer** tới khi developer nói chốt. Khi đổi đơn vị, trục hay công thức: giữ **hành vi thuật toán** bất biến và chứng minh bằng mốc, không tự ánh xạ giá trị cũ hay dựng phép quy đổi để bảo "cảm giác như cũ"; hỏi rõ giá trị cũ là nháp hay mốc. Chuẩn hoá là **bỏ** neo chứ không chọn neo khác; **mẫu số phải là đại lượng gốc**, không phải đại lượng đã bị núm khác nhân vào.

## Nghiệm thu

- **Soát diff** — **NT2:** không thêm interface/abstract một implementation cùng assembly, tham số không ai truyền khác mặc định, lớp bọc một nơi gọi (`code-design` › Hình dạng) · **NT3:** mỗi phép tính mới rõ nhịp; đường mỗi frame (`Update`, `LateUpdate`, `OnGUI`, vòng lặp nóng) 0 cấp phát (`new` class, LINQ, closure, nối chuỗi, boxing) · **NT4, NT8:** phụ thuộc một chiều dự án → Horcrux, Horcrux sạch từ vựng dự án (`Agent/Tools~/check_agent.py all`) · **NT5:** grep `GetComponent|Find|AddComponent|Resources\.Load|Bind|Attach` (`editor-first`), mỗi dòng trúng nêu *thời điểm biết được* hoặc dời sang Editor.
- **Danh mục ca khó hệ thống cho Tầng 3** — rà nhóm hệ có chạm: *vòng đời & thời điểm* (frame đầu, huỷ/tắt object giữa tween hay `await`, đổi scene, vào nền/bị giết) · *chồng và lặp* (hai sự kiện cùng frame, bấm liên tiếp, gọi lại sau khi xong, tái nhập) · *dữ liệu sống lâu* (cài mới, save cũ, phiên sau, remote trễ — `data-integrity` › Kịch bản bắt buộc) · *ngẫu nhiên* (nhiều seed, seed biên) · *dài hạn* (rò rỉ sau nghìn vòng) · *nền tảng* (nhánh define khác — `compile-check`) · *đường chung* (dạng mới đi qua luồng cũ). Ca từng gây lỗi xếp đầu.
- **Đối chứng đúng chỗ đắt giá:** chỉ bắt buộc `MutateCheck` (`docs/Editor/MutateCheck.md`) cho **cổng chặn tự động, phép chấm và cơ chế bảo toàn dữ liệu** (nơi phép kiểm xanh giả làm lọt lỗi âm thầm), và khi sửa chỉ chạy trên **hàm vừa đổi** (`mutate_check.py revert` / `--changed`), không nuôi hàng trăm ca JSON tĩnh cho script báo cáo/đọc log hay chạy lại hàm không chạm. Với thuật toán thường, code runtime và script tra cứu: khóa đủ 3 tầng bậc thang test (`workflow` › Nghiệm thu) với đáp án độc lập là đủ. Phép soát dựng sau lỗi thật cần đỏ trên dữ liệu sai lấy từ lịch sử git và xanh trên bản đã sửa; ca từ chối input chỉ đổi một trường của fixture và so đúng dòng lý do từ chối (không chỉ mã thoát); chọn đầu vào lẻ tránh trùng kết quả ngẫu nhiên (`23.4 / 1.8` thay vì `300 / 1.2`) và thử trên nền có nhiễu khi cắt lề.
- **Tất định và số đo:** phép kiểm không phụ thuộc giờ thật, frame thật, random không seed, state sót, thứ tự chạy, biến môi trường hay cổng máy — trạng thái ngoài truyền vào làm tham số; xanh ổn định qua nhiều lượt chạy liền và song song, lượt đỏ chập chờn giữ trọn log để tìm gốc. Mắt developer trái số đo thì nghi chỗ đo trước.

## Đo trước–sau

- **Đổi cách tính hay thêm bước vào phép đo:** chạy lại xanh chỉ chứng minh không crash, không nói số giữ nguyên hay độ chính xác tăng. Lưu đầu ra của code cũ trước khi sửa, sau sửa nối hai lượt theo khoá nội dung hàng (không nối theo số thứ tự sinh lúc chạy) bằng `docs/Editor/RunDiff.md`, và đo lại sai số ghi trong tài liệu ngay lúc thêm bước.
- **So sai số trên đúng tập giao hai lượt** (hàng cả hai lượt đều có số), tách riêng số hàng mất đi và có lại — tính trung bình riêng từng lượt khiến phép đo từ chối ca khó trông như "chính xác hơn". Không dựng đáp án bằng chính bước đang sửa.
- **Kết luận đã duyệt dựa trên số vừa đổi:** rà mọi con số kết luận dựa vào (kể cả số ẩn ngoài câu chữ), cập nhật qua đúng cổng duyệt; vế mất số dẫn chứng thì bỏ, không kiếm số khác lắp vào.
- **Số đã ghi sai đơn vị/đồng hồ nhưng chỗ đo gốc đúng:** ánh xạ từng số cũ về vị trí đọc gốc (khung, mẫu, dòng) rồi đổi sang đơn vị mới để giữ nguyên id và trạng thái đã duyệt; số tính từ hai mốc (khoảng cách, trích đoạn) thì tính lại. Tìm mọi nơi chép số theo **tên nguồn** (câu chữ, mốc trỏ, hàng chờ, khoá băm) thay vì grep con số, rồi nghiệm thu bằng một công cụ độc lập đọc thẳng nguồn.
- **Đổi cách tính trong hàm dùng chung:** kiểm hai phía ở caller vì bộ chọn test theo file sửa không gọi test của caller không đổi: ① dữ liệu cũ còn dựng lại từ số cũ phải truyền cờ giữ cách cũ (mặc định là cách mới đúng); ② phép né lỗi caller từng bọc quanh hàm chung chỉ được gỡ sau khi chạy thử trên đủ loại đầu vào thật mà không số nào lệch.
- **Tìm nguyên nhân trên máy đang chạy nhiều việc:** đo đại lượng đếm được của riêng nghi phạm thay vì tổng của cả máy (tổng dao động lớn hơn thứ cần tìm), và mỗi lượt đo kèm một ca chắc chắn có lẫn một ca chắc chắn không. Lượt ra 0 chỉ loại đúng tổ hợp vừa thử (app mở lệnh, chỗ đặt, phiên bản), chưa loại giả thuyết. Báo hết lỗi sau khi đo lại qua cửa thật trong quãng dài bằng quãng từng thấy lỗi.
- **Sửa thẳng thư mục dữ liệu lớn hoặc dời chỗ chứa/format kho nhiều nơi đọc:** khi bên đọc coi file thiếu là `[]` hợp lệ, sót bên đọc sẽ trả `0` phần tử mà không báo lỗi — chụp đầu ra mọi bên đọc trên kho thật và thử đổi tên chỗ cũ để bắt bên sót; chụp `run_diff.py files` trước–sau rồi `compare --by kind` (`docs/Editor/RunDiff.md`) để xác nhận đúng loại file đổi byte và đúng số file thêm/xoá.

## Heuristic, vét cạn

- **Chọn cách đo và ngưỡng của heuristic trên tập có đáp án sẵn** (quyết định cũ, ảnh đo tay), so số bắt được với số báo nhầm và ghi cạnh hằng ngưỡng — không đoán ngưỡng trước khi nhìn dữ liệu. Khi sửa heuristic đang vận hành, chạy lại trên **toàn bộ** ca đã có phán quyết (tách riêng tập ca dương dựng từ lịch sử commit/transcript qua `Agent/Tools~/context_audit.py grep` để đo *số bắt*, và tập việc đã duyệt/đã miễn để đo *số nhầm*). Bước có gọi model thì cache câu trả lời theo hash đầu vào để chấm lại khi chỉnh luật mà không tốn lượt gọi mới.
- **Ngưỡng suy từ vài ví dụ developer đã nhận:** đo chính các ví dụ đó trước ngay tại chỗ họ nhìn; phần ngưỡng nới xa hơn ví dụ xa nhất là suy tiếp — tách riêng khỏi phần đã nhận và liệt kê các ca rơi vào khoảng suy tiếp (sát ngưỡng đứng đầu) để developer chơi thử.
- **Phạm vi bước soát tính trên tập vừa đổi/vừa xếp, không chỉ tập vượt ngưỡng đưa ra:** lỗi xếp hạng làm mục đúng rớt dưới ngưỡng sẽ không bao giờ lộ nếu chỉ soát đầu ra; thứ bị bỏ sót khỏi mọi danh sách thì ghi rõ ở *Chưa kiểm*.
- **Đo thời gian phải chạy cô lập**, không gộp chung lệnh với bộ test hay tác vụ nặng làm nhiễu hàng chục lần.
- **Vét cạn** khi có đáp án xác định được và gặp một trong bốn dấu hiệu: *không gian đầu vào lớn* · *ca biên dễ thiên kiến* · *cần chứng minh vắng mặt lỗi state ngầm* · *nhiều bản buộc khớp trước–sau refactor*. Chạm dữ liệu bền hay thuật toán lõi thì chạy luôn, còn lại đề xuất một dòng; chạy luật thuần qua eval ngoài Play, khi đổi mô hình hệ thì quét lại mọi kịch bản trên asset thật.

## Đáp án dựng

- **Phép đo trên ảnh chưa có đáp án chuẩn:** ghép vật thật đã biết mặt nạ lên nền thật để có đáp án chính xác của riêng vật ấy, quét cỡ/kiểu/vị trí qua cả hai phía ngưỡng; kiểm chéo lần hai bằng cặp ảnh thật chụp cùng một vật trên hai nền khác nhau (hai số đo phải khớp).
- **Bộ dựng phải có ca đặt vật cần tìm sát vật dễ nhầm:** tránh lỗi bước lọc gộp hai vật làm một rồi bỏ trắng mà báo "không có"; đi kèm bộ đếm số ứng viên bị loại trước lúc xét.
- **Tách hạt (seed) tinh chỉnh khỏi hạt chấm:** đã mở ca sai của một seed ra xem để sửa luật thì lượt chấm tiếp theo phải sinh bằng seed mới.
- **Lưu bảng đặc trưng của ứng viên** để thử nhanh các biến thể luật trong vài giây, chỉ trích xuất lại khi đổi cách tính đặc trưng.
- **Nhãn gán bằng mắt phải chốt và đưa vào repo trước khi nhìn số đo**, gắn theo định danh + khung toạ độ của vật chứ không gắn theo số thứ tự dễ trôi khi chèn mục mới.

## Kiểm trên dữ liệu thật

- **Cheat mở đường tới kịch bản, không mở nắp kỹ thuật** (`code-design` › tra cứu › Cheat): chỉ dùng khi cheat không chạm chính đại lượng đang kiểm, và nêu rõ trong báo cáo.
- **Đúng cửa đọc–ghi và tạo state:** wire format kiểm qua cửa serialize thật của hệ (kèm cấu hình serializer); state cài mới hay save cũ dựng qua đúng đường boot tạo ra nó, không `new` tay trong test. Ca kiểm tính chất "luôn đúng" chỉ chọn miền đầu vào mà bảo đảm có hiệu lực.
- **Không làm suy hao đầu vào trước khi đo:** cắt video hay lưu lại ảnh qua nén mất dữ liệu (re-encode, JPEG) xoá mất frame lặp và chi tiết nhỏ; giữ lossless hoặc đo đối chứng một ca giữa bản gốc và bản đã chuẩn bị.
- **Quét mù lệnh đo mới ngoài vùng thiết kế:** chạy lưới vùng × tham số trên vài bản ghi thật để bắt lỗi chia 0, trung bình rỗng, ngoại lệ hay báo "có" trên vùng trống. Khi nới phép kiểm cho một ca thật hết đỏ oan, phải làm hỏng chính ca đó theo từng kiểu lỗi cần bắt (tối, mất màu, quá bão hoà…) để chắc phép kiểm vẫn đỏ, và mẫu đối chiếu phải cắt cùng quy mô vùng đo.
- **Vật chồng nhau và điều kiện render:** nhiều vật đè nhau trên ảnh thì lấy toạ độ runtime ở đúng frame đó trước khi trích mẫu; số đo tài liệu luôn ghi kèm chế độ render/quality/đơn vị, không lấy ảnh chụp khác chế độ làm bằng chứng.
- **Play trên save thật của developer:** sao lưu đúng các key sẽ chạm, khôi phục và so khớp sau khi đo (`docs/Editor/Probe.md`); phần developer tự cảm được thì dừng ở kiểm tĩnh.
- **Test trên asset nội dung sống:** khoanh bằng thư mục/label quy ước thay vì `FindAssets("t:<Type>")` toàn dự án; khẳng định cố định đặt trên fixture đóng băng, test trên asset sống chỉ hỏi bất biến hợp lệ; hướng dẫn thao tác tay cho developer phải dựng thử từng tên ô và thứ tự trên engine trước khi giao.

## Subagent

Subagent khởi tạo ngữ cảnh trắng và tốn chi phí nạp nền: chỉ dùng cho việc **song song thật** hoặc **soát chéo độc lập**, việc vài lệnh tự làm nhanh hơn. Brief phải **tự chứa như một giai đoạn Plan** (trích luật cần áp, file chạm, tiêu chí nghiệm thu, dòng *Công cụ*: sửa nhiều chỗ `text_edit.py`, commit `partial_commit.py`, đối chứng hàm sửa `mutate_check.py revert`, Play qua `Probe`, kiểm C# `verify.sh`); thiếu thông tin thì báo về, chỉ tự đọc code sẽ sửa.

- **Chạy Plan và sửa theo module:** chốt một lần trước task đầu (nhánh, commit pathspec mỗi task, điểm dừng), gom bước chơi thử/duyệt art về cuối. Khi chia đợt soát → sửa nhiều module: subagent soát chỉ đọc (trả *input → kết quả sai*, mức nặng, ca kiểm giữ bản sửa và mục đã bác); subagent sửa nhận tập file rời nhau kèm 1 ca đỏ-trước mỗi lỗi. **Khi nhận kết quả sửa, agent chính tự chạy kiểm theo diff:** đỏ-trước trên hàm vừa đổi và phép kiểm/selftest bị chạm (cập nhật trần kích thước nếu ca mới chạm trần); trọn bộ selftest toàn repo chỉ chạy trước merge/push hoặc khi xoá/đổi tên hàm cấp module, sửa hàm dùng chung nhiều module.
- **Soát chéo khi phán đoán sai trả giá đắt** (merge, duyệt Plan, diff lớn, so ảnh demo): gửi **vật gốc** và tiêu chí, không gửi kết luận sẵn của mình; agent chính phân xử từng phát hiện bằng bằng chứng (kể cả mục bác bỏ). Báo cáo khảo sát dài cần lưu làm bằng chứng thì trích thẳng từ transcript qua `Agent/Tools~/context_audit.py digest --show <#> --full` kèm nhãn output chưa kiểm, không gõ tóm lại qua model.
- **Quản tài nguyên chung và ngân sách tìm kiếm:** dùng chung scratchpad thì giao mỗi subagent một thư mục con riêng để không ghi đè file tạm · dùng chung browser pane thì mở tab riêng và truyền `tabId` ở mọi lệnh · subagent trình duyệt ưu tiên lọc API/JSON công khai bằng script trước, chỉ mở trình duyệt theo lô nhỏ (5–8 mục) có điều kiện dừng · brief tìm kiếm đặt **sàn** số truy vấn khác nhau kèm mẫu truy vấn, trần lệnh chỉ là cận trên (chỉ ghi trần khiến subagent dừng non).

## Phiên mới

> **Nền tảng** — mỗi lượt gọi gửi lại toàn bộ hội thoại; cache giảm giá đọc nhưng không giảm lượng token xử lý, còn *fork* bê nguyên sàn context lúc tách nên không nhẹ đi — chỉ phiên trắng kèm brief gọn mới giảm tải. Compact giữ dưới trần nhưng đánh rơi chi tiết cụ thể và buộc đọc lại luật nền.

Đo phiên hiện tại bằng `Agent/Tools~/context_audit.py sessions --last 1`. **Tách phiên để giữ độ sắc của phán đoán và chạy song song**, không tách máy móc theo con số token (thứ tiết kiệm token thật là đọc đúng đoạn và gộp lệnh đo để giảm lượng phình mỗi lượt).

- **Khi nào tách, khi nào giữ:** tách sau khi chốt kịch bản/Plan, sau một giai đoạn đã commit, hoặc khi phiên đã compact / phình gấp đôi sàn bởi log phần việc cũ; **không tách** khi còn vài lượt là xong, đang lần dấu vết dò lỗi dở, hoặc brief phải chép lại hầu hết điều vừa khám phá.
- **Brief sang phiên mới:** tự chứa như prompt Subagent (kịch bản, phạm vi, quyết định + phương án đã bỏ, nhánh/commit/file đã chạm, việc còn lại, tiêu chí nghiệm thu, dòng *Công cụ* — trỏ đường dẫn, phiên mới tự đọc luật theo bảng chỉ dẫn).
- **Phối hợp nhiều phiên song song:** mỗi câu hỏi chỉ nêu ở **một** phiên và ghi rõ vào brief để phiên khác không hỏi trùng · đề xuất sửa luật/tool chung thì duyệt áp ngay hoặc ghi bằng lời (*file · sửa gì · vì sao*), không giữ file patch dễ thối khi phiên khác commit · chỉ chạm và commit pathspec phần mình, thấy đỏ ở file của phiên khác thì báo *file · lỗi · phiên giữ* thay vì sửa hộ · trên desktop app cần nhiều phiên con thì mở sẵn các phiên con và kiểm đăng nhập/hạn mức ngay lượt đầu có developer (chờ `SendMessage`), xác nhận hoàn tất qua file ghi ra đĩa thay vì chỉ nhìn cờ `IDLE` · trước khi đóng phiên, chốt sạch trạng thái working tree.

## Học cách triển khai

Chỉ mở khi trong việc xuất hiện **script tạm hay chuỗi thao tác tay lặp lại từ lần thứ hai** và developer đồng ý đóng gói thành công cụ/tri thức dùng chung (`workflow` › Bàn giao).

- **Quét nguồn:** chạy `Agent/Tools~/context_audit.py digest` cho phiên vừa làm (và `--session <id>` với phiên con, hoặc đọc báo cáo bàn giao đã lưu) để nhặt mục *lỗi công cụ* và *script tạm*, đối chiếu lịch sử bằng `context_audit.py grep`; việc kéo dài bất thường so với cỡ của nó thì chạy `context_audit.py timeline --rows <a-b>` tách thời gian model, lệnh, chờ nền, chờ developer trước khi nêu nguyên nhân.
- **Phân tầng và đóng gói:** bài học qua cổng ghi `lessons` (khái quát cơ chế lên tầng chung, từ vựng ở `docs/agent-memory/`). Script tạm qua `reuse-gate`: phần cơ chế đo/giả lập/đọc state mở rộng thẳng vào công cụ Horcrux đang có kèm tài liệu tool (không đẻ file rời cạnh nhau); phần dẫn game tới state cần đo đặt thành kịch bản ở dự án, nghiệm thu bằng chạy lại khớp kết quả bản viết tay. Nếu còn Plan chờ gõ thì bổ sung bước chạy kịch bản vào khối Chuyển dự án.

## Công cụ

> **Nền tảng** — Python trên Windows: console và `stdin` mặc định là cp1252 nên in hay đọc tiếng Việt qua pipe dễ lỗi/vỡ mã im lặng. Script thư viện chuẩn gọi `python -X utf8 -I`; script cần gói user (`numpy`, OpenCV) gọi `python -X utf8 -P`; bên trong script chủ động `reconfigure(encoding="utf-8")` cho cả `stdout` và `stdin`.

> **Nền tảng** — các tool call gửi song song trong một lượt **không chờ nhau thành công**: lệnh ghi file bị từ chối hoặc bị hook chặn thì lệnh chạy cạnh nó vẫn thực thi trên file cũ hoặc thiếu file. Lệnh phụ thuộc file vừa ghi hay cổng kiểm trước (như commit) phải tách sang lượt sau.

> **Nền tảng** — sandbox của Antigravity trên Windows: giữ pure Python, `git status/diff/log`, `dotnet`, `plan_check.py` trong sandbox; chỉ xin chạy ngoài sandbox thành **một lệnh đơn gọn tiền tố** (để bấm Always Allow một lần) cho Unity CLI/port cục bộ, `adb`, `run_bash.py`, lệnh ghi `.git/`, tạo junction hay đọc ngoài brain hiện tại. Gọi `ConversationService` cục bộ của Antigravity: chạy ngoài sandbox bằng Python `urllib.request` với body `.encode("utf-8")` và `ProxyHandler({})` (tránh PowerShell 5.1 vỡ mã và `http_proxy` bắt `127.0.0.1`).

> **Nền tảng** — tương thích đường dẫn và quyền xoá: `<(…)` của Git Bash sinh `/proc/<pid>/fd/…` mà Python Windows không mở được (ghi ra file tạm thay thế) · harness hay chặn lệnh xoá (`rm -rf` trong `Assets/`, `DeleteAsset`, `SendToRecycleBin`, `git checkout --`), nên tách riêng khỏi lệnh sửa và bị chặn lần đầu thì giao developer thao tác hoặc đưa lệnh tự chạy, không thử lách biến thể · chế độ auto của Claude Code báo *"gave no verdict … without its leading cd"* ngay khi một lệnh shell trong lượt `cd` sang thư mục khác (lời gọi sau nó trong lượt — kể cả lệnh không `cd` và MCP — chưa được xét, không phải bị từ chối: gửi lại một mình mở bằng `cd <gốc> &&`), và `cd` ra ngoài workspace sẽ tự reset cwd về gốc phiên ở cuối lệnh — luôn đứng cố định một gốc (dùng `git -C <repo>`), cần vào nháp thì bọc `(cd <nháp> && …)`.

## Lệnh chạy nền

> **Nền tảng** — lệnh chạy nền gắn với vòng đời tiến trình phiên (`Agent/Tools~/context_audit.py background`): đóng phiên khi lệnh chưa xong sẽ làm nó bị `stopped`/`killed` (phải chạy lại); phiên còn mở thì harness tự đánh thức agent khi lệnh kết thúc. Tiến trình con `&` bên trong một lệnh nền sẽ chết theo cha nó, nên mỗi tác vụ dài tách một lệnh nền riêng (`run_in_background` / `WaitMsBeforeAsync`), chỉ gom `& … wait` cho các bước ngắn trong một lệnh đồng bộ.

Đo thời gian chờ shell của dự án bằng `Agent/Tools~/context_audit.py shell-time` (kèm `--check`).

- **Khoanh phạm vi theo diff trước khi chạy kiểm dài:** chỉ chạy nhóm ca có bước bị chạm, phần còn lại ghi vào *Chưa kiểm*.
- **Không dựng vòng `sleep` đứng chờ (polling):** mỗi lượt hỏi thăm gửi lại trọn context; phát lệnh nền xong thì làm việc độc lập khác, hết việc thì báo gọn đang chờ gì, ước chừng bao lâu rồi kết lượt để harness gọi lại. Dùng lời nhắc hẹn giờ thì viết hành động cần kiểm (*"soát subagent còn chạy không"*), xong việc huỷ ngay để sau compact không nhầm là lời developer gõ.
- **Giao developer lượt kiểm họ chạy rẻ hơn:** bộ kiểm trọn repo trước push/merge hoặc phép đo cần Editor đang mở ở tay developer — gửi nguyên văn một dòng lệnh kèm dòng kết quả cần dán lại; chưa có phản hồi thì để ở *Chưa kiểm*, không tự chạy bù.
- **Tách `stderr` hoặc lọc byte NUL (`\x00`) khi đọc log gộp `2>&1`:** thư viện native (`onnxruntime`, CUDA) có thể xuất UTF-16 lên `stderr` làm dính byte NUL đầu dòng khiến `startswith` đếm hụt; luôn đối chiếu hai lượt bằng tập dòng đầy đủ.

## Shell trên Windows

> **Nền tảng** — sửa chữ nhiều chỗ, nhiều file dùng `text_edit.py` (`docs/Editor/TextEdit.md`), không viết script Python gọi `Path.write_text` tay làm đổi toàn bộ LF thành CRLF trên Windows.

> **Nền tảng** — bash đọc file `.sh` từng phần trong lúc chạy: file bị sửa/checkout đè giữa chừng sẽ chạy lệch dòng; script chạy lâu bọc thân sau `set -u` trong `{ … exit; }` để bash nạp trọn vào bộ nhớ. Mã thoát của pipeline `a | b` là của lệnh cuối (`tail`), nên luôn chạy lệnh kiểm riêng rồi mới commit ở lệnh sau.

> **Nền tảng** — xử lý CRLF, đối số `/` và stdin vòng lặp trong Git Bash / Python Windows: `grep` chế độ text tự tước CR nên kiểm đuôi dòng phải dùng `grep -Uc $'\r'` hoặc đọc nhị phân Python (`b'\r\n'`) · Python Windows xuất `\r\n` qua pipe nên lọc `tr -d '\r'` trước `while read -r` / `mapfile` · lệnh ngoài gọi trong thân `while read` phải nối `< /dev/null` để không nuốt mất các dòng stdin còn lại · MSYS2 biến đối số bắt đầu bằng `/` (như `/quota`) thành đường dẫn ổ đĩa Windows nên đặt `MSYS_NO_PATHCONV=1` phía trước · tìm chữ trong repo có thư mục model/cache nặng luôn dùng `git grep -n` (thêm `--untracked` khi cần) thay cho `grep -r`.

> **Nền tảng** — Windows PowerShell 5.1 (Antigravity): không dùng `&&`/`||` (dùng `;` và kiểm `$LASTEXITCODE`) · chạy script `.sh` qua `Editor/CompileCheck/Tools~/run_bash.py` ngoài sandbox (MSYS2 trong sandbox lỗi `0xC0000022`) · ghi file UTF-8 không BOM qua Python hoặc `[IO.File]::WriteAllText` (tránh `Out-File -Encoding utf8` chèn BOM) · tránh `python -c` có ngoặc/nháy phức tạp bị PowerShell tước dấu `"`, hãy ghi script ngắn vào `scratch/` rồi chạy.

## Selftest

- **Fixture qua ranh giới hai ngôn ngữ / tiến trình** (C# ↔ Python, transcript harness): lấy từ đầu ra thật hoặc đối chiếu từng trường với kiểu bên ghi (chuỗi vs mảng, rỗng vs vắng khoá) và assert trọn giá trị; đột biến chỉ kiểm độ nhạy của test, không chứng minh fixture khớp thật.
- **Bịt đường gọi dịch vụ ngoài theo từng tiến trình con:** thu hẹp `PATH` của subprocess trong selftest/đối chứng (chỉ giữ Python, thêm `git` khi cần) và tự đỏ nếu lọt provider thật để ca đột biến không tiêu tiền hay hạn mức.
- **Cây tạm nhanh và cô lập thật trên Windows:** dùng chung một bản chép sạch của cây (bỏ cache/model nặng), mỗi ca chỉ sửa và khôi phục đúng file chạm · cấp `TMP` rỗng riêng và bọc thư mục dự án giả trong một thư mục cha riêng để code quét thư mục cha không quét nhầm hàng nghìn file `%TEMP%` của máy · đặt biến môi trường cô lập ngay trong lớp dựng fixture (trước ca đầu tiên, kiểm bằng `realpath` hoặc `sys.addaudithook`) và thử trên cây không có sẵn ảnh/model ngoài git để tránh xanh ăn may nhờ dữ liệu thật trên đĩa.
- **Kiểm khoá "chạy đúng một lần" và ngắt ngang lúc ghi:** dưới đa luồng, cho hàm giả ngủ vài chục ms rồi đếm số lượt gọi bằng 1 (trả tức thì làm các luồng nối đuôi nên bỏ khoá vẫn xanh) · kiểm tính nguyên tử bằng tiến trình con tự thoát mã riêng ngay đúng điểm ngắt (`os._exit(9)`, đỏ nếu khác mã để không xanh giả do chết sớm ở `SyntaxError`), và mock lỗi tại hàm của module thay vì vá `os.write` toàn cục.

## Script công cụ

- **Gọi CLI ngoài qua một hàm bọc duy nhất, phán quyết bằng mã thoát và trường có cấu trúc** thay vì khớp câu thông báo dễ đổi; lệnh không tồn tại thì dừng ngay (với Unity pipeline: mã 13 sai lệnh, 2 sai cờ, 6 lỗi thực thi; khi nâng bản thì rà mục *Removed* và chạy `cli_check.py` — `docs/Editor/CompileCheck.md`).
- **Script chấm đầu ra của model/agent chỉ chấm điều prompt đầu vào đã nêu:** đối chiếu danh sách luật/khoá chấm với nguồn sinh prompt trước khi chạy; hai lượt đỏ liên tiếp cùng một lỗi thì dừng soát đầu vào thay vì gọi lại.
- **Gom thao tác git theo lô trên Windows:** mỗi tiến trình `git` tốn 30–120 ms; đọc hàng loạt qua `ls-files -s -z` / `ls-tree -r -z`, ghi qua `update-index --index-info` / `--stdin` và cache truy vấn thư mục cha (số lệnh git ở 2 path và 30 path phải bằng nhau).
- **Phạm vi kiểm khi sửa script Python:** sửa cục bộ chỉ chạy selftest của module bị chạm; khi **xoá hay đổi tên hàm cấp module** (hoặc đổi hàm nền nhiều nơi import), grep `<module>.<hàm>` và `from <module> import` toàn cây rồi chạy trọn bộ selftest của repo.

> **Nền tảng** — thử lệnh ghi git không chạm repo thật: trỏ `GIT_DIR` vào repo rỗng nối `objects/info/alternates` và `HEAD` của repo thật, `GIT_WORK_TREE` trỏ cây thật; khi gọi `cat-file --filters` trên repo rỗng không có index phải truyền `--attr-source=HEAD` để `.gitattributes` có hiệu lực dưới `autocrlf=true`.

## Khoá, ghi file

- **Ghi nguyên tử và ghi nối trên Windows:** `os.replace(tạm, đích)` có thể ném `PermissionError` thoáng qua khi tiến trình khác (Editor, antivirus) đang mở đọc không kèm `FILE_SHARE_DELETE` — bọc vòng thử lại ngắn (vài chục lần × 50 ms), thất bại thì dọn file tạm rồi ném lỗi. Ghi nối `open(…, "a")` từ nhiều tiến trình trên Windows làm đè mất dòng: cần đủ dòng thì mỗi tiến trình ghi file riêng rồi gom, hoặc bọc khoá liên tiến trình.
- **Khoá liên tiến trình của OS:** dùng `msvcrt.locking` khoá 1 byte ở offset xa (`1 << 30`, không chặn đọc) trên Windows và `fcntl.flock` trên POSIX; tuyệt đối không thăm dò bằng `os.kill(pid, 0)` trên Windows vì nó gửi `CTRL_C_EVENT` giết tiến trình. Trong test: giữ biến tham chiếu context manager suốt phạm vi khoá, đóng `with` xong mới `shutil.rmtree`, và trên `.venv` Windows chờ đóng hết `stdout` sau `p.wait()` để tiến trình cháu nhả hẳn handle.
- **Hardlink trên NTFS:** ghi đè tại chỗ (`open("wb")`, `copyfile`) và cờ read-only tác động lên **mọi** tên cùng trỏ một inode (`cv2.imwrite` gặp read-only chỉ trả `False` im lặng — luôn kiểm giá trị trả về); muốn tách riêng một tên thì ghi file tạm rồi `os.replace`, hoặc gỡ/đổi tên riêng bằng `SetFileInformationByHandle` (`POSIX_SEMANTICS` + `IGNORE_READONLY_ATTRIBUTE`).
