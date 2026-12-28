---
name: lessons
description: Dùng khi ghi bài học, tri thức vào Agent/ hay memory — vừa vấp bẫy không hiển nhiên, được nhờ ghi — và khi sửa rule, skill, reference, memory (cổng chặn phình chữ, khối memory, vòng đời, trần, đối chứng đúng chỗ).
---

# lessons — ghi tri thức vào đúng tầng

## Rule, skill, reference

`RULE.md` và `SKILL.md` chỉ giữ luật và tư tưởng đúng cho mọi game Unity — viết ở mức *cần đạt gì*, không trình tự cứng, không lệnh chi tiết (`RULE.md`, `SKILL.md`: developer duyệt trước khi sửa). `Nền tảng`, `Sổ tay` đã ổn định vào `reference.md` (mỗi mục một hàng bảng Tra cứu); lệnh, cờ, mẫu script và cách đọc kết quả của công cụ vào `docs/Editor/<Tool>.md` (`reference.md` và tài liệu tool: agent cập nhật cùng việc đã duyệt rồi báo để developer phủ quyết). Trước khi thêm dòng mới, luôn ưu tiên gộp vào luật đang có (`horcrux.md` › Các loại: một điều một nơi).

## Cổng ghi

**Sửa ở gốc trước khi ghi chữ:** lỗi chắn được bằng sửa code, mặc định an toàn hay câu báo lỗi rõ ngay trong tool thì **sửa tool và không ghi vào `Agent/`**. Chỉ đưa vào tầng chung `Agent/` điều **agent không tự suy ra ngay từ code/mã lỗi** và **lặp lại được ở ≥ 2 dự án Unity**.

Một điều mới đi từ trên xuống, dừng ở câu đầu tiên trả lời "có":

| # | Câu hỏi | Có → xử lý | Quyền |
|---|---|---|---|
| 0 | Chắn được ngay bằng sửa tool/câu báo lỗi, hoặc agent tự suy ra từ code/mã lỗi, hoặc chỉ là hằng số/trạng thái git đã ghi? | *sửa thẳng ở tool (nếu là lỗi tool) và **không ghi vào `Agent/`*** | |
| 1 | Chỉ đúng cho bài toán hoặc hệ đang làm? | Plan (đang dựng) · tài liệu module (đã dựng) | ghi thẳng |
| 2 | Chỉ đúng cho máy này — đường dẫn cài đặt, bản đã cài, cấu hình local? | memory máy | ghi thẳng |
| 3 | Chỉ đúng cho dự án này? **Khái quát trước**: phần cơ chế đi tiếp xuống câu 5–7, chỉ phần từ vựng dừng ở đây | *ràng buộc* → `AGENTS.md` dự án · *sự thật, bài học, quyết định* → `docs/agent-memory/` | đề xuất · ghi thẳng |
| 4 | Nói về chính developer? | mục developer-only | **agent không ghi**, nêu trong báo cáo |
| 5 | Là tư tưởng cho một loại việc lặp lại ở ≥ 2 dự án Unity? | `Skills/<việc>/SKILL.md` (`Sổ tay` ổn định vào `reference.md`, lệnh vào tài liệu tool) | `SKILL.md`: developer duyệt · `reference.md`, tool: cập nhật, báo để phủ quyết |
| 6 | Là **lựa chọn** của ta (có phương án hợp lệ khác mà ta không chọn), đúng ở ≥ 2 dự án Unity? | `Rules/<miền>/RULE.md` (`Nền tảng`, `Sổ tay` vào `reference.md`) | `RULE.md`: developer duyệt · `reference.md`: cập nhật, báo để phủ quyết |
| 7 | Là **sự thật** hay **bài học** không hiển nhiên về engine, thư viện, công cụ, lặp lại ở ≥ 2 dự án Unity? | `Memory/<miền>.md`; chưa rõ miền thì `Memory/inbox.md` | ghi thẳng |

**Khái quát trước khi hạ tầng:** tách *cơ chế* (vì sao vấp, cách tránh) khỏi *từ vựng* (tên type, đường dẫn, con số, scene). Cơ chế viết không gọi tên dự án và lên tầng chung; tầng dự án (`docs/agent-memory/<tên>.md`) chỉ giữ từ vựng, trỏ về khối chung; tầng máy chỉ giữ đường dẫn và cấu hình local. Quyết định developer chốt ở tầng dự án ghi `### <chủ đề>` · `` `YYYY-MM` · developer chốt ``.

**Qua cổng rồi đối chiếu nội dung cũ** ở cả ba tầng: đã có thì thôi · là trường hợp riêng thì trỏ về · bổ trợ hay cải tiến thì **tổng hợp thành một khối duy nhất** (xoá bản thừa, sửa con trỏ, cộng số vấp theo quyền file đích) · mâu thuẫn thì theo `docs` › Kỷ luật viết.

## Khối memory

```markdown
### <dấu hiệu nhận ra — không phải tên giải pháp>
`<YYYY-MM>` · vấp <n> · <đã đo | đọc tài liệu | suy luận | chuyển sang, chưa kiểm lại> · đúng với <điều kiện, nếu có>
**Thấy:** <triệu chứng>. **Vì:** <nguyên nhân>. **Làm:** <cách làm>.
```

- Tên trung tính, không tường thuật, không tên màn/kịch bản của game nào. Ghi ngay khi thực sự vấp bẫy tốn lượt thử lại; tìm dấu hiệu ở cả ba tầng trước khi ghi để sửa khối cũ hoặc nâng khối tầng thấp lên thay vì tạo trùng.
- **Vấp lại dù đã ghi** thì tăng số vấp. Từ `vấp 2` **buộc đề xuất nâng cấp** ở bậc cao nhất làm được, nâng xong xoá khối: ① *sửa gốc* ở API/tool Horcrux (đề xuất) · ② *máy canh* bằng hook/phép kiểm (đề xuất; dựng ca tái hiện đo đúng cái hại thật) · ③ *thành luật* (developer duyệt) · ④ *thành tra cứu* ổn định ở `reference.md` (cập nhật cùng việc, báo để phủ quyết).
- **Máy canh và luật né lỗi ngoài:** ghi kèm phiên bản đã đo + ca tái hiện (lên bản mới hết lỗi thì gỡ luôn luật, hook và ca kiểm); hook chỉ quy trách nhiệm trong phạm vi thao tác vừa chạm, và khi chặn nhiều lần thì tách lần đầu phiên / sau compact khỏi lặp trong chặng bằng `context_audit.py hooks`.
- **Xoá và dọn:** xoá ngay khi điều kiện `đúng với` đã hết hoặc hệ đã sửa gốc. Khi file sát trần hoặc developer yêu cầu: gộp khối trùng, kiểm lại khối *suy luận* / *chuyển sang*, xoá khối trên 6 tháng `vấp 1` không còn áp, xếp `inbox.md` về miền (`Agent/Tools~/check_agent.py memory drop|move`) và báo bảng *giữ / gộp / nâng / xoá*.

## Trần và đo

`horcrux.md` 19 KB · mỗi `RULE.md` 14,15 KB · mỗi `SKILL.md` 8 KB · mỗi file memory 11 KB · mỗi mục `## ` của `reference.md` 4 KB (vượt thì tách mục con + hàng Tra cứu, hoặc dời chi tiết sang tra cứu/tài liệu tool; dọn xong vẫn chạm trần mới cân nhắc nâng trần kèm số đo context trước–sau, không cắt chữ đang tốt để nhét thêm). Kiểm bằng `Agent/Tools~/check_agent.py all`.

**Sửa luật và công cụ kiểm:** đo context nạp trước–sau (`context_audit.py plan`) và xem ca hành vi bị chạm (`agent_evals.py plan --affected`, hỏi developer trước khi `run`). Số từ log/transcript dùng làm lý do phải đọc từng ca và phát lại trên công cụ hiện tại. Hành vi luật mới đáng giữ thì thêm vào `evals.json` kèm mẫu `ok`, `bad` để `agent_evals.py selftest` đỏ được. **Đối chứng đột biến (`docs/Editor/MutateCheck.md`) chỉ bắt buộc cho cổng chặn tự động, phép chấm và cơ chế bảo toàn dữ liệu**, và khi sửa chỉ chạy trên **hàm vừa đổi** (`mutate_check.py revert` / `--changed`); script báo cáo, đọc log hay tra cứu chỉ cần `selftest` phủ ca biên và 1 ca đỏ-trước cho mỗi bug sửa, không bắt nuôi `*_cases.json` tĩnh cho mọi nhánh.
