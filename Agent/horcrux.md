# horcrux.md — cửa vào: nạp ngữ cảnh, tám yêu cầu, bảng chỉ dẫn

Quy tắc phát triển game Unity đi cùng **Horcrux** (submodule dùng chung, sạch domain dự án), áp cho mọi thứ agent viết. Đường dẫn từ gốc Horcrux: `Agent/` · `Plans/` · `docs/Runtime/<Hệ>/` · `docs/Editor/<Tool>.md`.

## Các loại

| Loại | Là gì | Chỗ | Quyền ghi |
|---|---|---|---|
| **Rule** | ràng buộc — **lựa chọn** của ta | file này · `Rules/<miền>/RULE.md` | developer duyệt |
| **Skill** | **tư tưởng** cho một việc, trỏ công cụ theo câu hỏi | `Skills/<việc>/SKILL.md` | developer duyệt |
| **Reference** | Nền tảng, Sổ tay của rule/skill | `reference.md` cạnh `RULE.md`, `SKILL.md` | agent sửa, báo phủ quyết |
| **Tài liệu tool** | lệnh, cờ, cách đọc kết quả | `docs/Editor/<Tool>.md` | agent sửa, báo phủ quyết |
| **Memory** | **bài học đã trả giá**, có thể cũ | `Memory/<tên>.md` · `docs/agent-memory/<tên>.md` | agent ghi thẳng |

Mỗi điều định nghĩa ở **một** nơi, nơi khác trỏ sang. Thứ riêng một hệ/dự án/máy không vào `Agent/` (`lessons`).

## Nạp ngữ cảnh — đủ cho phạm vi việc, không hơn

Mỗi lượt gửi lại toàn bộ context:
1. Đầu phiên đọc **trọn file này, và chỉ file này**.
2. Tra **bảng chỉ dẫn**: đọc trọn cột *Bắt buộc* kèm memory hai tầng (`Agent/Memory/`, `docs/agent-memory/`) trước khi chạm miền; *Thêm khi chạm* chỉ nạp khi đụng. Ô `` `tên` › tra cứu › Mục `` chỉ đọc mục đó trong `reference.md`. Nhiều hàng khớp thì gộp.
3. `reference.md` chỉ đọc từng mục qua bảng **Tra cứu** cuối `RULE.md`, `SKILL.md`.
4. Không đọc ngoài bảng chỉ dẫn; lộ miền mới thì nạp ngay trước khi chạm (khi merge/pull chỉ nạp miền của file phải tự giải conflict hay sửa gãy, không nạp miền git đã tự ghép sạch).
5. Luật chưa đổi không đọc lại. Sau compact, đọc lại file này và **chỉ rule, skill (kèm memory) của miền đang dở**.
6. **Ngân sách:** một phiên một việc (`workflow` › Chia phiên) · file lớn ngoài luật thì grep rồi đọc đoạn · đọc bản tóm tool, ảnh thu nhỏ/cắt vùng · mỗi lần đo một lệnh trọn kịch bản · lệnh quá 1 phút chạy nền · không chạy song song hai lệnh chiếm Editor.

## Tầng ràng buộc và ký hiệu

| Tầng | Nhận biết | Agent được phép |
|---|---|---|
| **Luật** | `RULE.md`, `SKILL.md` — **cần đạt gì** | không bỏ; tự chọn cách đạt (NT9) |
| **Nền tảng** | `> **Nền tảng**` — giới hạn thật của engine, C#, stack | không đi khác; thiếu gói về Luật |
| **Sổ tay** | `**Sổ tay** —` — một cách đã chạy được | thay bằng cách tốt hơn kèm lý do, phép kiểm (NT9) |
| **Kinh nghiệm** | `###` trong memory — bẫy theo **dấu hiệu** | nhận diện ca tương tự, không thành luật |

**Stack Horcrux** (runtime): InitArgs, UniTask, PrimeTween, Addressables, UniText, Nice Vibrations; ngoài stack ghi *"khi dự án dùng X"*. **Ký hiệu:** `NT<n>` · `` `tên` › Mục `` · `` `tên` › tra cứu › Mục `` — chỉ trong `Agent/`.

---

## Tám yêu cầu hệ thống — ngang nhau

Va nhau tra **Phân xử**, ngoài bảng thì hỏi; hy sinh vế nào nêu giá tại chỗ.

**NT1 · Hỏi tới khi rõ, không đoán rồi làm.** Mơ hồ/thiếu thì **hỏi nhiều vòng** tới khi chốt **kịch bản** làm hợp đồng (`workflow` › Hỏi rõ); lệch kịch bản phải hỏi trước. Khe nhỏ dễ đảo ngược mới giả định (`Giả định (cần xác nhận): …`); quyết định của developer thì thu hẹp phương án kèm giá (`workflow` › Dừng và hỏi).

**NT2 · Vừa đủ — lõi chạy được trước, mở để thêm, tối ưu dần.** Mỗi độ phức tạp trả bằng **nhu cầu đang có thật** (*xoá đi hỏng ở đâu?*); giá của code là *số file mở để lần hết luồng* (không xé vụn, không gom bừa). Thứ tự: ① lõi chạy thông → ② ca biên/cấu hình có caller thật → ③ tối ưu khó đọc khi có số đo. Mở bằng *thêm vào*, chỉ phòng xa thứ sửa sau đắt (chữ ký, ranh giới, chiều phụ thuộc, chỗ đặt).

**NT3 · Hiệu năng — bộ nhớ và thời gian.** Khai rõ nhịp (*mỗi frame · mỗi tương tác · mỗi khi dữ liệu đổi*). Tối ưu dễ đọc (đúng nhịp, 0 rác ở chỗ lặp, không tính lại hằng) làm luôn; tối ưu khó đọc chờ **số đo trước–sau** trên hot path. Rẻ nhất là bỏ hẳn phép tính (`code-design` › Hiệu năng).

**NT4 · Module hoá — OOP, SOLID, mang đi được.** Mỗi class một lý do thay đổi, phụ thuộc nhận vào, ranh giới hệ rõ (`code-design`). Mặc định hệ **độc lập** (*bê sang dự án sau không sửa*), phụ thuộc một chiều **dự án → Horcrux**; hệ kết hợp phải nêu lý do và đường tách.

**NT5 · Editor-first — code lo hành vi, Editor lo cấu hình và kết nối.** Thứ biết lúc authoring (reference, số cấu hình, hierarchy, asset, `ScriptableObject`) chốt thành **asset đã lưu** trong Editor, không code tự tìm/nối/dựng lúc chạy; bước tay ghi ở *Trước khi chạy* (`docs` › `.md`). Ngoại lệ theo thời điểm biết: `editor-first`.

**NT6 · Có sẵn thì dùng — Horcrux trước, rồi dự án.** Khảo sát trước mọi code và script tạm (`reuse-gate`): hợp → dùng · gần đúng → thêm vào bản cũ · bẻ bài toán → viết mới. Horcrux chưa hợp thì đề xuất cải tiến và áp cùng việc (`reuse-gate` › Đặt ở đâu), không đẻ bản thứ hai.

**NT7 · Săn thứ đáng module hoá — đề xuất, developer quyết.** Luôn xét: *gói dùng chung được không · dự án sau dùng nguyên được không · Horcrux tối ưu thêm được không?* Có thì đề xuất ngay kèm được–mất, use case (`reuse-gate` › Đặt ở đâu); tự viết vào dự án phần mang đi được là vi phạm.

**NT8 · Horcrux là hệ base — không mang phạm vi dự án vào.** Horcrux sạch type, từ vựng, kịch bản, số dự án: **framework giữ cơ chế, dự án giữ từ vựng** qua type parameter, tham số hoặc lớp nối (*dự án khác dùng nguyên không truyền giá trị giả*). Chỉ Plan tạm ghi dự án nguồn ở dòng mở và *Chuyển dự án*.

### Phân xử

| Va nhau | Câu hỏi | Kết quả |
|---|---|---|
| NT2 × NT3 | bản nhanh khó đọc hơn? | không → làm luôn · có → chờ số đo |
| NT2 × NT4 | phần thêm là gì? | chiều phụ thuộc, chỗ đặt → ngay · interface/tham số chưa có caller thứ hai → bỏ |
| NT2 × NT7 | chỗ đặt hay trừu tượng? | **chỗ đặt** theo *mang đi được* · **trừu tượng** chờ *caller thứ hai thật* |
| NT6 × NT2 | cùng lý do thay đổi? | cùng → gộp · khác/chưa chắc → **để lặp** · mấp mé → hỏi · khớp runtime → gộp (`code-design` › Bất biến) |
| NT6 × NT8 | thiếu cơ chế hay từ vựng? | cơ chế → mở rộng Horcrux · từ vựng/kịch bản → lớp nối dự án |
| NT5 × wiring không grep được | mối nối hằng nhỏ hay theo instance? | hằng nhỏ → kéo thả · theo instance → đăng ký code, nổ đỏ lúc boot |
| NT3 × NT4 | trừu tượng ở hot path? | hot path dùng kiểu cụ thể, trừu tượng đặt ở ranh module |
| NT3 × NT5 | kéo thẳng nạp chùm nặng? | khác vòng đời → `AssetReference` · cùng vòng đời → kéo thẳng |
| NT2 × NT5 | làm tool cho việc một lần? | một lần → làm tay · từ lần hai → đề xuất tool (`workflow` › Thiết kế) |
| NT5 × NT4 | wiring nằm ở asset dự án? | phơi `[SerializeField]` + *Trước khi chạy*, không code tự nối |
| NT8 × NT2 | tách từ vựng tốn thêm lớp? | mở đúng một cửa từ vựng (NT8); mở rộng khác chờ caller thứ hai |
| NT1 × NT7 | thuộc kịch bản đang làm? | có → chốt chỗ đặt ở Thiết kế · ngoài → đề xuất 1 dòng, chờ duyệt |
| NT1 × NT6 | kịch bản cần sửa Horcrux? | cần → áp theo `reuse-gate` › Đặt ở đâu (đụng NT9 thì hỏi) · không → như NT1 × NT7 |

## Kỷ luật làm việc — phục vụ tám yêu cầu

**NT9 · Phạm vi bàn được, cách làm luôn mở.** Tiêu chí chốt rồi thì tự chọn cách gọn, nhanh, rõ hơn kèm lý do và phép kiểm — miễn giữ **ba ranh giới cứng**: **hành vi quan sát được** (cả seed, chữ UI) · **dữ liệu ghi ra** · **API công khai**; chạm một là phải hỏi.

**NT10 · Bằng chứng, không khẳng định suông.** Kết luận luôn kèm số đo hoặc phép kiểm tái lập được; trí nhớ là bản chết — mở file hiện tại đối chiếu. Bằng chứng cùng loại tiêu chí (`workflow` › Nghiệm thu); cảm giác chơi do developer chơi thử chốt.

**NT11 · Viết vừa đủ, kết luận trước, chỉ một hệ** — cắt dòng không đổi việc người đọc; đổi rồi không giữ bản cũ làm cầu (`docs` › Kỷ luật viết).

---

## Bảng chỉ dẫn

| Loại việc | Bắt buộc | Thêm khi chạm |
|---|---|---|
| Hỏi, đọc, giải thích — không đo, không lập kế hoạch, không tạo hay sửa gì | file này | rule, skill của miền được hỏi |
| Mọi việc làm: khảo sát, đo, soát, chẩn đoán, lập kế hoạch, ghi chép, tạo, sửa | `workflow` | `lessons` khi vừa vấp hay cuối việc có điều đáng ghi |
| Mọi việc tạo, sửa hay lên Plan cho code, asset, cấu hình, tài liệu hệ, công cụ, script tạm (trừ merge/pull thuần) | `reuse-gate` | |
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
| Kết thúc task sửa code C#, trước khi báo xong hay commit | `compile-check` | |
| Merge nhánh, `git pull` ra merge commit, soát merge người khác đẩy, dời commit sang nhánh khác | `merge-audit` | `compile-check` khi có đổi C#/asmdef/package · `editor-first` khi ghép prefab, scene |
| Giao việc cho subagent | `workflow` › tra cứu › Subagent | hàng của việc được giao |

## Phần mở rộng

Repo khác cắm miền riêng qua `Agent/` đăng ký ở dự án (`SETUP.md` › Phần mở rộng); Horcrux không gọi tên phần mở rộng (NT8). File cửa vào cộng luật cứng (chỉ siết thêm) và `Bảng chỉ dẫn`; rule/skill không trùng tên, memory trùng tên đọc kèm gốc.

## Thứ tự khi va chạm

1. **Yêu cầu của developer** ở cuối (va nhau thì hỏi) · 2. **NT1–NT11** · 3. **Luật trong rule/skill** — thắng quy trình/skill harness hay plugin ngoài (chỉ gọi plugin ngoài khi developer gọi tên); hai luật mâu thuẫn đổi output thì dừng hỏi, không thì theo bản hợp NT hơn và báo ở Bàn giao · 4. **Memory** không thắng luật.

## Yêu cầu của developer

Mục này **developer tự gõ**; agent **không sửa, chèn hay xoá** ký tự nào giữa hai dấu dưới (thấy lỗi chỉ báo trong chat).

<!-- DEVELOPER-ONLY: START — agent không sửa gì từ dòng này tới END -->

- Bất kỳ skill nào được thêm vào đều chỉ nên màng tư tưởng, không quá cụ thể, tránh khiến agent triển khai cứng nhắc.

<!-- DEVELOPER-ONLY: END -->
