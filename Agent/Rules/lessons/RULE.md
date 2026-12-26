---
name: lessons
description: Dùng khi ghi bài học, tri thức vào Agent/ hay memory — vừa vấp, cuối việc có điều đáng ghi, được nhờ ghi — và khi sửa rule, skill, reference, memory (cổng ghi, khối memory, vòng đời, trần, đo khi sửa luật).
---

# lessons — ghi tri thức vào đúng tầng

## Rule, skill, reference

`RULE.md` và `SKILL.md` chỉ giữ luật và tư tưởng — thứ đúng cho mọi game Unity, viết ở mức *cần
đạt gì*, mỗi tư tưởng một câu, không trình tự cứng, không lệnh chi tiết. Nền tảng, Sổ tay, trình tự đã chạy được vào
`reference.md`, mỗi mục một hàng bảng Tra cứu; lệnh, cờ, mẫu script, cách đọc kết quả của tool ở `docs/Editor/<Tool>.md`
— skill chỉ trỏ tên tool. Thêm dòng trước hết là gộp vào luật đang có (`horcrux.md` › Các loại: một điều một nơi).

## Cổng ghi

Một điều mới đi từ trên xuống, dừng ở câu đầu tiên trả lời "có":

| # | Câu hỏi | Có → ghi vào | Quyền |
|---|---|---|---|
| 0 | Có "vì sao" lặp lại được không? | *Không → không ghi* (hằng số, tên, trạng thái task, thứ git đã ghi) | |
| 1 | Chỉ đúng cho bài toán hoặc hệ đang làm? | Plan (đang dựng) · tài liệu module (đã dựng) | ghi thẳng |
| 2 | Chỉ đúng cho máy này — đường dẫn cài đặt, bản đã cài, cấu hình local? | memory máy | ghi thẳng |
| 3 | Chỉ đúng cho dự án này? **Khái quát trước**: phần cơ chế đi tiếp xuống câu 5–7, chỉ phần từ vựng dừng ở đây | *ràng buộc* → `AGENTS.md` của dự án (file cửa vào) · *sự thật, bài học, quyết định* → `docs/agent-memory/` | đề xuất · ghi thẳng |
| 4 | Nói về chính developer? | mục developer-only | **agent không ghi**, nêu trong báo cáo |
| 5 | Là tư tưởng và công cụ cho một loại việc sẽ lặp lại? | `Skills/<việc>/` (Sổ tay vào `reference.md` của skill, cách dùng tool vào tài liệu tool) | đề xuất |
| 6 | Là **lựa chọn** của ta — có phương án hợp lệ khác mà ta không chọn? Đúng cho ít nhất hai loại game? | `Rules/<miền>/RULE.md` | đề xuất |
| 7 | Là **sự thật** hay **bài học** về engine, thư viện, công cụ, cách làm việc? | `Memory/<miền>.md`; chưa rõ miền thì `Memory/inbox.md` | ghi thẳng |

**Khái quát trước khi hạ tầng:** tách *cơ chế* (vì sao vấp, cách làm) khỏi *từ vựng* (tên type, đường dẫn, con số, scene).
Cơ chế viết không gọi tên dự án và lên tầng chung; tầng dự án chỉ giữ từ vựng, trỏ về khối chung; không tách được cơ chế
nào mới ghi trọn ở dự án. Memory ba tầng, ghi ở tầng **cao nhất** còn đúng vì máy khác chỉ nhận hai tầng đầu: **chung**
`Memory/` · **dự án** `docs/agent-memory/<cùng tên>.md`, đi theo git · **máy** — chỉ đường dẫn cài đặt, bản đã cài, cấu
hình local. Quyết định của developer ở tầng dự án ghi
`### <chủ đề>` · `` `YYYY-MM` · developer chốt `` rồi nội dung.

**Qua cổng rồi đối chiếu với nội dung cũ** — mọi rule, skill, memory cùng chủ đề ở cả ba tầng: đã có thì thôi · là trường
hợp riêng của luật đang có thì trỏ về · **bổ trợ nhau hoặc là bản cải tiến thì tổng hợp thành một tri thức** — viết lại khối
cũ bao trọn cả hai, xoá bản thừa, sửa con trỏ, khối memory gộp thì cộng số vấp; tổng hợp theo quyền của file đích · mâu
thuẫn thì theo `docs` › Kỷ luật viết.

## Khối memory

```markdown
### <dấu hiệu nhận ra — không phải tên giải pháp>
`<YYYY-MM>` · vấp <n> · <đã đo | đọc tài liệu | suy luận | chuyển sang, chưa kiểm lại> · đúng với <điều kiện, nếu có>
**Thấy:** <triệu chứng>. **Vì:** <nguyên nhân>. **Làm:** <cách làm>.
```

- Tên trung tính, không tường thuật, không tên màn, tính năng, kịch bản của game nào. **Ghi ngay lúc vấp**, không đợi cuối
  phiên; trước khi ghi tìm dấu hiệu ở cả ba tầng: đã có thì sửa khối cũ; khối ở tầng thấp mà cơ chế khái quát được thì
  dời lên.
- **Vấp lại dù đã ghi** thì tăng số vấp — chỉ khi đó. Lên 2 thì **buộc đề xuất nâng cấp**, bậc cao nhất làm được, nâng xong
  xoá khối: ① *sửa gốc* — đổi API, tool của Horcrux để không vấp được nữa (đề xuất) · ② *máy canh* — hook, phép kiểm trong
  tool (đề xuất) · ③ *thành luật* (đề xuất) · ④ *thành tra cứu* — sự thật ổn định về engine, thư viện → `reference.md`
  (ghi thẳng, báo để veto). Trước khi nâng, coi cái hại và nguyên nhân trong mô tả cũ là giả thuyết: dựng ca tái hiện để đo, máy canh đo chính cái hại thật (không đo dấu hiệu bề mặt), đề xuất ①② ghi kèm kết quả chạy thử trên ca gốc.
- **Xoá** khi điều kiện "đúng với" đã hết hoặc hệ liên quan đã viết lại. **Dọn** khi file vượt trần hoặc developer yêu cầu:
  gộp khối trùng · kiểm lại khối *suy luận*, *chuyển sang* · khối trên sáu tháng mà vấp 1 thì xác minh hoặc xoá · xếp
  `inbox.md` về miền · báo bảng *giữ / gộp / nâng / xoá*. Xoá, dời khối bằng `Agent/Tools~/check_agent.py memory drop|move`.

## Trần và đo

`horcrux.md` 19 KB · mỗi `RULE.md` 14 KB · mỗi `SKILL.md` 8 KB · mỗi file memory 11 KB · mỗi mục `## ` của
`reference.md` 4 KB, vì agent đọc theo mục — vượt thì tách theo chủ đề con, thêm hàng Tra cứu; vượt thì không ghi thêm
tới khi dọn hoặc dời bớt — `RULE.md`, `SKILL.md` vượt trần là dấu hiệu chi tiết chưa dời sang tra cứu, tài liệu tool.
Dọn, dời xong mà còn chạm trần thì cân nhắc **nâng trần** kèm số đo context trước–sau; không gọt chữ đang tốt để nhét
thêm, vì chất lượng tệ đi.
`horcrux.md` là phần duy nhất đọc đầu phiên: thêm vào thì cắt chỗ khác. Kiểm bằng
`Agent/Tools~/check_agent.py all`. **Sửa luật thì đo** (`Agent/Tools~/`): context nạp trước–sau (`context_audit.py plan`) ·
ca hành vi bị chạm (`agent_evals.py plan --affected` để lấy danh sách ca chưa xanh và token ước tính, hỏi developer trước khi `run --affected` hay `run --rule <tên>`); dọn hay đề xuất nâng lấy số từ `context_audit.py hooks`, `files`. Số lấy từ log, transcript làm lý do cho luật, máy canh hay đề xuất: đọc từng ca bị đếm và phát lại trên bản công cụ hiện tại trước khi dùng. Skill, quy trình hay cơ chế mới cho agent thì chạy thử một lần trên việc thật đã có ở phiên trắng, so với bản cũ, trước khi coi là xong. Ca cũ xanh chỉ chứng minh hành vi cũ không
hỏng: báo tách *không hỏng hành vi cũ* · *hành vi mới đã kiểm* · *chưa kiểm*. Hành vi mới đáng giữ thì thêm ca vào
`evals.json` — có ca khó, kèm câu `ok`, `bad` để `selftest` chứng minh phép chấm đỏ được. Sửa phép chấm (script
`Agent/Tools~/`) thì `selftest` của nó phải đỏ khi bỏ bước vừa thêm: thêm ca bỏ bước đó vào `<script>_cases.json` cạnh nó rồi
chạy `docs/Editor/MutateCheck.md` › Bộ ca của `Agent/`.
