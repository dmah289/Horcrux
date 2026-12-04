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
  Commit theo pathspec lấy nội dung working tree, bỏ qua phần đã tách vào index. Công cụ: `docs/Editor/PartialCommit.md`.
  Merge khi index có file đã stage: `merge-audit`.
- **Developer thao tác git song song** (app GUI pull, push, trả stash, commit hay stage giữa lượt): sau một lượt chờ dài,
  trước bước ghi ra ngoài đọc lại `status`, `reflog`, nhánh remote. Commit, stage của người khác chụp cả file agent đang sửa dở: trước báo cáo cuối
  đọc `git log` từ đầu lượt và cột index của `git status --short` ở dự án và submodule, nêu phần nào đã vào commit, phần nào
  đã stage, phần nào còn ngoài.
- **File nhiễu:** vào Play hay import làm đổi file không thuộc task (config, scene khởi động, xuống dòng, `.meta` texture
  Unity tự thêm mục platform mặc định): stage theo danh sách file của task. File thường là nhiễu (group Addressables đổi mỗi
  lần mở Editor) vẫn **đọc diff trước khi bỏ**: hash, thời điểm là nhiễu; entry (guid, address) task vừa sinh là phần của
  task — bỏ nó thì nội dung không nạp được mà không lỗi nào báo trước lúc chơi. Cũng vậy với asset **mới** (sprite, atlas,
  `.meta` thư mục) mà prefab, scene của task trỏ tới, kể cả khi luật dự án bảo không stage `.meta` art (luật đó nhắm nhiễu
  reimport): để ngoài thì máy khác mất sprite im lặng. Trước push, bàn giao: `merge_audit.py refs` (`docs/Editor/MergeAudit.md`).
- **Pathspec:** `git commit -- <paths>` không nhận file chưa track, nên `git add -- <file mới>` trước; file đã `git rm` thì
  không `git add` được nữa, chỉ để trong pathspec của commit — một path hỏng làm hỏng cả lệnh. Không chạy commit nền.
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

- **Phép kiểm phải đỏ được:** mỗi bước của thuật toán có ít nhất một case đỏ khi bỏ bước đó, chạy đối chứng một lần; case
  đỏ oan dạy người đọc bỏ qua màu đỏ. Lỗi chập chờn thì đối chứng với bản chưa sửa trên cùng máy, nhiều lượt, báo tỉ lệ hỏng.
- **Số đo:** mắt developer trái số đo thì nghi chỗ đo trước.
- **Hướng dẫn developer tự làm cũng là output phải nghiệm thu:** mỗi giá trị, thứ tự, tên ô đã dựng thử trên engine.
- **Vét cạn** khi có đáp án xác định được và một dấu hiệu: *sức* (không gian đầu vào lớn) · *thiên kiến* (ca biên khó nghĩ
  hết) · *tầm nhìn* (chứng minh **vắng mặt**, kể cả state nội bộ sai khi màn hình đúng) · *nhất quán chéo* (nhiều bản buộc
  khớp, kể cả trước–sau refactor). Sai ở đó hỏng dữ liệu ghi ra hay thuật toán lõi thì làm luôn; còn lại đề xuất một dòng.
  **Đổi mô hình của hệ thì chạy lại mọi dòng kịch bản đã chốt** trên dữ liệu asset thật.
- **Cheat mở đường tới kịch bản, không mở nắp kỹ thuật** (mục Cheat); agent dùng cheat khi nó **không đổi chính thứ đang
  kiểm**, báo cáo nêu cheat nào và vì sao.
- **Wire format** kiểm qua đúng cửa đọc–ghi hệ dùng, không gọi serializer trực tiếp — setting của serializer là một phần
  của format. **State đầu** (cài mới, save cũ) dựng qua đúng đường hệ tạo ra nó, không `new` trong test.
- **Case khẳng định "luôn"** chọn input mà bảo đảm có hiệu lực — input ngẫu nhiên rơi vào ca biên được phép thì đỏ oan.
- **Chỗ nhiều vật chồng nhau trên ảnh** thì định vị vật bằng toạ độ runtime của nó ở frame đó rồi mới lấy mẫu.
- **Vét cạn — liệt kê biên trước khi chạy:** rỗng, một phần tử, chạm giới hạn, trùng, ngoài dải, thứ tự đảo, hai sự kiện cùng
  lúc, frame đầu, object huỷ giữa chừng; rò rỉ sau hàng nghìn vòng. Luật thuần chạy qua eval không vào Play; Play chỉ còn
  cho wiring và đường host.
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

## Cheat

**Khi nào chính đáng:** kịch bản không tới được bằng đường người chơi trong thời gian hợp lý — thời gian (hết chu kỳ) ·
khối lượng (đủ điểm mốc cuối) · trạng thái đầu (save mới). Mỗi nút là một dòng phải giữ đúng mãi.

- **Hàng đọc** chỉ cho thứ màn hình không hiện, qua API sẵn có, không bọc thứ đã public. **Lệnh riêng** chỉ khi phải chạm
  `private`, gọi đúng lệnh thật của hệ.
- **Lệnh thật có cổng** (khoá, cửa sổ thời gian) mà đường thật đóng cổng trước khi QA kịp bấm thì cheat là lệnh riêng vượt
  cổng, đặt trong hệ.
- **Cheat đổi môi trường** để kiểm một kịch bản: lần theo kịch bản tới chỗ nó chạm hệ được đổi trước khi làm nút; cổng chặn
  im lặng dọc đường (anti-cheat, consent, cờ tắt) ghi vào kịch bản QA.
- **Lệnh thật nằm sau ranh `internal` của SDK bên thứ ba** thì mở công cụ debug của chính SDK: reflection hay ghi lại khoá
  lưu của SDK câm im lặng ở bản SDK sau.
- **Lệnh rời trạng thái giữa chừng đi đường người chơi rời nó;** màn con còn mở lúc chuyển màn bị đóng theo nhánh huỷ của
  chính nó — đếm hệ quả nhánh đó tự làm trước khi gọi thêm. Cheat **rời** trạng thái không thu giá của nó (mạng, vé,
  lượt) kể cả khi đường thật thu; cheat **giả lập kết cục** (thua, thắng) đi y đường thật, kể cả bước trừ.
- **Lệnh đặt thẳng một giá trị** bỏ qua việc đường thật làm khi giá trị đi qua ngưỡng: làm cùng việc đó, không thì hệ tự
  sửa lại ở nhịp sau.
- **Cheat chọn cửa ghi không bắn tracking:** số cheat lẫn vào số liệu thì không lọc ra được.
- **Ô nhập ngoài miền người chơi tới được** thì từ chối kèm log, không kẹp — QA thấy mình gõ sai.
- **Panel có trong build chính thức, không `#if`** — QA kiểm bản người chơi cầm.
- **Lệnh, cửa đọc `private` và suy luận thuộc hệ**, không phụ thuộc công cụ debug; lớp nối với panel thuộc dự án.
- **Đưa về trạng thái đầu** đi qua chủ giữ state: thay bản trong RAM lẫn bản lưu, flush, rồi **thoát app** — xoá kho lưu
  giữa phiên bị flush lúc pause/quit ghi đè, việc chỉ chạy lúc boot không chạy lại. Ở Editor thoát là dừng Play,
  `Application.Quit` không tác dụng. Cờ của khởi tạo lười giữ "đã kiểm" tới hết tiến trình. "Như cài mới" xoá đúng danh sách
  key, không xoá cả kho (consent, prefs của SDK).

> **Nền tảng** — khi dự án dùng SRDebugger: tab Options, một category mỗi hệ, trigger `Off`; cách mở panel do dự án quyết.
> Option chỉ đọc lại getter khi bind, `OnEnable` (mở panel, đổi tab) hoặc khi được báo, không theo frame: lệnh xong phải
> báo các hàng đọc; hàng đổi theo đồng hồ thì tự báo theo nhịp khi `SRDebug.Instance.IsDebugPanelVisible`. Ô nhập chuỗi
> so giá trị getter bằng **tham chiếu** (`object !=`): báo định kỳ không đè chữ đang gõ khi getter trả cùng instance; chuỗi
> mới cùng nội dung vẫn vẽ lại ô. Panel khác mở từ một hàng mà xếp dưới panel SRDebugger thì không nhận chạm: ẩn panel SRDebugger trước.

**Sổ tay** — partial `<Hệ>.Debug.cs` giữ lệnh, plain class `<Hệ>DebugOptions` giữ hàng UI (nhận hệ qua constructor,
`Init/Dispose` ở `Awake/OnDestroy`, `internal sealed` vì SRDebugger quét mọi public member) · hàng đọc là `string`
read-only · lệnh có tham số = property số hoặc chuỗi + method không tham số · `INotifyPropertyChanged` bắn `null` sau mỗi
lệnh · hàng là delegate đọc hệ thì `DynamicOptionContainer` + `OptionDefinition.Create`/`FromMethod`, báo bằng
`Property.NotifyValueChanged()`.

## Subagent

Mỗi subagent nạp lại phần nền trước dòng việc đầu: chỉ dùng khi việc song song thật, hay soát chéo; việc vài lệnh thì tự
làm. Subagent là ngữ cảnh trắng: prompt **tự chứa như một giai đoạn của Plan** — trích đoạn luật cần, đường dẫn file sẽ
chạm, tiêu chí nghiệm thu; thiếu thì báo về, không tự đi đọc luật — trừ **code nó sẽ sửa**.

- **Chạy Plan bằng subagent:** hỏi gộp một lần trước task đầu (nhánh, commit mỗi task, điểm dừng) rồi chạy liền · mỗi
  subagent commit task của nó bằng pathspec · mọi bước chơi thử và duyệt art gom thành một kịch bản cuối · review mỗi task
  loại commit ngoài Plan chen giữa.
- **Soát chéo khi bằng chứng là phán đoán và sai thì đắt** (soát merge, duyệt Plan, review diff lớn, khớp ảnh với demo):
  agent làm đã tin kết luận, đọc lại chỉ thấy điều xác nhận nó. Subagent soát nhận **vật** (diff, ảnh, file, tiêu chí),
  không nhận kết luận; agent làm phân xử từng phát hiện bằng bằng chứng, nêu cả phát hiện bác bỏ.

## Phiên mới

> **Nền tảng** — mỗi lượt gọi model gửi lại cả context; cache rút giá đọc lại, không rút số token phải xử lý. Phiên mới có
> **sàn** (system prompt, schema tool, file hướng dẫn) cộng phần **nạp lại** (luật theo bảng chỉ dẫn, brief, code cần đọc).
> Phiên *fork* mang nguyên hội thoại, sàn của nó là context lúc fork — không giảm gì; chỉ phiên trắng kèm brief mới giảm.
> Compact giữ context dưới trần nhưng làm rơi chi tiết và buộc đọc lại nền.

Đo phiên đang chạy: `Agent/Tools~/context_audit.py sessions --last 1` (sàn, context lượt cuối, đỉnh). Số đo 25 phiên
Claude Code (2026-12, `context_audit.py split --last 25`): sàn ~84k token · 87% token context nằm ở lượt trên 150k · mô
phỏng tách khi vượt 150–180k giảm ~26% nếu nạp lại ~25k, hoà vốn nếu ~50k · tách máy móc theo ngưỡng khi nạp lại đắt thì
phiên mới vượt ngưỡng ngay, tốn gấp nhiều lần. Nên tiêu chí là brief ngắn, không phải ngưỡng. Harness, sàn hay cách làm
đổi thì đo lại bằng lệnh đó trước khi sửa mục này.

- **Dấu hiệu phiên đã dài:** đã compact · context lượt cuối từ khoảng gấp đôi sàn · phần lớn context là log, số đo, file của
  phần đã xong.
- **Chỗ nối tốt:** sau khi chốt kịch bản hay Plan · sau mỗi giai đoạn Plan đã commit · sau Nghiệm thu, trước việc kế tiếp.
- **Không tách:** brief phải kể lại phần lớn điều vừa tìm ra · phần còn lại vài lượt là xong · đang dò lỗi, giả thuyết và
  dấu vết nằm trong context.
- **Brief tự chứa như giai đoạn Plan** (cùng chuẩn prompt Subagent): kịch bản, phạm vi đã chốt · quyết định kèm lý do,
  phương án đã loại · nhánh, commit, file đã chạm · việc còn lại, tiêu chí nghiệm thu, chỗ dừng hỏi. Trỏ đường dẫn, không
  chép code; phiên mới tự đọc luật theo bảng chỉ dẫn và khảo sát lại code nó sửa.
- **Trước khi rời phiên:** commit hoặc nêu rõ trạng thái working tree · chưng cất bài học (Bàn giao) — phiên mới không thấy
  hội thoại.
- **Cách đề xuất:** harness có công cụ mở phiên thì đề xuất qua đó, một phần một phiên; không có thì đưa brief trong một
  khối để developer dán. Phiên song song cùng checkout chỉ chạm file phần mình, commit bằng pathspec (Git).

## Công cụ

> **Nền tảng** — Python trên Windows: console mặc định cp1252 nên in tiếng Việt ném lỗi encode giữa lượt; `-I` bỏ qua
> `PYTHONIOENCODING` và bỏ site-packages của user (nơi `pip install --user` đặt OpenCV, numpy). Script chỉ dùng thư viện
> chuẩn chạy `python -X utf8 -I`; script cần gói bên thứ ba chạy `python -X utf8 -P` (vẫn chặn thư mục script khỏi
> `sys.path`), đúng cờ tài liệu tool ghi; script tự viết thì `sys.stdout.reconfigure(encoding="utf-8")` ở đầu.

> **Nền tảng** — harness có thể từ chối lệnh xoá (`rm -rf` trong `Assets`, `AssetDatabase.DeleteAsset` trong eval,
> `git checkout -- <file>`) và chặn cả cụm lệnh gộp cùng; thử lại cùng ý định không qua. Tách lệnh xoá khỏi lệnh sửa để
> phần sửa vẫn chạy; bước xoá (trong Project window, để `.meta` đi cùng) và bước trả file giao developer ở mục thao tác
> Editor cuối báo cáo.
