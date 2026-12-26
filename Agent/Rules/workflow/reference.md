# workflow — tra cứu

## Git

- **Commit chỉ mang phần của việc mình** (pathspec), không đụng thứ developer đã stage, không `stash` khi còn đường khác ·
  việc nhiều bước chia commit theo nhóm bước, theo thứ tự phụ thuộc, mỗi commit compile sạch.
- **File đổi giữa phiên mà mình không chạm** thì đọc `git log -- <file>`, `git status` trước khi gán nguyên nhân:
  developer và session khác sửa song song, bản họ đã commit thắng bản mình.
- **Con trỏ submodule** — commit trong Horcrux thì commit luôn con trỏ ở dự án — là thứ duy nhất ghi dự án đi với bản Horcrux nào, kể cả khi chỉ đổi skill, tài liệu hay Plan: bỏ
  lại thì máy khác, nhánh khác, phiên agent sau đọc bản cũ, và `git status` luôn bẩn che thay đổi thật. Submodule hay đứng ở
  detached HEAD: commit xong thì đưa nhánh lên commit đó, không để commit không nhánh nào giữ.
- **File trùng với sửa dở của developer** thì tách theo hunk qua một index tạm; soát `git show --stat` sau mỗi commit.
  Commit theo pathspec lấy nội dung working tree, bỏ qua phần đã tách vào index. Công cụ: `docs/Editor/PartialCommit.md`
  (số hunk trôi vì họ sửa tiếp: `save`, `locate`).
  Merge khi index có file đã stage: `merge-audit`.
- **Developer thao tác git song song** (app GUI pull, push, trả stash, commit hay stage giữa lượt): sau một lượt chờ dài,
  trước bước ghi ra ngoài đọc lại `status`, `reflog`, nhánh remote. Commit, stage của người khác chụp cả file agent đang sửa dở: trước báo cáo cuối
  đọc `git log` từ đầu lượt và cột index của `git status --short` ở dự án và submodule, nêu phần nào đã vào commit, phần nào
  đã stage, phần nào còn ngoài.
- **Pathspec:** cây có file, con trỏ của người hay phiên khác thì `partial_commit.py changed --exclude <của họ>` ra danh
  sách, soát, rồi `commit --whole @<danh sách>` (`docs/Editor/PartialCommit.md`): nhận file mới, file xoá, cả hai tên của
  file dời. Tự dựng bằng `git commit -- <paths>` thì file chưa track phải `git add` trước, file đã xoá không `git add`
  được — một path hỏng làm hỏng cả lệnh — và danh sách dò rename mất tên cũ của file dời. Không chạy commit nền.
- **Git báo `index.lock` tồn tại** (Windows, thường do một lệnh git nền bị ngắt): `partial_commit.py lock` nói khoá còn chủ
  hay mồ côi kèm lệnh dời, đúng cả với khoá của submodule; không tự đoán, không xoá khoá, dời rồi thì báo developer. Lệnh
  `commit` báo *ĐÃ THÀNH* thì không commit lại, chỉ chạy lệnh nó in.
- **Đưa file ra khỏi git, giữ trên đĩa:** `partial_commit.py commit --untrack`; `git rm --cached` rồi commit theo pathspec thì
  file vào lại.
- **Trước `git rm`**, soát `git status --short` các đường dẫn sẽ xoá: file đang `M` mang sửa chưa commit, `git rm -f` làm mất hẳn phần ngoài lịch sử — commit riêng hoặc đưa developer duyệt trước khi xoá.
- **Gộp commit khi việc xong:** chỉ gộp commit của chính việc đó, chưa push, liền nhau, không xen commit của người hay phiên
  khác; đã push thì gộp phải force push, hỏi riêng. Commit submodule chưa push mà commit dự án đã push, nhánh hay worktree
  khác trỏ tới cũng phải giữ: gộp qua nó thì checkout commit dự án đó hỏng submodule. Dự án và submodule gộp cùng lượt,
  submodule trước, commit gộp của dự án trỏ tới commit gộp của submodule. Công cụ: `merge_audit.py squash`
  (`docs/Editor/MergeAudit.md`) — tìm mốc giữ từng repo, ghi commit gộp từ cây đỉnh cũ nên không sót file dời, xoá;
  chạy `--dry-run` trước và đưa phần giữ, phần gộp vào báo cáo.

## File nhiễu, worktree

- **File nhiễu:** vào Play hay import làm đổi file không thuộc task (config, scene khởi động, xuống dòng, `.meta` texture
  Unity tự thêm mục platform mặc định): stage theo danh sách file của task. File thường là nhiễu (group Addressables đổi mỗi
  lần mở Editor) vẫn **đọc diff trước khi bỏ**: hash, thời điểm là nhiễu; entry (guid, address) task vừa sinh là phần của
  task — bỏ nó thì nội dung không nạp được mà không lỗi nào báo trước lúc chơi. Cũng vậy với asset **mới** (sprite, atlas,
  `.meta` thư mục) mà prefab, scene của task trỏ tới, kể cả khi luật dự án bảo không stage `.meta` art (luật đó nhắm nhiễu
  reimport): để ngoài thì máy khác mất sprite im lặng. Trước push, bàn giao: `merge_audit.py refs` (`docs/Editor/MergeAudit.md`).
- **Session mở trong git worktree:** Editor và MCP chỉ mở trên checkout chính; worktree thiếu submodule, art chưa track,
  Library. Việc cần Editor thì hỏi ngay đầu task làm ở đâu; được làm ở checkout chính thì giữ kiểu xuống dòng của file gốc,
  không commit nếu developer chưa bảo.

## Đối chiếu

- **Hai câu trả lời chọi nhau:** ví dụ số là một ca mà hai cách hiểu cho hai kết quả khác nhau — hỏi lại bằng lời trừu
  tượng chỉ nhận về hai câu cũ.
- **Chữ người chơi thấy là hành vi quan sát được:** đổi logic không kéo theo đổi nhãn, kể cả khi nhãn cũ nghe lệch nghĩa —
  nêu một dòng.
- **Đổi vai của một khái niệm là đổi mô hình:** soát mọi thứ sinh ra từ vai cũ (cờ, khoá, tên field, nhánh riêng) rồi đề
  xuất trên mô hình mới; đổi tên mà giữ cơ chế cũ là chưa đổi.
- **Thêm dạng, thêm ô hay đổi nghĩa một bản ghi nhiều nơi đọc:** trước khi sửa nơi đầu, grep tên ô và hàm đọc kho ra đủ
  danh sách nơi in, nhập, lọc, brief, gộp, xoá; sửa hết trong một việc, cách in đổi thì qua một hàm chung. Sửa từng nơi lần ra
  thì mỗi lượt đều xanh và đều báo xong: một ca đo 2026-12 mất bốn commit, ba lần xin duyệt, lượt grep cuối vẫn ra năm nơi,
  rồi thêm một nơi nấp sau hàm bọc — hàm nào trả về ô ấy thì grep tiếp nơi gọi hàm. Báo "đã sửa hết" chỉ sau lượt grep cuối.
  Đưa một mục thật qua từng nơi rồi đọc đầu ra: phép kiểm của dạng mới chỉ hỏi phần nó thêm, lỗi nằm ở code cũ ngầm coi chỉ
  có dạng cũ. Hai giả định grep ra được:
  lấy phần tử theo vị trí (`[0]`, `First`); một cờ mang hai nghĩa mà dạng cũ luôn đi đôi — tách cờ, không thêm ngoại lệ
  theo tên dạng. Ô nhập nào cũng chỉ ra được nơi đọc; bước mọi dạng cũ đều có mà dạng mới thiếu thì hỏi cố ý hay sót, cố ý
  thì khai thành dữ liệu cạnh khai báo của dạng.
- Số đọc từ hai file YAML chỉ so được khi quy về một kiểu, hoặc đọc qua API engine.
- Code có nhánh `#if` thì nhánh đang chạy đọc trên assembly đã compile, không suy từ source: define toàn cục và define theo
  phiên bản package chồng nhau chọn nhánh khác điều source gợi ý.
- Hiệu ứng có sẵn mà asset không vẽ (object tắt, thiếu sprite, sai lớp): nêu trước khi thiết kế bản mới đứng trên nó.
- **Giá trị sống ngoài repo** (remote config, server): bản đang chạy là bản ngoài, bản trong repo chỉ là lưới đỡ — nêu cả
  hai bản; nghiệm thu giao developer đối chiếu bằng công cụ so.
- Báo lại lỗi đã sửa làm mất tin vào phát hiện còn đúng.

## Thiết kế

**Ngữ cảnh đã chốt** — tài liệu nêu ở mở đầu, đề xuất nêu trước khi viết Plan: người dùng · mục tiêu · ranh giới · chỗ đặt
· **thứ cố ý KHÔNG làm, kèm lý do** · **quyết định trái trực giác** · **"Mở rộng sau"** — hướng đã tính chưa làm, mỗi dòng
một hướng, kèm bản tạm và Plan nếu có.

**Đề xuất công cụ** một dòng: *việc gì · lặp mấy lần · công cụ trông thế nào · chỗ đặt · công viết · tiết kiệm mỗi lần*.
Developer đồng ý thì viết công cụ, tài liệu tool, cập nhật skill hoặc mở skill mới kèm hàng trong bảng chỉ dẫn.

## Config nháp

Số trong asset, bảng cấu hình, remote config là **nháp của developer** tới khi developer nói chốt. Đổi đơn vị, trục, công
thức: không tự ánh xạ giá trị cũ, không tự dựng đối chiếu để chứng minh "cảm giác không đổi"; giữ **hành vi thuật toán**
bất biến, chứng minh bằng mốc, rồi hỏi giá trị cũ là nháp hay mốc. Chuẩn hoá là **bỏ** neo, không chọn neo tốt hơn; **mẫu
số là đại lượng gốc**, không phải đại lượng đã bị núm khác nhân vào.

## Nghiệm thu

- **Soát diff** — **NT2:** không interface/abstract một implementation cùng assembly, không tham số thiếu caller truyền khác mặc định, không lớp bọc một người gọi (`code-design` › Hình dạng) · **NT3:** mỗi phép tính mới khai được nhịp; ở nhịp mỗi frame (`Update`, `LateUpdate`, `OnGUI`, vòng lặp hot path) không cấp phát (`new` class, LINQ, closure, nối chuỗi, boxing) · **NT4, NT8:** phụ thuộc một chiều dự án → Horcrux, Horcrux không gọi type hay từ vựng dự án (`Agent/Tools~/check_agent.py all`) · **NT5:** grep `GetComponent|Find|AddComponent|Resources\.Load|Bind|Attach` (`editor-first`), mỗi dòng trúng nêu *thời điểm biết được* hoặc chuyển sang Editor.
- **Ca khó** — dò từng nhóm, giữ nhóm hệ có chạm: *biên dữ liệu* (rỗng, một phần tử, chạm giới hạn, trùng, ngoài dải, thứ tự đảo) · *thời điểm, vòng đời* (frame đầu, object huỷ hay tắt giữa chừng, ngắt giữa tween hay `await`, đổi scene, app vào nền hay bị giết) · *chồng và lặp* (hai sự kiện cùng frame, bấm liên tiếp, gọi lại sau khi xong, tái nhập) · *dữ liệu sống lâu* (cài mới, save cũ, phiên sau, remote chưa về — `data-integrity` › Kịch bản bắt buộc) · *ngẫu nhiên* (nhiều seed, seed biên) · *dài hạn* (rò rỉ sau hàng nghìn vòng) · *nền tảng* (nhánh define khác — `compile-check`) · *đường chung* (thêm dạng, nguồn dữ liệu vào chỗ dựng cho dạng cũ — Đối chiếu › Thêm dạng). Ca từng làm hỏng hệ này xếp đầu.
- **Đối chứng:** mỗi bước của thuật toán có ít nhất một case đỏ khi bỏ bước đó, chạy đối chứng một lần; case đỏ oan dạy người đọc bỏ qua màu đỏ. Lỗi chập chờn thì đối chứng với bản chưa sửa trên cùng máy, nhiều lượt, báo tỉ lệ hỏng. **Đợt sửa:** mỗi bản sửa có ca đỏ trên code chưa sửa, chứng minh từng hàm một (`docs/Editor/MutateCheck.md` › `revert`); trả cả đợt cùng lúc thì một lỗi chữ ký che các hàm không ca nào bắt. **Ca từ chối một input** đổi đúng một trường của fixture, giữ nguyên phần còn lại để fixture lớn thêm không làm đột biến sống sót, và so dòng nêu lý do từ chối: chỉ hỏi mã thoát hay "không chạy gì" thì một lỗi khác cũng cho xanh (đã đo). **Đầu vào chọn ở chỗ bản sai ra khác**, không theo số tròn dễ trùng kết quả (vd `23.4 / 1.8` thay vì `300 / 1.2`); phép tính chỉ đọc một vùng thì thử trên dữ liệu nhiễu, nền phẳng che lỗi cắt thiếu lề (đã đo). **Đột biến sống sót** là phép kiểm thiếu: trước khi dựng ca hỏi *bỏ bước này, input sai nào lọt?* Không input nào lọt là bước thừa — bỏ cả bước lẫn ca của nó.
- **Tất định:** phép kiểm không dựa vào giờ thật, frame thật, random không seed, state sót từ lượt trước, thứ tự chạy, biến môi trường của phiên, tiến trình khác trên máy, cổng: trạng thái ngoài thì ca truyền vào. Coi là xanh sau hai lượt liền và vài lượt chạy cùng lúc; lượt đỏ chập chờn giữ trọn output.
- **Số đo:** mắt developer trái số đo thì nghi chỗ đo trước.

## Đo trước–sau

- **Đổi cách tính của một phép đo:** chạy lại xanh chỉ nói bước còn chạy, không nói số giữ nguyên. Lưu kết quả của code cũ
  trước khi sửa, sau sửa so từng giá trị; nối hai lượt theo nội dung của hàng, không theo số thứ tự sinh lúc chạy, bằng
  `docs/Editor/RunDiff.md` (đo 2026-12: 40 bộ chạy lại đều xanh mà 21 kết luận đã chốt mang số khác; không có lượt cũ để
  so thì chỉ nêu được 38/125 số đổi; nối tay thì khoá trùng sinh 82 báo đổi giả).
- **Thêm một bước vào phép đo cũng là đổi cách tính:** đo lại độ chính xác đã ghi trong tài liệu ngay lúc thêm; bước mới làm
  nó kém đi thì phép kiểm vẫn xanh (đo 2026-12: một bước thêm sau đưa sai số từ 0,025 lên 0,033, tài liệu vẫn ghi số cũ).
- **Sai số hai lượt so trên cùng những hàng cả hai có số**, số hàng mất và có lại nêu riêng: tính riêng từng lượt thì phép đo
  từ chối ca khó cũng thành "đúng hơn" (đo 2026-12: tính riêng 0,033 → 0,027, trên cùng hàng 0,032 → 0,028). Đáp án không
  dựng bằng chính bước đang sửa, vì nó dời theo.
- **Kết luận đã duyệt dựa trên số vừa đổi:** so mọi số nó giữ, kể cả số không nằm trong câu chữ; viết lại qua đúng cổng đã
  duyệt nó; vế hết số dẫn thì bỏ, không tìm số khác cho khớp (đo 2026-12: bốn kết luận đổi số, danh sách kê nhanh thiếu số
  của hai cái, và một vế phải bỏ).
- **Sửa thẳng trên thư mục thật, không giữ được bản cũ để so** (đổi format, đổi chỗ chứa): `run_diff.py files` trước và sau, rồi
  `compare --by kind` nói loại file nào đổi byte, file nào mất, có khớp phần đã định không (đo 2026-12: 10.840 file, 3,4 GB, 2,5
  giây; đổi đúng 171 sổ, mất đúng 197 file).

## Heuristic, vét cạn

- **Cách đo và ngưỡng của một heuristic chọn trên ca có đáp án**, không theo cảm tính trước khi có dữ liệu — cách nghĩ
  ra trước chưa thử với ca nào thường hỏng (đã đo hai lần: so nguyên văn từng vế bắt 15/39 khối memory đã nâng, theo cụm
  ba từ bắt 31/39, nhầm 2/34; nới hộp OCR một khoảng cố định ¼ chiều cao kéo khung vào chữ, cap 72 thay vì 39, không nới
  thì cắt viền, nới tới khi mép hộp toàn nền mới đúng). Lấy đáp án sẵn có (quyết định đã ghi, review trước, ảnh thật đo
  tay), so vài cách đo và ngưỡng theo số bắt, số nhầm, ghi số cạnh hằng ngưỡng. Sửa một heuristic đã chạy trên việc thật
  thì chạy lại nó trên **mọi** ca đã có phán quyết, không chỉ ca chọn tay, và soát riêng ca từng được miễn và ca đã duyệt
  (đã đo: sáu ca chọn tay trong mười ba vòng bỏ sót cả hai vòng có đỏ mới). Bộ giữ lại lấy từ việc đã duyệt thường không có
  ca dương: nó đo được số nhầm, không đo được số bắt (đã đo: 0 cờ sai trên 38 ảnh, không ảnh nào có lỗi cần bắt), nên báo
  hai số tách nhau và nói số bắt đang dựa vào bộ nào. Ca dương thật dựng lại được từ lịch sử: bản trước lượt sửa nằm ở
  commit cũ hay trong transcript (`Agent/Tools~/context_audit.py grep`); phép dựng đúng khi không trả lỗi nào về thì ra
  trùng khít bản đã nộp. Bước có gọi model thì lưu từng câu trả lời theo dấu của đầu vào: đổi phạm vi hay cách tính thì
  chấm lại trên câu đã lưu, không gọi lại.
- **Phép đo trên ảnh chưa ai có đáp án thì dựng đáp án:** dán vật thật đã biết mặt nạ lên nền thật, số đo của riêng vật
  ấy là đáp án; đổi cỡ, kiểu, vị trí qua cả hai phía ngưỡng dùng. Kiểm lần hai không dựa vào đáp án dựng: cặp ảnh thật
  chụp cùng một vật trên hai nền khác nhau, hai số phải khớp (đo 2026-12: 900 ca dán, sai số 0,039 còn 0,013; 67 cặp
  thật, lệch 0,058 còn 0,015).
- **Phạm vi của một bước soát tính theo thứ vừa đổi, không theo thứ sắp đưa ra:** lỗi xếp nhầm có thể giữ chính mục của
  nó dưới ngưỡng, mục ấy không ra khỏi bước nên người soát không bao giờ đọc (đo 2026-12 trên sáu lỗi thật: chỉ đọc mục
  sắp đưa ra bắt 3, đọc mọi chỗ vừa xếp bắt 5, số chỗ phải đọc gấp đôi). Thứ bị bỏ sót hẳn, không nằm trong danh sách
  nào, thì cả hai phạm vi đều không thấy: ghi vào *Chưa kiểm*.
- **Đầu vào đã cắt hay nén lại, lệnh đo mới viết xong:** Kiểm trên dữ liệu thật.
- **Đo thời gian thì chạy một mình**, không cạnh bộ test hay việc nặng khác: một phép 1–2 s ra 75–112 s khi đo cùng lệnh
  với sáu lượt test (đo 2026-12).
- **Vét cạn** khi có đáp án xác định được và một dấu hiệu: *sức* (không gian đầu vào lớn) · *thiên kiến* (ca biên khó nghĩ
  hết) · *tầm nhìn* (chứng minh **vắng mặt**, kể cả state nội bộ sai khi màn hình đúng) · *nhất quán chéo* (nhiều bản buộc
  khớp, kể cả trước–sau refactor). Sai ở đó hỏng dữ liệu ghi ra hay thuật toán lõi thì làm luôn; còn lại đề xuất một dòng.
  Biên liệt kê theo Ca khó trước khi chạy. Luật thuần chạy qua eval không vào Play; Play chỉ còn cho wiring và
  đường host. **Đổi mô hình của hệ thì chạy lại mọi dòng kịch bản đã chốt** trên dữ liệu asset thật.

## Kiểm trên dữ liệu thật

- **Cheat mở đường tới kịch bản, không mở nắp kỹ thuật** (`code-design` › tra cứu › Cheat); agent dùng cheat khi nó **không đổi chính thứ đang
  kiểm**, báo cáo nêu cheat nào và vì sao.
- **Wire format** kiểm qua đúng cửa đọc–ghi hệ dùng, không gọi serializer trực tiếp — setting của serializer là một phần
  của format. **State đầu** (cài mới, save cũ) dựng qua đúng đường hệ tạo ra nó, không `new` trong test.
- **Case khẳng định "luôn"** chọn input mà bảo đảm có hiệu lực — input ngẫu nhiên rơi vào ca biên được phép thì đỏ oan.
- **Đầu vào của phép đo giữ không nén mất:** cắt, lưu lại, đổi cỡ trước khi đo có thể xoá đúng dấu hiệu cần đo mà số ra vẫn
  trông hợp lý. Bước chuẩn bị ghi không mất dữ liệu; buộc phải nén thì đo một ca trên cả bản gốc lẫn bản đã chuẩn bị (đo
  2026-12: cắt video bằng nén thường, bản dựng có 46% frame lặp đọc còn 22%; lưu lại ảnh JPEG chất lượng 88, phép đếm mất
  một phần ba số dấu nhỏ).
- **Lệnh đo mới chạy thử cả ở chỗ nó không được viết cho:** quét lưới vùng × tham số trên vài bản ghi thật khác nhau, chỉ
  tìm thứ không cần đáp án — ném lỗi, cảnh báo chia cho 0 hay trung bình rỗng, kết quả "có" ở chỗ không có (đo 2026-12:
  selftest xanh, một lượt quét ba bản quay ra hai lỗi như vậy).
- **Thu hẹp một phép kiểm để một ca thật hết đỏ oan:** làm hỏng chính ca ấy theo từng kiểu phép kiểm phải bắt (với tông màu:
  tối đi, mất màu, quá bão hoà) rồi chạy lại, phải đỏ hết; ca thật từng đỏ đúng cũng vẫn đỏ. Vùng đo đổi thì mẫu đem so đổi
  theo cho cùng loại (đo 2026-12: đo riêng khung popup mà vẫn so với ảnh cả màn thì đỏ oan tiếp; so với ảnh cắt khung thì ca
  thật xanh, ba bản làm hỏng đều đỏ).
- **Chỗ nhiều vật chồng nhau trên ảnh** thì định vị vật bằng toạ độ runtime của nó ở frame đó rồi mới lấy mẫu.
- **Điều kiện đo** (chế độ render, đơn vị, quality): số trong tài liệu mang theo đơn vị và điều kiện nó được đo; công cụ
  kiểm đổi điều kiện (chụp ở chế độ render khác) không chứng minh gì cho điều kiện kia.
- **Play qua công cụ chạy trên save thật của developer:** sao lưu đúng các key sẽ chạm trước khi vào, trả lại và so khớp
  trước khi báo (`docs/Editor/Probe.md`). Dừng ở phần tĩnh (code, YAML, eval không vào Play) khi thứ cần kiểm developer cảm
  được.
- **Test trên asset nội dung** (thứ người khác đang sửa): phạm vi định bằng quy ước game và tool cùng dùng (thư mục, label),
  không theo kiểu — `FindAssets("t:<Type>")` không giới hạn thư mục nhặt cả nháp, bản đóng băng, asset của người khác.
  Khẳng định cố định dùng fixture đóng băng trong thư mục test; test cố ý chạy trên dữ liệu sống chỉ khẳng định tính chất
  đúng với mọi dữ liệu hợp lệ. Đỏ mà code không đổi thì chạy lại trên bản asset ngày viết test (lấy từ git) để tách lỗi dữ
  liệu khỏi lỗi code; golden đổi vì field thêm, bớt thì ghi lại kèm cách dựng JSON cũ khớp hash cũ.
- **Hướng dẫn developer tự làm cũng là output phải nghiệm thu:** mỗi giá trị, thứ tự, tên ô đã dựng thử trên engine.

## Subagent

Mỗi subagent nạp lại phần nền trước dòng việc đầu: chỉ dùng khi việc song song thật, hay soát chéo; việc vài lệnh thì tự
làm. Subagent là ngữ cảnh trắng: prompt **tự chứa như một giai đoạn của Plan** — trích đoạn luật cần, đường dẫn file sẽ
chạm, tiêu chí nghiệm thu; thiếu thì báo về, không tự đi đọc luật — trừ **code nó sẽ sửa**.

- **Chạy Plan bằng subagent:** hỏi gộp một lần trước task đầu (nhánh, commit mỗi task, điểm dừng) rồi chạy liền · mỗi
  subagent commit task của nó bằng pathspec · mọi bước chơi thử và duyệt art gom thành một kịch bản cuối · review mỗi task
  loại commit ngoài Plan chen giữa.
- **Soát chéo khi bằng chứng là phán đoán và sai thì đắt** (soát merge, duyệt Plan, review diff lớn, khớp ảnh với demo):
  agent làm đã tin kết luận, đọc lại chỉ thấy điều xác nhận nó. Subagent soát nhận **vật** (diff, ảnh, file, tiêu chí),
  không nhận kết luận; agent làm phân xử từng phát hiện bằng bằng chứng, nêu cả phát hiện bác bỏ. Nhiều mục thì mỗi mục
  một câu trả lời kèm trích nguyên văn để script kiểm; lệch với bản nháp thì sửa nháp hoặc viết lý do.
- **Đợt soát rồi sửa script nhiều module:** subagent soát chỉ đọc, mỗi module một subagent; mỗi phát hiện mang *input →
  kết quả sai*, nhãn đã tái hiện hay chỉ đọc, độ nặng, ca selftest sẽ giữ bản sửa; kèm danh sách phát hiện đã cân rồi bác,
  để agent chính không soát lại. Agent chính phân xử, rồi subagent sửa theo module, file không chồng nhau, mỗi bản sửa một
  ca đỏ-trước. Fixer trả về thì agent chính tự chạy, không tin báo cáo: đỏ-trước từng hàm (Nghiệm thu › Đối chứng) · cả bộ
  selftest của repo, không chỉ bộ con: bản sửa của module này làm đỏ ca của module khác (đã đo: đổi một phép đo viền làm
  đỏ ca đối chứng ở module giao hàng) · bộ ca đối chứng cũ (`old` của ca không còn khớp code mới) · phép đo trần của repo:
  ca đỏ-trước làm số dòng tăng, đo sau mỗi module và hỏi nâng trần ngay một lượt (đã đo: đo một lần ở cuối, sáu trần
  đỏ cùng lúc chặn commit tới khi developer trả lời).
- **Subagent nền dùng chung browser pane:** lệnh không có `tabId` đi vào tab đang ở trước. Agent chính mở tab riêng và
  truyền `tabId` trong mọi lệnh. Brief nghiên cứu web chỉ cho tìm kiếm và tải trang.
- **Báo cáo subagent cần giữ làm bằng chứng** (khảo sát, nghiên cứu mà quyết định sau dựa vào): trích nguyên văn từ
  transcript vào file trong repo bằng `Agent/Tools~/context_audit.py digest --show <#> --full`, đầu file ghi là output model
  chưa kiểm; không gõ lại qua model — tốn output, và bản gõ lại đã là bản tóm, mất câu trích.
- **Brief nêu công cụ cho thao tác subagent sẽ làm:** subagent không đọc luật nên không biết công cụ Horcrux, tự viết
  tay và vấp lại lỗi công cụ đã xử lý (đã đo 2026-12, một lượt Plan 15 subagent: heredoc thay chuỗi thay `text_edit.py`,
  commit hỏng vì file mới chưa `git add`, Run In Background bật qua MCP không trả; heredoc và cài đặt Editor nay có hook nhắc). Brief có dòng *Công cụ*: sửa chữ
  nhiều chỗ `text_edit.py` · commit `partial_commit.py`, hay `git add` file mới trước · đỏ-trước của bản sửa
  `mutate_check.py revert`, không trả cả file về bản cũ · vào Play qua runner `Probe` ·
  kiểm `verify.sh` (lệnh đầy đủ).

## Phiên mới

> **Nền tảng** — mỗi lượt gọi model gửi lại cả context; cache rút giá đọc lại, không rút số token phải xử lý. Phiên mới có
> **sàn** (system prompt, schema tool, file hướng dẫn) cộng phần **nạp lại** (luật theo bảng chỉ dẫn, brief, code cần đọc).
> Phiên *fork* mang nguyên hội thoại, sàn của nó là context lúc fork — không giảm gì; chỉ phiên trắng kèm brief mới giảm.
> Compact giữ context dưới trần nhưng làm rơi chi tiết và buộc đọc lại nền.

Đo phiên đang chạy: `Agent/Tools~/context_audit.py sessions --last 1` (sàn, context lượt cuối, đỉnh). **Tách để giữ chất
lượng và chạy song song, không phải để bớt token:** 14 phiên Claude Code dài (2026-12-25, `context_audit.py split --last
14`): sàn ~91k token · ngay sau compact ~131k, bằng sàn cộng phần phiên mới phải nạp lại · 19 lượt giữa hai lần compact ·
mô phỏng tách ở 180k không bớt gì khi nạp lại ~25k, gấp đôi khi ~50k. Thứ bớt token là lượng mỗi lượt thêm vào (trung vị
~7k): đọc đúng đoạn cần, gộp phép đo vào một lệnh. Nên tiêu chí là brief ngắn, không phải ngưỡng. Harness, sàn hay cách
làm đổi thì đo lại bằng lệnh đó trước khi sửa mục này.

- **Dấu hiệu phiên đã dài:** đã compact · context lượt cuối từ khoảng gấp đôi sàn · phần lớn context là log, số đo, file của
  phần đã xong.
- **Chỗ nối tốt:** sau khi chốt kịch bản hay Plan · sau mỗi giai đoạn Plan đã commit · sau Nghiệm thu, trước việc kế tiếp.
- **Không tách:** brief phải kể lại phần lớn điều vừa tìm ra · phần còn lại vài lượt là xong · đang dò lỗi, giả thuyết và
  dấu vết nằm trong context.
- **Brief tự chứa như giai đoạn Plan** (cùng chuẩn prompt Subagent, cả dòng *Công cụ*): kịch bản, phạm vi đã chốt ·
  quyết định kèm lý do, phương án đã loại · nhánh, commit, file đã chạm · việc còn lại, tiêu chí nghiệm thu, chỗ dừng
  hỏi. Trỏ đường dẫn, không chép code; phiên mới tự đọc luật theo bảng chỉ dẫn và khảo sát lại code nó sửa.
- **Một câu hỏi chỉ hỏi ở một phiên**, phiên giữ ngữ cảnh của nó: developer trả lời ở nơi câu hỏi hiện ra, phiên khác
  không thấy. Brief ghi câu đang chờ ở phiên nào, dặn không hỏi lại; trước khi ghi một quyết định là đã chốt, đọc câu
  trả lời ở mọi phiên đã hỏi (đã đo 2026-12: ba lần một câu hỏi ở hai phiên, hai lần hai câu trả lời khác nhau).
- **Đề xuất sửa luật, công cụ chung khi nhiều phiên cùng chạy:** duyệt và áp từng cái ngay; phải chờ thì giữ bằng lời
  (*file · sửa gì · vì sao*), tới lúc áp mới dựng diff — patch để chờ hỏng khi phiên khác commit cùng file (đã đo 2026-12:
  phải dựng lại và duyệt lần hai).
- **Trước khi rời phiên:** commit hoặc nêu rõ trạng thái working tree · chưng cất bài học (Bàn giao) — phiên mới không thấy
  hội thoại.
- **Cách đề xuất:** harness có công cụ mở phiên thì đề xuất qua đó, một phần một phiên; không có thì đưa brief trong một
  khối để developer dán. Phiên song song cùng checkout chỉ chạm file phần mình, commit bằng pathspec (Git); phép kiểm
  đỏ ở file phần khác thì ghi *file · sửa gì · phiên giữ* vào bàn giao và báo phiên đó, không sửa hộ — phiên giữ có thể
  đang viết lại file hay đã sửa ở commit riêng.

## Học cách triển khai

Lượt developer đồng ý ở cuối bàn giao (`workflow` › Bàn giao). Chưng cất lúc bàn giao nhìn chỗ vấp; lượt này quét cả thứ
agent tự viết ra trong task: đoạn viết tay lặp lại là ứng viên công cụ dù không vấp lần nào (đã đo: task giữ vùng dim
chạy trơn, chỉ một lỗi công cụ, lượt quét vẫn ra một bài học UGUI và bốn hàm giả lập chạm cho công cụ đo Play).

- **Nguồn:** `Agent/Tools~/context_audit.py digest` của phiên này và từng phiên nó mở (`--session <id>`); mục *lỗi công
  cụ* là chỗ vấp, mục *script tạm* là ứng viên công cụ. Phiên con đã archive thì đọc file bàn giao nó ghi trong repo.
- **Mỗi điều qua cổng ghi `lessons`**, khái quát trước: cơ chế lên tầng chung, từ vựng dự án ở `docs/agent-memory/`.
- **Mỗi script tạm qua `reuse-gate`** (phiên khác có tự viết cùng thứ đó không: `context_audit.py grep`): phần cơ chế (khung đo, giả lập input, đọc trạng thái) thành API của công cụ Horcrux
  đang có — mở rộng, không thêm file cạnh — kèm tài liệu tool; phần đưa game tới trạng thái cần đo thành kịch bản ở dự án
  (thư mục công cụ của dự án, README có bảng đọc kết quả). Nghiệm thu: chạy lại kịch bản bằng API mới, kết quả khớp bản
  viết tay.
- **Plan của task còn chờ gõ** thì thêm bước chạy kịch bản đó vào khối Chuyển dự án.

## Công cụ

> **Nền tảng** — Python trên Windows: console mặc định cp1252 nên in tiếng Việt ném lỗi encode giữa lượt; `-I` bỏ qua
> `PYTHONIOENCODING` và bỏ site-packages của user (nơi `pip install --user` đặt OpenCV, numpy). Script chỉ dùng thư viện
> chuẩn chạy `python -X utf8 -I`; script cần gói bên thứ ba chạy `python -X utf8 -P` (vẫn chặn thư mục script khỏi
> `sys.path`), đúng cờ tài liệu tool ghi; script tự viết thì `sys.stdout.reconfigure(encoding="utf-8")` ở đầu. Stdin
> cũng cp1252: tiến trình con Python đọc lời gửi qua stdin (CLI giả trong selftest, script nhận prompt) thì chữ Việt vỡ
> mà không báo lỗi, ca so chữ đỏ hay xanh sai; thêm `sys.stdin.reconfigure(encoding="utf-8")` (đo 2026-12).

> **Nền tảng** — các lời gọi công cụ trong cùng một lượt không chờ nhau thành công: ghi file (`Write`/`write_file`) bị từ chối (file chưa đọc, đã đổi từ
> lần đọc) hay lệnh sửa bị hook chặn thì lệnh cạnh nó, kể cả lệnh chạy nền, vẫn chạy, trên file cũ hoặc file không có (2026-12: một spec sửa file bản cũ được áp vào code;
> bốn lệnh khác hỏng vì file chưa ghi; 41/59 lần hook chặn, lời gọi sau vẫn chạy). Lệnh dùng file vừa ghi, hay chỉ đúng khi
> lệnh trước đã qua (commit, ghi "đã xong"), thì gửi ở lượt sau, hoặc ghi ra tên file mới.

> **Nền tảng** — terminal sandbox của harness trên Windows (Antigravity): chỉ tách chạy ngoài sandbox đúng **một** lệnh
> thật sự cần — lệnh chạm Unity CLI/Pipeline (port local), `adb`, script `.sh` qua Git Bash (`run_bash.py`, vì MSYS2
> crash `0xC0000022` trong sandbox), lệnh ghi vào `.git/` (`git add`/`commit`/`checkout` bị chặn `.lock`), hoặc script
> Python tạo Windows junction (`_winapi.CreateJunction` → `WinError 5`) hay đọc `~/.gemini/`, `~/.claude/` ngoài thư mục
> brain của phiên hiện tại (`PermissionError`). Giữ dạng một lệnh đơn theo tiền tố gọn (không `Push-Location`, `;`, `$VAR`,
> `$(...)`) để người dùng bấm **Always Allow** một lần. Mọi bước pure Python khác, `git status`/`diff`/`log`, `dotnet`,
> `plan_check.py` giữ trong sandbox; không đánh cả chuỗi lệnh.

> **Nền tảng** — `<(…)` của Git Bash đưa cho chương trình một đường `/proc/<pid>/fd/…` mà Python của Windows không mở được
> (`FileNotFoundError`): ghi kết quả ra file rồi đưa đường file đó.

> **Nền tảng** — harness có thể từ chối lệnh xoá (`rm -rf` trong `Assets`, `AssetDatabase.DeleteAsset` trong eval,
> `git checkout -- <file>`) và chặn cả cụm lệnh gộp cùng; thử lại cùng ý định không qua. Tách lệnh xoá khỏi lệnh sửa để
> phần sửa vẫn chạy; bước xoá (trong Project window, để `.meta` đi cùng) và bước trả file giao developer ở mục thao tác
> Editor cuối báo cáo. Chế độ auto chặn cả lệnh chuyển dữ liệu ngoài git vào Thùng rác bằng PowerShell
> (`Microsoft.VisualBasic` `SendToRecycleBin`) dù developer đã duyệt danh sách xoá, kể cả khi bỏ cờ `-ExecutionPolicy`;
> `rm -rf` đúng danh sách qua được khi developer chọn xoá hẳn. Bị chặn lần đầu thì dừng, không thử biến thể: đưa
> developer lệnh tự chạy (lấy lại được) hoặc hỏi xoá hẳn.

> **Nền tảng** — chế độ auto của Claude Code trả "gave no verdict … without its leading cd" khi các lệnh shell gọi trong
> cùng một lượt `cd` tới thư mục khác nhau (đo 2026-12, hai phiên): lệnh đầu dời shell, lệnh sau chưa được xét. Không
> phải từ chối: gửi lại đúng lệnh đó một lần, một mình. Tránh bằng cách để cả lượt đứng một thư mục, repo khác thì
> `git -C <repo>` và đường dẫn đầy đủ.

## Lệnh chạy nền

> **Nền tảng** — lệnh chạy nền sống theo tiến trình của phiên (app desktop Claude Code, đo 2026-12 bằng
> `Agent/Tools~/context_audit.py background`: 6 trên 34 lệnh nền không có kết quả, 4 `killed`, 2 `stopped`): lượt kết
> thúc mà phiên bị đóng thì lệnh nền và tiến trình chờ nó bị dừng, lượt sau mới báo `stopped`; bị dừng là chưa có kết
> quả, chạy lại. Phiên còn mở thì harness gọi lại agent khi lệnh xong (đo 2026-12, cùng lệnh: 23 trên 133 lệnh nền xong
> sau khi agent đã kết lượt, đều được báo; Antigravity chưa đo). Tiến trình con `&` của một lệnh chạy nền chết cùng
> lệnh đó, để lại log rỗng: mỗi việc dài một lệnh chạy nền riêng (`run_in_background` / `WaitMsBeforeAsync`); các phần
> ngắn song song thì `&` rồi `wait` trong cùng một lệnh thường.

Đo 2026-12-26 trên 59 phiên của hai dự án (đo lại: `Agent/Tools~/context_audit.py shell-time`, mẫu lệnh kiểm của dự án
qua `--check`): lệnh kiểm chiếm 45–55 % thời gian chờ shell; 105 lệnh dựng vòng `sleep` đứng chờ lệnh nền, mỗi lệnh
1–3 phút.

- **Chọn phạm vi trước khi chạy một lượt kiểm dài:** đối chiếu danh sách ca với diff, chạy ca có bước bị chạm, ca còn lại
  nêu tên ở *Chưa kiểm* (đo 2026-12: chạy trọn 84 ca bị sót, 28 ca sai nhóm nên mỗi ca 4–5 phút).
- **Không đứng chờ:** lệnh nền đang chạy thì làm phần việc không cần kết quả của nó; hết việc thì nói một dòng đang chờ
  gì rồi kết lượt, harness gọi lại. Mỗi lượt gọi chỉ để hỏi đã xong chưa gửi lại trọn context: harness không gọi lại thì
  chờ bằng một lệnh, không nhiều lượt `sleep` ngắn.
- **Giao developer lượt kiểm họ chạy rẻ hơn:** trọn bộ trước push hay merge, lượt dài mà bước kế không cần kết quả, phép
  cần Editor đang ở tay developer. Báo ngay lúc tới bước đó, kèm một dòng lệnh chạy nguyên văn được và dòng phán quyết
  cần dán lại; terminal của developer không tốn hạn mức, không gửi lại context. Developer chưa trả lời thì phần đó nằm ở
  *Chưa kiểm*, không tự chạy bù.
- **Lọc dòng kết quả khỏi log gộp `2>&1`:** thư viện native (`onnxruntime`, CUDA) in `stderr` bằng UTF-16, byte NUL dính vào đầu
  dòng kết quả nên `startswith` đếm hụt (đo 2026-12: 8 dòng đỏ thay vì 9). Tách `stderr` ra file riêng, hay bỏ NUL trước khi
  lọc; so hai lượt bằng trọn tập dòng, không bằng số đếm.

## Shell trên Windows

> **Nền tảng** — Claude Code trên Windows trước 2.1.340: Bash tool đổi `\\` thành `\`, heredoc dài có lúc đứt (`unexpected
> EOF while looking for matching`, không ghi gì). Hết cả hai ở 2.1.358 (đo 2026-12); gặp lại thì cập nhật, không thêm luật né.

> **Nền tảng** — thay chữ ở nhiều chỗ, nhiều file thì ghi spec (bản vá chữ viết nguyên văn, hoặc JSON) rồi chạy `text_edit.py` (`docs/Editor/TextEdit.md`), không viết script Python thay chuỗi tay: `Path.write_text` trên Windows đổi mọi LF thành CRLF; hook trước lệnh shell chặn lần đầu.

> **Nền tảng** — bash đọc file script dần trong lúc chạy (đo 2026-12): file bị ghi đè giữa lượt (phiên khác sửa, `git`)
> thì phần còn lại chạy lệch — lỗi cú pháp ở dòng không sai, lệnh đã chạy chạy lại. Kết quả in trước dòng lỗi vẫn dùng
> được, bước sau đó không chạy. Script chạy lâu bọc thân sau `set -u` trong `{ … exit; }` để bash đọc hết trước khi chạy.

> **Nền tảng** — Git Bash: `grep` đọc file ở chế độ text nên bỏ CR trước khi so — `grep -c $'\r'` ra 0 trên file toàn CRLF,
> `grep -Uc $'\r'` ra đúng (đo 2026-12, file 114 dòng: 0 và 114). Soát đuôi dòng bằng đếm byte (`open(f, 'rb')`, đếm
> `b'\r\n'`) hoặc cảnh báo `CRLF will be replaced` của `git diff`; số 0 từ lệnh shell không chứng minh file là LF.

> **Nền tảng** — mã thoát của một pipeline là của lệnh cuối: `<check> | tail -1 && git commit` vẫn commit khi check đỏ (đã đo
> 2026-11). Check chạy riêng, đọc dòng kết quả, rồi commit ở lệnh khác.

> **Nền tảng** — Windows PowerShell 5.1 (shell mặc định của Antigravity Windows): không hỗ trợ `&&`/`||` (dùng `;` và kiểm
> `$LASTEXITCODE`), `bash` thường không có trên PATH và Git Bash (MSYS2) crash `0xC0000022` trong Windows sandbox → chạy
> script `.sh` qua `Editor/CompileCheck/Tools~/run_bash.py` ngoài sandbox; `Out-File -Encoding utf8` ghi BOM, cần ghi
> UTF-8 không BOM thì dùng Python hoặc `[IO.File]::WriteAllText`; `python -c "..."` có `{}`, `[...]`, `\"` hay `python -c '...'` chứa `"` bị PowerShell tách hoặc tước dấu `"` trước khi tới `python.exe` → viết script ngắn ra file ở `scratch/` rồi chạy.

> **Nền tảng** — Git Bash (MSYS2) đổi đối số mở đầu bằng `/` thành đường dẫn Windows trước khi chuyển cho file `.exe`:
> lệnh gạch chéo của một CLI (`<cli> -p /quota`) tới nơi thành `D:/Program Files/Git/quota`. Với CLI agent, lời gọi đó
> thành một câu hỏi thường và tốn một lượt hạn mức. Gõ `MSYS_NO_PATHCONV=1` trước lệnh; script gọi qua `subprocess`
> không bị đổi.

> **Nền tảng** — Python trên Windows in xuống dòng CRLF khi ra pipe hay file; `while read -r`, `mapfile` giữ `\r` ở cuối, tên
> đưa sang lệnh kế sai một ký tự không nhìn thấy (đo 2026-12: "không có ca" cho tên ca có thật). Lọc `tr -d '\r'` trước vòng đọc.

> **Nền tảng** — trong vòng `while read … done <<< "$list"` (hay `< file`, `cmd | while read`), lệnh ngoài trong thân vòng
> thừa hưởng stdin của vòng; lệnh nào đọc stdin (CLI, `ssh`, `ffmpeg`) nuốt các dòng còn lại, vòng chỉ chạy lượt đầu mà
> không báo gì. Lệnh ngoài trong vòng đọc dòng nhận `< /dev/null`; đo bằng số lượt thật chạy, không bằng mã thoát.

> **Nền tảng** — `grep -r` đọc cả thứ git bỏ qua: model, môi trường ảo, cache. Đo 2026-12 trên một thư mục công cụ có 142
> file theo dõi nhưng 20.934 file, 16,6 GB trên đĩa: `grep -r` quá 120 s, `git grep` 0,1–0,2 s (lượt đầu của phiên
> tới 41 s). Tìm trong repo dùng `git grep -n <mẫu> -- <thư mục>`; file chưa add thì thêm `--untracked`.

## Selftest

- **Dữ liệu đi qua ranh giới hai ngôn ngữ hay hai tiến trình** (C# ghi, Python đọc; harness ghi transcript): không trình biên
  dịch nào so hai đầu, nên fixture chép từ đầu ra thật hay đối chiếu từng ô với khai báo kiểu ở bên ghi (chuỗi hay danh
  sách; trống là `""`, `[]` hay thiếu ô), và so trọn giá trị nhận được. Ca đột biến chứng minh phép kiểm bắt được lỗi,
  không chứng minh fixture giống thật.
- **Bịt đường gọi dịch vụ ngoài trong selftest và đối chứng:** selftest chạy CLI có gọi model hay dịch vụ ngoài thì bịt `PATH` của tiến trình con (chỉ giữ thư mục Python, thêm `git` khi cần) và tự đỏ nếu vẫn thấy provider — tránh lượt đối chứng xoá nhầm cổng chặn rồi gọi dịch vụ thật tốn hạn mức. Bịt theo từng lệnh, không `export` làm mất lệnh shell sau.
- **Cây tạm dùng chung cho selftest trên Windows:** chép cả trăm file mỗi ca bị quét chống virus ở lần mở đầu; dùng chung một bản chép trọn cây (trừ cache, model — không duy trì danh sách thư mục viết tay dễ lệch khi thêm import), mỗi ca chỉ sửa rồi khôi phục đúng file chạm (đối chứng bỏ bước khôi phục phải đỏ).
- **Thư mục giả của ca nằm trong thư mục cha riêng của nó:** code quét thư mục cha của dự án hay job, mà ca đặt dự án thẳng trong `tempfile`, thì quét cả thư mục tạm của máy; ca vẫn xanh, chỉ chậm theo số mục ở đó (đo 2026-12: 0,7 s thành hơn 2 phút với gần 8.000 mục). Bộ chạy ca thì cho mỗi ca một `TMP` riêng, trống.
- **Bước phải làm đúng một lần trước khi mở luồng** (soát tiền, nạp cache): bản giả trong test trả ngay thì bỏ bước ấy đi test vẫn xanh, vì luồng đầu làm xong trước khi luồng khác hỏi. Cho bản giả ngủ vài phần mười giây rồi đếm số lần gọi, phải đúng một (đo 2026-12: ca đột biến từ xanh thành đỏ).
- **File ngoài fixture có sẵn trên đĩa làm ca xanh hộ:** công cụ đọc thứ git không giữ (ảnh, model, cache), hoặc ca dựng gốc giả
  mà một module nạp muộn vẫn trỏ gốc thật. Ca tự dựng đúng trạng thái cần hỏi (sổ nêu một file không ở đâu cả; mỗi đuôi khai
  báo một file) và gọi đúng hàm quy trình gọi; dữ liệu vừa rời git thì chạy bộ ca một lượt trên bản clone trắng (đo 2026-12:
  một ca đột biến lọt; một ca xanh nhiều tuần nhờ ba ảnh thật, đỏ ngay khi ảnh rời git).

## Script công cụ

- **Gọi công cụ ngoài qua một hàm, xét thành hay hỏng bằng mã thoát, trường có cấu trúc** — bản mới đổi câu báo, tên lệnh thì nhánh so chữ im lặng không vào. Buộc so chữ thì giữ nguyên văn câu thật làm ca kiểm; đọc file chương trình khác ghi thì chỉ nhận loại dòng đã biết. Lệnh không tồn tại thì dừng ngay, không thử lại (`com.unity.pipeline`: mã 13 là sai tên lệnh, 2 là sai tên cờ, 6 là lệnh chạy mà lỗi); đỡ hai bản thì gọi lệnh mới, gặp mã đó mới gọi lệnh cũ. Nâng bản công cụ: đọc mục *Removed* của changelog, grep tên bị bỏ, chạy tay mỗi lệnh script gọi một lần; với Unity CLI, `cli_check.py` (`docs/Editor/CompileCheck.md`) canh tên lệnh, tên cờ, không canh hình dạng kết quả.
- **Hỏi, ghi git một lượt cho cả danh sách:** trên Windows mỗi lệnh git mất 30–120 ms, vòng lặp mỗi path một lệnh thành nhiều
  phút khi commit nghìn path, mà ca thử vài path không lộ ra. Nạp `ls-files -s -z`, `ls-tree -r -z` thành bảng; ghi bằng
  `update-index --index-info`, `--stdin`; câu hỏi lặp lại (thư mục cha của mỗi path) thì nhớ câu trả lời. Ca kiểm: số lệnh git ở 2 path
  và 30 path phải bằng nhau (đo 2026-12: 300 path 36 giây còn 2,7; một chỗ khác hỏi 1.144 lần về 120 thư mục, 40 giây).
- **Xoá hàm cấp module trong Python:** grep `<module>.<hàm>` và `from <module> import` trên cả cây rồi chạy trọn bộ selftest của repo, không chỉ bộ con của file vừa sửa.

> **Nền tảng** — thử lệnh ghi git mà không chạm repo thật: `GIT_DIR` trỏ một repo rỗng mượn kho object
> (`objects/info/alternates`) có `HEAD` của repo thật, `GIT_WORK_TREE` trỏ cây thật. Repo rỗng không có index nên
> `git cat-file --filters` bỏ qua `.gitattributes`, không báo gì: file LF đọc ra CRLF dưới `autocrlf=true`; gọi
> `git --attr-source=HEAD cat-file --filters` thì đúng (đo 2026-12, git 2.55).

## Khoá, ghi file

- **Ghi nguyên tử trên Windows:** `os.replace(tạm, đích)` ném `PermissionError` khi tiến trình khác (như Editor) đang mở đọc `đích` không kèm `FILE_SHARE_DELETE` — bọc vòng thử lại ngắn (vài chục lần × 50 ms), hết lượt thì xoá file tạm và ném lỗi.
- **Ghi nối từ nhiều luồng, tiến trình trên Windows đè mất dòng của nhau** (`open(…, "a")`; đo 2026-12: 4 tiến trình × 300 dòng còn 970/1200, một selftest đỏ chập chờn 8% số lượt vì nó): số dòng phải đúng thì mỗi lượt ghi một file riêng rồi gom, hoặc giữ khoá liên tiến trình quanh lần ghi.
- **Khoá liên tiến trình:** dùng khoá của hệ điều hành trên file cố định (`msvcrt.locking` khoá 1 byte ở offset xa như `1 << 30` trên Windows để không chặn đọc file; `fcntl.flock` trên POSIX), không dùng file PID (`os.kill(pid, 0)` trên Windows gửi `CTRL_C_EVENT` thay vì thăm dò). Trong test Python, giữ tham chiếu biến tới context manager (`with` hoặc gán biến sống suốt tiến trình) để GC không đóng generator nhả khoá sớm. Trên Windows, `shutil.rmtree` thư mục chứa file khoá phải chạy sau khi thoát `with` đóng handle (POSIX cho xoá file đang mở, Windows báo `PermissionError`); trong test trên `.venv` (launcher stub sinh tiến trình cháu giữ khoá), `p.kill(); p.wait()` có thể trả về trước khi tiến trình cháu nhả `msvcrt.locking` — kiểm tranh chấp khoá bằng `with` cùng tiến trình, còn khi buộc kiểm tiến trình con thì chờ đóng pipe (`p.stdout.read()`) sau `wait()`.
- **Hardlink trên NTFS** (một bản byte, nhiều tên; đo 2026-12): ghi tại chỗ qua một tên (`open('wb')`, `copyfile`) đổi byte của mọi tên;
  `os.replace` thì chỉ đổi tên đó. Cờ chỉ đọc cũng nằm ở file, đặt hay bỏ ở một tên là ở mọi tên: có cờ thì `open` ghi, `os.replace`
  đè, `os.remove`, `rmtree` ném `PermissionError`, byte còn nguyên, riêng `cv2.imwrite` chỉ trả `False` và `cv2.VideoWriter` chỉ
  `isOpened()` sai, nên soát giá trị trả về. `copy2` chép cả cờ, `copyfile` không. Xoá, thay một tên mà không mở khoá các
  tên kia: `SetFileInformationByHandle` với `FileDispositionInfoEx`, `FileRenameInfoEx`, cờ `POSIX_SEMANTICS` kèm `IGNORE_READONLY_ATTRIBUTE`.
