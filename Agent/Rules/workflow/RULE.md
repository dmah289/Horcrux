---
name: workflow
description: Dùng cho mọi việc khảo sát, đo, tạo, sửa — sáu pha tỉ lệ phạm vi, dừng hỏi, bậc thang nghiệm thu 3 tầng, bàn giao có bằng chứng.
---

# workflow — một việc, từ nhận việc tới bàn giao

| Pha | Mục đích | Mang sang | Dừng và hỏi khi |
|---|---|---|---|
| 1 · Hỏi rõ | lướt chỗ chạm, gỡ mơ hồ (NT1) | mục tiêu / **kịch bản** | còn mơ hồ; hai ý chọi nhau (ví dụ số) |
| 2 · Khảo sát | `reuse-gate` › Có sẵn chưa; hiện trạng | hiện trạng; *Đã khảo sát* | code/asset trái kịch bản hoặc chết |
| 3 · Thiết kế | `reuse-gate` › Có cần không, Đặt ở đâu | phương án, chỗ đặt, *Ngữ cảnh đã chốt* | phạm vi, tên, **chỗ đặt**, NT9, Phân xử |
| 4 · Triển khai | làm đúng mục tiêu và luật miền | thay đổi truy về mục tiêu | lệch kịch bản; khó đảo ngược; mốc config |
| 5 · Nghiệm thu | bậc thang 3 tầng; 2 nhịp test; soát diff | bằng chứng cuối; *Chưa kiểm* | lệch dữ liệu cũ; cảm giác; đỏ ngưỡng chốt |
| 6 · Bàn giao | báo bằng chứng, *Chưa kiểm* (NT10, NT11) | báo cáo; bài học/đề xuất | chờ chốt việc kế hoặc duyệt đề xuất |

**Độ sâu tỉ lệ độ mơ hồ và phạm vi:** việc rõ, cục bộ 1–2 file không đụng NT9/kiến trúc → khảo sát chỗ chạm, sửa, kiểm theo diff, báo gọn kèm bằng chứng và *Chưa kiểm*. Việc mới, mơ hồ hay chạm NT9/Horcrux → phỏng vấn chốt kịch bản (pha 1–2 xen kẽ), bày phương án và bàn giao đầy đủ.

## Chia phiên

Tách khi **brief ngắn gói gọn phần còn lại** (nhánh độc lập ở Thiết kế, hoặc ranh pha khi phiên dài); không cắt giữa bước dở (tra cứu › Phiên mới).

## Dừng và hỏi

Dừng chờ trả lời khi: kịch bản mơ hồ/cần lệch, khe hở **lớn / khó đảo ngược** (khe nhỏ: giả định NT1) · thao tác **khó đảo ngược** (ghi đè/xoá level, save, asset, đổi schema/wire format, ngoài git) · quyết định **thuộc developer** (phạm vi, tên, **chỗ đặt dự án hay Horcrux** theo NT7, điều đã chốt, NT9) · hai ý chọi nhau (ví dụ số), ngoài Phân xử, hai luật trái output (`horcrux.md` › Thứ tự khi va chạm) · config chưa rõ nháp/mốc, đỏ ngưỡng chốt, hoặc làm lệch dữ liệu cũ đã chốt.

**Developer bảo đừng hỏi, làm nhanh:** gom đủ câu hỏi vào **một lượt** kèm phương án đề xuất rồi chờ — không tự chọn mặc định, không viết code trước. **Đề xuất ngoài kịch bản** không dừng: nêu 1 dòng ở Thiết kế/Bàn giao.

## Hỏi rõ

Rà 5 góc nhìn — chỉ hỏi điều thật sự chưa rõ mà code chưa trả lời: **Ai dùng** (caller thật) · **Mục tiêu** (hành vi, cảm giác, nghiệm thu) · **Ngân sách** (nhịp NT3, hot path, platform) · **Ranh giới** (độc lập/kết hợp, dự án/Horcrux) · **Hướng thật** (sắp đổi chắc chắn; *có thể* cần → *Mở rộng sau*). Mơ hồ thì viết lại **kịch bản** (*ai làm gì → hệ phản ứng → thấy gì*, ca biên, không làm, nghiệm thu); yêu cầu đắt hỏi lại 1 lần. Code hẹp hơn thiết kế đã chốt là lỗi cần sửa, không hỏi.

## Khảo sát

Chỉ nêu **phát hiện làm đổi quyết định** (*file/dòng · ý định · chủ ý hay trôi*), không kể lại code; xác nhận thứ sắp dựa vào đang chạy/vẽ thật.

## Thiết kế

Nhiều hướng hay chạm kiến trúc thì **bày phương án rồi chốt một** (*là gì · được · mất* theo NT1–NT8); đề xuất lớn, tài liệu hệ, Plan mở đầu bằng *Ngữ cảnh đã chốt* (tra cứu › Thiết kế). Săn NT7; thao tác tay/script tạm **lặp từ lần hai** thì đề xuất công cụ.

## Triển khai

Ngoài mục tiêu đã chốt là phạm vi mới — dừng hỏi. **Bản ghi nhiều nơi đọc** thì grep kê đủ nơi đọc trước khi sửa (tra cứu › Đối chiếu). **Số config là nháp** tới khi chốt: đổi đơn vị/công thức giữ hành vi bất biến, không tự quy đổi số cũ (tra cứu › Config nháp). Commit theo pathspec; nhiều commit đề xuất gộp (tra cứu › Git).

## Nghiệm thu

**Bậc thang viết test 3 tầng** (khóa tuần tự, không nhảy cóc, không dựng mock che bước nối chưa đo thật):
1. **Tầng 1 · Ca cơ bản trọn luồng thật:** phủ đủ nhánh thao tác cơ bản của người dùng/caller (tạo, duyệt, **từ chối/bỏ chọn**, rỗng, huỷ, lưu–nạp lại) xuyên qua cửa vào thật và dữ liệu có cấu trúc thật; chưa xanh trọn Tầng 1 chưa đi tiếp.
2. **Tầng 2 · Tập dữ liệu thật & Bán kính ảnh hưởng trước khi chốt logic:** viết/sửa phép đo, parser, công thức chấm, di trú hay hàm đổi dữ liệu bền thì đối chiếu trước–sau trên **mẫu dữ liệu thật đa dạng** đang có; làm lệch kết quả dữ liệu đã chốt → **dừng báo số mục lệch + chi phí chạy lại** để giữ tương thích hoặc tách trường mới, cấm âm thầm đổi làm hỏng dữ liệu cũ.
3. **Tầng 3 · Ca biên phá giả định:** biên dữ liệu (`0`, `1`, sát/vượt ngưỡng, **hai phía mỗi biên**, nhiều dòng/Unicode/CRLF), biến cố **xen ngang giữa luồng** (huỷ, reload, dữ liệu lạ chen giữa chứ không chỉ ở đầu luồng), và `1 ca đỏ-trước` cho mỗi lỗi vá.

**Hai nhịp chạy test:** *Vòng trong (< vài giây)* lúc đang phát triển và vá lỗi chỉ chạy test cô lập của đúng hàm/module vừa chạm tới khi xanh đủ Tầng 1 → 2 → 3 · *Vòng ngoài (1 lần cuối việc)* khóa xong cả 3 tầng mới chạy cổng kiểm theo diff (`compile-check`, `precommit`); trọn bộ toàn repo chỉ chạy ở `prepush`/trước merge hoặc khi xoá/đổi chữ ký hàm chung (lượt cần Editor của developer thì gửi lệnh nguyên văn — tra cứu › Lệnh chạy nền).

| Tiêu chí | Bằng chứng | Ai chạy |
|---|---|---|
| thuật toán, công thức, parser, serialize | phép kiểm qua cửa thật, đáp án độc lập | agent |
| tên, tham chiếu, đồng bộ tài liệu | grep quét | agent |
| code C# · hiệu năng | `compile-check` · số trước–sau tại chỗ đo | agent |
| đúng–sai rõ nhưng kiểm tay dễ sót | vét cạn (tra cứu › Heuristic, vét cạn) | agent đề xuất |
| cảm giác chơi, nhịp, hình ảnh · máy thật | **chơi thử** kịch bản ngắn nhất · cheat / `feel-tune` | **developer**, QA |

Một luồng chỉ xong khi đã chạy qua **cửa thật trên dữ liệu thật**. Mỗi mục tiêu có bằng chứng **sau sửa cuối** hoặc kịch bản chơi thử (*vào đâu · làm gì · nhìn gì · dấu hiệu hỏng*), phần chưa phủ ghi ở *Chưa kiểm*. Soát diff theo NT2–NT5, NT8 (tra cứu › Nghiệm thu); phép kiểm phải **tất định** và **đỏ được** khi sai.

## Bàn giao

Theo NT10, NT11: nêu **bằng chứng sau sửa cuối cho từng mục tiêu**, **phạm vi chưa kiểm** (máy/tỉ lệ màn/Simulator, chuỗi dài, ca biên chưa chạy), và *chỉ khi có* mới nêu thao tác Editor tay, đề xuất ngoài phạm vi, bài học vừa ghi. Gọi đúng tên code; sau chờ dài soát lại git (tra cứu › Git).

**Sổ tay** — khung nhiều hạng mục (việc gọn báo thẳng, không ép khung):
```
Kịch bản        * <mục tiêu> → <bằng chứng | cần chơi thử: …>
Chưa kiểm       * <phạm vi, ca khó chưa kiểm — kèm lý do>
Thao tác Editor   <việc làm tay>  ·  Đề xuất   <hạng mục — vì lý do>
Đã ghi            <file · "tiêu đề">  ·  Tiếp theo * <việc kế | không còn>
```
Chỉ ghi `lessons` khi vấp bẫy không hiển nhiên; chỉ đề xuất *Học cách triển khai* (tra cứu › Học cách triển khai) khi script tạm/thao tác tay lặp từ lần hai.

## Tra cứu — `workflow/reference.md`

| Chạm | Mục |
|---|---|
| commit, `index.lock`, submodule, git song song | Git |
| file nhiễu, worktree | File nhiễu, worktree |
| đối chiếu code/asset; bản ghi nhiều nơi đọc | Đối chiếu |
| *Ngữ cảnh đã chốt*; đề xuất công cụ | Thiết kế |
| đổi đơn vị, trục, công thức config | Config nháp |
| soát diff, ca khó hệ thống, `MutateCheck`, tất định | Nghiệm thu |
| chọn ngưỡng heuristic; vét cạn | Heuristic, vét cạn |
| dựng ca có đáp án; gán nhãn mắt | Đáp án dựng |
| đổi phép đo, so số trước–sau; tìm nguyên nhân trên máy đang bận | Đo trước–sau |
| hướng dẫn tay, Play/cheat, wire format, asset sống | Kiểm trên dữ liệu thật |
| giao subagent, chạy Plan, soát chéo | Subagent |
| tách phiên mới, viết brief | Phiên mới |
| đóng gói script tạm / thao tác lặp | Học cách triển khai |
| Python, sandbox, lệnh bị chặn | Công cụ |
| kiểm dài, giao developer, chạy nền | Lệnh chạy nền |
| bash, PowerShell, Git Bash | Shell trên Windows |
| selftest Python, cô lập cây tạm | Selftest |
| bọc CLI, chấm model, gom git, xoá hàm | Script công cụ |
| ghi nguyên tử, khoá OS, hardlink | Khoá, ghi file |
