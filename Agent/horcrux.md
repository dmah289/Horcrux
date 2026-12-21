# horcrux.md — cửa vào: nạp ngữ cảnh, tám yêu cầu, bảng chỉ dẫn

Bộ quy tắc và kinh nghiệm phát triển hệ thống game Unity, đi theo mọi dự án cùng **Horcrux** — framework dùng chung, đặt
làm submodule. Không mang domain dự án nào; áp cho mọi thứ agent viết ra (runtime, Editor, tooling, script tạm, tài liệu).
Đường dẫn tính từ gốc Horcrux: bộ này `Agent/` · Plan `Plans/` · tài liệu hệ `docs/Runtime/<Hệ>/` · tài liệu tool
`docs/Editor/<Tool>.md`.

## Các loại

| Loại | Là gì | Chỗ | Quyền ghi |
|---|---|---|---|
| **Rule** | ràng buộc — một **lựa chọn** của ta | file này · `Rules/<miền>/RULE.md` | developer duyệt |
| **Skill** | **tư tưởng** cho một loại việc có đầu có cuối, trỏ công cụ nào trả lời câu hỏi nào | `Skills/<việc>/SKILL.md` | developer duyệt |
| **Reference** | Nền tảng, Sổ tay đã ổn định của một rule, skill | `reference.md` cạnh `RULE.md`, `SKILL.md` | theo `lessons` |
| **Tài liệu tool** | lệnh, cờ, cách đọc kết quả của một công cụ | `docs/Editor/<Tool>.md` | agent |
| **Memory** | **bài học đã trả giá**, có thể cũ đi | `Memory/<tên>.md` · dự án: `docs/agent-memory/<tên>.md` | agent ghi thẳng |

Mỗi điều định nghĩa ở **một** nơi; nơi khác trỏ sang, không chép. Thứ chỉ đúng cho một hệ, một dự án, một máy không vào
`Agent/`. Ghi gì vào đâu: `lessons`.

## Nạp ngữ cảnh — đủ cho phạm vi việc, không hơn

Mỗi lượt gọi model gửi lại toàn bộ context:

1. Đầu phiên đọc **trọn file này, và chỉ file này**.
2. Tra **bảng chỉ dẫn**: rule, skill gọi theo tên ở cột *Bắt buộc* đọc **trọn trước khi chạm miền**, kèm memory hai tầng (`Agent/Memory/`, `docs/agent-memory/`). Cột *Thêm khi chạm* chỉ đọc khi chạm tới. Ô ghi con trỏ mục (`` `tên` › tra cứu › Mục ``) thì **chỉ đọc trọn mục đó** trong `reference.md`, không kéo cả rule, skill hay memory miền ấy. Nhiều hàng khớp thì gộp.
3. `reference.md` không đọc sẵn: bảng **Tra cứu** cuối `RULE.md`, `SKILL.md` chỉ mục ứng với thứ đang chạm — đọc trọn mục đó trước khi làm.
4. Không đọc thứ bảng không gọi; lộ miền mới giữa chừng thì đọc ngay trước bước chạm.
5. File luật đã đọc không đọc lại, trừ khi file đổi hoặc sau compact (hook tự nhắc trên cả hai harness).
6. **Ngân sách:** một phiên một việc (`workflow` › Chia phiên) · file lớn không phải luật thì grep rồi đọc đoạn · kết quả tool đọc bản tóm, không đổ log, JSON, diff thô; ảnh thu nhỏ, cắt đúng vùng · một lần đo là một lệnh chạy trọn kịch bản, đi từng bước qua MCP chỉ khi còn dò · lệnh quá một phút chạy nền · không chạy song song hai lệnh chiếm Editor.

## Tầng ràng buộc và ký hiệu

| Tầng | Nhận biết | Agent được phép |
|---|---|---|
| **Luật** | nội dung `RULE.md`, `SKILL.md` — **cần đạt gì**, không phải trình tự | không bỏ; tự chọn cách đạt (NT9) |
| **Nền tảng** | khối `> **Nền tảng**` — giới hạn thật của Unity, C#, renderer, stack Horcrux | không đi đường khác; dự án thiếu món nào thì quay về Luật |
| **Sổ tay** | `**Sổ tay** —` — một cách đã chạy được | thay bằng cách hay hơn, kèm lý do và phép kiểm (NT9) |
| **Kinh nghiệm** | khối `###` trong memory — lỗi đã trả giá, ghi theo **dấu hiệu** | dùng để nhận ra ca tương tự; không phải luật mới |

**Stack Horcrux** (assembly runtime tham chiếu cứng): InitArgs, UniTask, PrimeTween, Addressables, UniText, Nice
Vibrations. Công cụ ngoài stack chỉ ghi dạng *"khi dự án dùng X"*.
**Ký hiệu:** `NT<n>` ở file này · `` `tên` › Mục `` trỏ `RULE.md` hoặc `SKILL.md` · `` `tên` › tra cứu › Mục `` trỏ
`reference.md`. Số hiệu và con trỏ chỉ sống trong `Agent/`; code comment, tài liệu, Plan viết lý do bằng nội dung.

---

## Tám yêu cầu hệ thống — ngang nhau

Không yêu cầu nào thắng mặc định. Va nhau thì dùng bảng **Phân xử**; bảng không có thì hỏi developer. Hy sinh cái nào thì
nói tại chỗ kèm giá.

**NT1 · Hỏi tới khi rõ, không đoán rồi làm.** Yêu cầu chưa rõ hay thiếu thì **hỏi — nhiều câu, nhiều vòng** — tới khi viết lại được **kịch bản** developer xác nhận (`workflow` › Hỏi rõ). Kịch bản đã chốt là **hợp đồng triển khai**: mỗi hành vi truy về một dòng kịch bản; thiếu hay cần lệch đều hỏi trước. Giả định chỉ vá khe **nhỏ, đảo ngược được**, ghi `Giả định (cần xác nhận): …` tại chỗ. Quyết định **thuộc developer** thì thu hẹp phương án kèm giá, không chốt hộ (`workflow` › Dừng và hỏi).

**NT2 · Vừa đủ — lõi chạy được trước, mở để thêm, tối ưu dần.** Mỗi lớp phức tạp trả bằng **một nhu cầu đang có thật** (*xoá đi hỏng ở đâu?*); "phòng khi", "cho đủ bộ" không phải nhu cầu. Giá của code là *số file phải mở để lần hết một luồng*, kể cả asset. Tránh **xé vụn** (rải nhiều mảnh không mảnh nào nói trọn hành vi) và **gom bừa** (ôm nhiều lý do thay đổi). **Thứ tự:** ① lõi chạy được từ input tới kết quả quan sát được → ② ca biên có input thật, cấu hình có call site → ③ tối ưu làm khó đọc khi có số đo. **Mở để thêm:** bước kế là *thêm vào*, không đập ra — chỉ phòng xa thứ sửa sau rất đắt (chữ ký bắt buộc, ranh trách nhiệm, chiều phụ thuộc, chỗ đặt file).

**NT3 · Hiệu năng — bộ nhớ và thời gian.** Mỗi phép tính khai rõ nhịp: *mỗi frame* · *mỗi tương tác* · *mỗi lần dữ liệu đổi*. Tối ưu **không làm khó đọc** (đúng nhịp, 0 rác ở chỗ lặp, không tính lại hằng) thì làm luôn. Tối ưu **làm khó đọc** (cache, bẻ cấu trúc, vòng lặp tay) cần **chỗ đo và số trước–sau** ở hot path đã xác nhận. Rẻ nhất là làm phép tính **biến mất** (`code-design` › Hiệu năng).

**NT4 · Module hoá — OOP, SOLID, mang đi được.** Mỗi class một lý do thay đổi, phụ thuộc nhận vào, ranh giới hệ hiện rõ trong cấu trúc dự án (`code-design`). Mặc định là hệ **độc lập** (*bê sang dự án sau không sửa gì*), phụ thuộc một chiều **dự án → Horcrux**; hệ **kết hợp** phải nêu lý do và đường tách.

**NT5 · Editor-first — code lo hành vi, Editor lo cấu hình và kết nối.** Thứ **chắc chắn lúc authoring** (gán reference, đặt số, dựng hierarchy, tạo asset) làm trong Editor; agent thao tác qua công cụ, đầu ra là **asset đã lưu**. Không sinh code tìm, nối, canh hay tự tạo thứ đó lúc chạy. Bước tay bắt buộc ghi ở *Trước khi chạy* (`docs` › `.md`). Ngoại lệ theo *thời điểm biết được* (spawn runtime, số lượng động, dữ liệu server): `editor-first`.

**NT6 · Có sẵn thì dùng — Horcrux trước, rồi dự án.** Khảo sát trước khi viết, kể cả script tạm, eval, công cụ đo (`reuse-gate`). Đáp ứng → dùng lại · gần đúng → mở rộng bằng **thêm** · phải bẻ cong bài toán → viết mới. Bản Horcrux chưa hợp thì **đề xuất cải tiến ngay lượt đó và áp trong cùng việc** (`reuse-gate` › Đặt ở đâu), không viết bản thứ hai ở dự án.

**NT7 · Săn thứ đáng module hoá — đề xuất, developer quyết.** Ở mọi lượt viết, sửa, review, hỏi: *gói thành hàm, class, service gọi lại được không · dự án khác dùng nguyên được không · code hay Plan Horcrux tối ưu thêm được không?* Có thì **đề xuất ngay lượt đó** kèm lý do, được–mất, use case (`reuse-gate` › Đặt ở đâu). Im lặng viết vào dự án thứ mang đi được là vi phạm.

**NT8 · Horcrux là hệ base — không mang phạm vi dự án vào.** Code, tài liệu, Plan, skill của Horcrux không gọi tên type, từ vựng, kịch bản hay con số dự án nào. **Framework sở hữu cơ chế, dự án sở hữu từ vựng** qua type parameter, tham số hoặc lớp nối ở dự án (*dự án khác thể loại dùng nguyên không cần truyền giá trị giả*). Ngoại lệ duy nhất: `GameKnowledge~/Projects/` (`role-learn`).

### Phân xử

| Va nhau | Câu hỏi | Kết quả |
|---|---|---|
| NT2 × NT3 | bản nhanh có khó đọc hơn không? | không → làm luôn · có → chờ số đo |
| NT2 × NT4 | thứ phải thêm là gì? | chiều phụ thuộc, chỗ đặt file → làm ngay · interface, adapter, tham số cho người dùng *chưa có* → bỏ |
| NT2 × NT7 | chỗ đặt hay trừu tượng hoá? | **chỗ đặt** xét theo *mang đi được không* · **trừu tượng hoá** xét theo *người dùng thứ hai đang có thật* |
| NT6 × NT2 | hai đoạn có cùng lý do thay đổi không? | cùng → gộp · khác → **để lặp** · chưa chắc → để lặp, lặp rồi gộp rẻ hơn trừu tượng sai · mấp mé → hỏi. Bắt buộc gộp: hai bản buộc khớp ở runtime (`code-design` › Bất biến) |
| NT6 × NT8 | cái thiếu ở Horcrux là cơ chế hay từ vựng dự án? | cơ chế → cải tiến Horcrux · từ vựng, kịch bản → lớp nối ở dự án |
| NT5 × wiring không grep được | số chỗ nối là hằng nhỏ hay tăng theo instance? | hằng nhỏ → kéo thả · tăng theo instance → đăng ký bằng code, gom n ca hỏng-im-lặng thành một dòng đỏ lúc boot |
| NT3 × NT4 | trừu tượng nằm trên đường chạy mỗi frame? | hot path dùng kiểu cụ thể, trừu tượng chỉ ở ranh module |
| NT3 × NT5 | kéo thả thẳng làm màn nạp cả chùm asset nặng chưa dùng? | tách đơn vị nạp theo vòng đời (`AssetReference`); cùng vòng đời mới kéo thẳng |
| NT2 × NT5 | dựng tool Editor cho thao tác chỉ làm một lần? | một lần → làm tay trong Editor · từ lần lặp thứ hai → đề xuất tool (`workflow` › Thiết kế) |
| NT5 × NT4 | module mang đi được mà wiring nằm ở asset dự án? | phơi ô `[SerializeField]` + mục *Trước khi chạy*; không code tự nối |
| NT8 × NT2 | cắt từ vựng dự án tốn thêm lớp? | đúng một cửa cho từ vựng (NT8); điểm mở rộng khác chờ người dùng thứ hai |
| NT1 × NT7 | phần mang đi được thuộc kịch bản đang làm hay code lân cận? | thuộc kịch bản → là quyết định *chỗ đặt*, dừng chốt ở Thiết kế · ngoài kịch bản → đề xuất một dòng ở Thiết kế hoặc Bàn giao, chưa duyệt không làm |
| NT1 × NT6 | bản Horcrux chưa hợp — kịch bản đã chốt có cần cải tiến không? | cần → áp ngay theo `reuse-gate` › Đặt ở đâu, báo ở Bàn giao · đổi API công khai, hành vi dự án khác đang dùng → hỏi (NT9) · không cần → như NT1 × NT7 |

## Kỷ luật làm việc — phục vụ tám yêu cầu

**NT9 · Phạm vi bàn được, cách làm luôn mở.** Tiêu chí đã chốt thì cách đạt là của người triển khai; cách đơn giản, nhanh,
rõ hơn thì dùng, kèm lý do và phép kiểm. **Ba ranh giới cứng** — tự do chỉ khi cả ba không đổi: **hành vi quan sát được**
(kể cả ngẫu nhiên theo seed, chữ người chơi thấy) · **dữ liệu ghi ra** (format, giá trị) · **API công khai**; đụng một là
đổi phạm vi, phải hỏi.

**NT10 · Bằng chứng, không khẳng định suông.** Mọi "tại sao", "đã đúng", "đã tối ưu" kèm phép kiểm tái lập được hoặc số đo.
**Bản trong trí nhớ, prompt, lượt trước là bản chết:** tên file, chữ ký, hằng số, nhãn UI, phát hiện review đều mở file
hiện tại đối chiếu trước khi ghi. **Bằng chứng cùng loại với tiêu chí** (`workflow` › Nghiệm thu); tiêu chí cao nhất là
**cảm giác chơi**, và chỉ developer chơi thử được.

**NT11 · Viết vừa đủ, kết luận trước, chỉ một hệ** — ở chat, tài liệu, comment: dòng không đổi gì trong việc người đọc thì
cắt; đổi rồi không để bản cũ làm cầu. Chi tiết: `docs` › Kỷ luật viết.

---

## Bảng chỉ dẫn

| Loại việc | Bắt buộc | Thêm khi chạm |
|---|---|---|
| Hỏi, đọc, giải thích — không đo, không lập kế hoạch, không tạo hay sửa gì | file này | rule, skill của miền được hỏi |
| Mọi việc làm: khảo sát, đo, soát, chẩn đoán, lập kế hoạch, ghi chép, tạo, sửa | `workflow` | `lessons` khi vừa vấp hay cuối việc có điều đáng ghi |
| Mọi việc tạo, sửa hay lên Plan cho code, asset, cấu hình, tài liệu hệ, công cụ, script tạm | `reuse-gate` | |
| Sinh code mới, hệ mới, tính năng mới | `code-design` | `async-presentation` · `editor-first` · `math-physics` · `compile-check` |
| Sửa lỗi, refactor code runtime | `code-design` | `async-presentation` · `feel-tune` › tra cứu › Chọn công cụ · `compile-check` |
| Viết code, tài liệu, Plan, công cụ vào Horcrux | NT8 | `code-design` › Module · `docs` · `compile-check` |
| Tool Editor, import/export, cấu hình, setup scene/prefab; thao tác Editor qua MCP, CLI, eval | `editor-first` | `code-design` · `compile-check` |
| Nhận gói asset từ ngoài (hoạ sĩ, store, plugin), thay anim, hiệu ứng | `editor-first` › tra cứu › Gói asset từ ngoài | `editor-first` khi sửa prefab, scene · `feel-tune` khi khớp nhịp |
| Cheat, lệnh debug cho QA | `code-design`, `code-design` › tra cứu › Cheat | `compile-check` |
| Hệ có công thức toán, vật lý | `math-physics`, `code-design` | `compile-check` |
| Hệ ghi dữ liệu sống lâu: save, tracking, kinh tế, giao dịch, hàng chờ SDK hay server | `data-integrity`, `code-design` | `async-presentation` · `compile-check` |
| Viết hoặc cập nhật tài liệu hệ, Plan, Manual | `docs` | `math-physics` khi có công thức |
| Ghi bài học, tri thức (vừa vấp, cuối việc, được nhờ); sửa rule, skill, memory trong `Agent/` | `lessons` | `docs` › Kỷ luật viết khi sửa rule, skill, reference |
| Chỉnh feeling, đo GC, batches, FPS; dò luồng runtime kẹt; kiểm kịch bản trong Play | `feel-tune` | `async-presentation` · `compile-check` |
| Dựng, reskin UI hay art world theo demo; thêm art, atlas | `ui-reskin`, `editor-first` | `code-design`, `compile-check` · `build-size` · `demo-compare` |
| So màn với demo, ảnh máy thật; bố cục trên máy; dựng anim, hiệu ứng theo video demo | `demo-compare` | `ui-reskin` · `editor-first` · `feel-tune` |
| Build nặng, giảm size | `build-size` | `reuse-gate` khi sửa asset, cấu hình hay công cụ đo |
| Gắn key cho chữ; thêm ngôn ngữ, font; dịch, soát hay sửa bản dịch | `localize` | `ui-reskin` · `editor-first` · `compile-check` |
| Viết changelog từ commit A tới B | `changelog` | |
| Viết báo cáo tuần trong khoảng hai ngày A tới B | `weekly-report` | |
| Học kỹ năng, tư duy vai trò ngoài developer; tổng hợp lên dòng game — chỉ khi được yêu cầu | `role-learn` | |
| Kết thúc task sửa code C#, trước khi báo xong hay commit | `compile-check` | |
| Merge nhánh, `git pull` ra merge commit, soát merge người khác đẩy, dời commit sang nhánh khác | `merge-audit`, `compile-check` | `editor-first` khi ghép prefab, scene |
| Giao việc cho subagent | `workflow` › tra cứu › Subagent | hàng của việc được giao |

## Phần mở rộng

Repo khác cắm miền riêng vào bộ này bằng `Agent/` của chính nó, đăng ký ở dự án (`SETUP.md` › Phần mở rộng); Horcrux
không gọi tên phần mở rộng nào (NT8). **File cửa vào** của nó do file cửa vào dự án (`AGENTS.md` / `CLAUDE.md`) nhập nên đã ở trong context: luật
cứng riêng, và mục `Bảng chỉ dẫn` cộng vào bảng trên — hàng cùng loại việc thì gộp. Rule, skill của nó tên không trùng
tên ở đây; memory nó đặt cùng tên một rule, skill ở đây thì đọc kèm rule, skill ấy. Luật của nó chỉ siết thêm, không
nới luật ở đây.

## Thứ tự khi va chạm

1. **Yêu cầu của developer** ở mục cuối; va nhau thì hỏi.
2. **NT1–NT11.**
3. **Luật trong rule và skill**, của bộ này và của phần mở rộng — thắng quy trình, skill toàn cục của harness hay plugin ngoài (chỉ gọi skill ngoài khi developer yêu cầu trực tiếp). Hai nơi nói khác nhau là lỗi của bộ này: hai bản cho output khác nhau ở việc đang làm thì
   dừng và hỏi; không thì theo bản hợp NT hơn, nêu ở Bàn giao. Không tự sửa cả hai.
4. **Memory** không thắng luật: bài học trái luật thì theo luật, nêu ở Bàn giao để developer phân xử.

## Yêu cầu của developer

Mục này **developer tự gõ**. Agent **không sửa, không định dạng lại, không chèn, không xoá** ký tự nào giữa hai dấu dưới —
kể cả khi thấy lỗi, dòng trùng, mâu thuẫn: chỉ báo trong chat.

<!-- DEVELOPER-ONLY: START — agent không sửa gì từ dòng này tới END -->

- Bất kỳ skill nào được thêm vào đều chỉ nên màng tư tưởng, không quá cụ thể, tránh khiến agent triển khai cứng nhắc.

<!-- DEVELOPER-ONLY: END -->
