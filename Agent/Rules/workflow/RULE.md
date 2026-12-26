---
name: workflow
description: Dùng cho mọi việc tạo, sửa — sáu bước từ hỏi rõ tới bàn giao, cổng ra mỗi bước, lúc dừng và hỏi, nghiệm thu theo loại tiêu chí.
---

# workflow — một việc, từ nhận việc tới bàn giao

| Bước | Làm | Cổng ra — thứ mang sang bước sau | Khi nào dừng và hỏi |
|---|---|---|---|
| 1 · Hỏi rõ | đọc lướt chỗ chạm để không hỏi điều code đã có; phỏng vấn 5 nhóm tới hết mơ hồ | **kịch bản** developer xác nhận | yêu cầu còn mơ hồ; hai câu trả lời chọi nhau (hỏi kèm ví dụ số) |
| 2 · Khảo sát | `reuse-gate` › Có sẵn chưa (khi tạo, sửa); đối chiếu ý định code, asset đang có | bảng *Đã khảo sát*; phát hiện đổi quyết định đã hỏi | code, asset hiện tại trái kịch bản hoặc không chạy thật |
| 3 · Thiết kế | `reuse-gate` › Có cần không, Đặt ở đâu; bày phương án, săn module hoá (NT7) | phương án chốt, chỗ đặt, *Ngữ cảnh đã chốt*; cải tiến Horcrux đã vào phương án | quyết định thuộc developer (phạm vi, tên, **chỗ đặt phần đang làm**, NT9, va chạm ngoài bảng Phân xử) |
| 4 · Triển khai | làm đúng kịch bản và luật miền theo bảng chỉ dẫn | mỗi thay đổi truy về một dòng kịch bản | phát sinh hành vi ngoài kịch bản; thao tác khó đảo ngược; số config chưa rõ nháp hay mốc |
| 5 · Nghiệm thu | ca dễ phủ hết, ca khó chọn có chủ đích; soát diff; phép kiểm theo loại tiêu chí | mỗi dòng kịch bản có bằng chứng sau thay đổi cuối (hoặc giao chơi thử); *Chưa kiểm* đã ghi | tiêu chí cảm giác chơi, hình ảnh; phép kiểm đỏ do lệch thiết kế đã duyệt |
| 6 · Bàn giao | báo cáo gọn, chưng cất bài học (`lessons`), mời *Học cách triển khai* | khối Bàn giao + (`Đã ghi` hoặc `Không ghi`) + câu hỏi một chạm | chờ developer quyết việc *Tiếp theo* hoặc đồng ý *Học cách triển khai* |

Bước 1 và 2 **xen kẽ**: đọc lướt ở Bước 1 chỉ đủ để không hỏi điều code đã có; chốt kịch bản rồi mới khảo sát toàn diện ở Bước 2, lộ mơ hồ mới thì quay về Bước 1. **Qua mỗi cổng ra viết một dòng** *bước vừa xong · thứ mang sang*. Việc nhỏ vẫn đi đủ sáu bước, gộp nhiều cổng một dòng.

## Chia phiên

Tách khi **brief ngắn gói được thứ phần sau cần**, không theo ngưỡng cứng. **Ở Thiết kế:** phần độc lập (không chờ nhau, không chung file, không chung Editor) đề xuất mỗi phần một phiên. **Ở cổng ra:** phiên dài mà phần còn lại nhiều lượt, cần ít ngữ cảnh cũ thì đề xuất phiên mới; không cắt giữa bước (tra cứu › Phiên mới).

## Dừng và hỏi

Dừng, hỏi, chờ trả lời khi gặp điểm dừng ở bảng trên, cụ thể:

- kịch bản chưa chốt, cần lệch kịch bản, hoặc khe hở **lớn / khó đảo ngược** (khe nhỏ: giả định theo NT1);
- thao tác **khó đảo ngược**: ghi đè, xoá dữ liệu đã author (level, save, asset) · migration schema, wire format · ngoài git;
- quyết định **thuộc developer**: phạm vi · tên, thuật ngữ · **chỗ đặt dự án hay Horcrux của phần thuộc kịch bản đang làm** (NT7) · thứ developer đã chốt · ba ranh giới cứng (NT9);
- hai câu trả lời chọi nhau (hỏi lại kèm ví dụ số) · va chạm ngoài bảng Phân xử · hai luật nói khác nhau (`horcrux.md` › Thứ tự khi va chạm);
- số config chưa rõ nháp hay mốc · phép kiểm đỏ ở mức, ngưỡng thiết kế đã duyệt.

**Developer bảo đừng hỏi, làm nhanh** thì bớt số vòng, không bỏ điểm dừng: gom mọi điểm dừng vào một lượt hỏi, mỗi câu kèm phương án đề xuất để trả lời một chữ, rồi chờ; không tự chọn mặc định rồi làm luôn.

**Đề xuất ngoài kịch bản đang làm không phải chỗ dừng** — module hoá, cải tiến Horcrux, công cụ ở code lân cận: nêu một dòng kèm giá ở Thiết kế hoặc Bàn giao rồi làm tiếp (`horcrux.md` › Phân xử NT1 × NT7, NT1 × NT6).

## Hỏi rõ

Hỏi đủ năm nhóm, gom câu theo vòng, **nhiều vòng tới khi hết mơ hồ**; nhóm đã chắc thì nêu giả định xác nhận. **Phương án, giới hạn, con số nêu trong câu hỏi đã đọc tại nguồn:** quyết định đã ghi, code đọc dữ liệu đó, số đếm bằng đúng bộ lọc sẽ dùng; code hẹp hơn thiết kế đã chốt là lỗi phải sửa, không phải câu hỏi.

| Nhóm | Với tài liệu | Với code hoặc plan |
|---|---|---|
| **Ai dùng** | ai đọc, để làm gì, biết sẵn tới đâu | ai gọi, ở đâu, có caller thật **ngay bây giờ** chưa |
| **Mục tiêu** | đọc xong làm được gì | hành vi, cảm giác gì, nghiệm thu bằng gì |
| **Ngân sách** | sâu, dài bao nhiêu | nhịp (NT3), hot path, platform |
| **Ranh giới** | giải ở đây hay trỏ đi | class này hay hệ khác; độc lập hay kết hợp; dự án hay Horcrux |
| **Hướng thật** | hệ sắp đổi gì | **chắc chắn** sắp cần gì; *có thể* cần thì chưa |

**Kịch bản** viết lại để developer xác nhận: *ai làm gì → hệ phản ứng gì → thấy gì* · ca biên · thứ cố ý không làm · nghiệm thu bằng gì. Thứ developer tự nêu hỏi lại một lần để cân đắt–lợi, rồi theo developer.

## Khảo sát

Với **mỗi phát hiện đổi quyết định đang bàn**: **thấy gì** (file, dòng) · **hiểu ý định là gì** (hỏi khớp thiết kế không) · **chủ ý hay đã trôi**. Không kể lại code. **Thứ sắp thay hay dựa vào phải soát có chạy thật không** — code gọi mà asset không vẽ thì không lỗi nào báo.

## Thiết kế

**Bày phương án rồi chốt một:** mỗi phương án một dòng *là gì · được gì · mất gì*, chốt theo tám yêu cầu, không theo dễ làm. Quyết định thuộc developer thì chỉ thu hẹp; tên chưa chốt chưa vào code, tài liệu. Mở đầu đề xuất, tài liệu, Plan bằng *Ngữ cảnh đã chốt* (tra cứu › Thiết kế). **Mốc nghiệm thu đặt cùng lúc với phạm vi:** dò từng ca đã biết xem phạm vi vừa chốt có chứa nó không. **Săn module hoá (NT7)** trên từng phần sắp viết; **việc lặp từ lần thứ hai thì đề xuất công cụ** (mặc định ở Horcrux, lớp nối ở dự án).

## Triển khai

Thay đổi không truy về dòng kịch bản nào là phạm vi mới — dừng hỏi. **Đổi thứ nhiều nơi cùng đọc** (thêm dạng, thêm ô, đổi nghĩa một bản ghi) thì liệt kê đủ nơi đọc trước khi sửa nơi đầu, sửa hết trong một việc (tra cứu › Đối chiếu). **Số config là nháp** tới khi developer chốt: đổi đơn vị, trục, công thức thì giữ hành vi thuật toán, không tự ánh xạ số cũ (tra cứu › Config nháp). Commit đúng phần việc theo pathspec; xong việc đề xuất gộp commit dự án và submodule (tra cứu › Git).

## Nghiệm thu

**Kiểm vừa đủ — mỗi lượt kiểm tốn thời gian và hạn mức của developer:** agent kiểm thứ chơi thử và QA không thấy hoặc thấy muộn; phạm vi theo diff, phép kiểm đã có kết quả không chạy lại khi phần sửa sau không chạm nó; phép developer kiểm nhanh hơn thì báo, giao kèm lệnh (tra cứu › Lệnh chạy nền). **Ca dễ phủ hết** (gom dạng bảng cho rẻ); **ca khó chọn có chủ đích** từ các chỗ hệ dễ sai (tra cứu › Nghiệm thu › Ca khó): ca sai làm hỏng dữ liệu ghi ra, thuật toán lõi hay tiến độ phải có phép kiểm, phần còn lại ghi rõ vào *Chưa kiểm*.

| Tiêu chí | Bằng chứng | Ai chạy |
|---|---|---|
| thuật toán tất định, công thức, parser, serialize | phép kiểm chạy được, đi qua đúng cửa hệ dùng thật | agent |
| tên, tham chiếu, đồng bộ tài liệu | grep quét | agent |
| code C# đã sửa | `compile-check` | agent |
| hiệu năng | số trước–sau tại chỗ đo | agent |
| đúng–sai xác định được mà làm tay chậm, sót | vét cạn | agent, **tự đề xuất** |
| cảm giác chơi, nhịp, độ khó, hình ảnh | **chơi thử** | **developer** |
| kịch bản hành vi trên build | chơi qua kịch bản, cheat rút đường | developer, QA; agent khi máy thật nối được (`feel-tune`) |

- **Đối chiếu kịch bản:** mỗi dòng kịch bản đã chốt ứng với một bằng chứng **sau thay đổi cuối chạm nó**, hoặc một kịch bản chơi thử đã giao.
- **Soát phần thêm của diff** theo NT2, NT3, NT4, NT5, NT8 — không phép kiểm nào khác bắt (tra cứu › Nghiệm thu › Soát diff).
- **Đáp án độc lập với code đang kiểm:** giá trị mong đợi lấy từ kịch bản, tính tay hay một cách tính khác (vét cạn, bản cũ đã đúng); không gọi lại hàm đang kiểm, không chép công thức của nó. **Dữ liệu thử lấy từ đầu ra thật của bên ghi:** bên đọc chạy trên ca thật trước khi coi selftest xanh là bằng chứng.
- **Phép kiểm phải đỏ được** khi bỏ bước nó canh, và **tất định**: đỏ chập chờn là lỗi phải tìm, không chạy lại tới khi xanh. **Số đo nằm trên đúng vật được hỏi**, ở điều kiện nơi dùng thật.
- **Cảm giác — dừng và giao, không dựng proxy.** Báo *"cần chơi thử"* kèm kịch bản: *vào đâu · làm gì (ngắn nhất) · nhìn gì · khác trước ra sao · dấu hiệu hỏng*. Play qua công cụ chỉ cho thứ developer **không cảm được** (trace, số đo, trạng thái nội bộ).

## Bàn giao

Báo cáo theo NT10, NT11: mỗi *đã làm, đã xanh* truy về kết quả tool sau thay đổi cuối chạm phần nó nói · thuật ngữ buộc dùng giải nghĩa lần đầu · gọi khái niệm **đúng tên trong code** · ví dụ kiểm trên code trước khi đưa. Trước khi báo, đọc lại trạng thái git nếu đã có lượt chờ dài (tra cứu › Git). Kết bằng khối (bốn dòng `*` luôn có; dòng khác bỏ khi trống; chọn đúng một giữa `Đã ghi` và `Không ghi`):

```
Kịch bản        * <dòng> → <bằng chứng | cần chơi thử: …>
Chưa kiểm       * <ca khó không có bằng chứng — vì lý do; phủ hết thì ghi "không">
Thao tác Editor   <việc developer làm tay, kể cả bước công cụ bị từ chối>
Đề xuất           <module hoá ngoài kịch bản, cải tiến Horcrux, công cụ, nâng bậc bài học> — vì <lý do>
Đã ghi | Không ghi * <file · "tiêu đề" (mới | vấp n → n+1) — hoặc lý do không ghi>
Về bạn            <nhận xét cho mục developer-only, nếu có>
Tiếp theo       * <việc kế · agent tự làm | cần developer · điều kiện vào — hết việc ghi "không còn">
```

**Chưng cất là bắt buộc, không đợi nhắc:** tìm tư tưởng, bài học dùng chung từ thứ developer yêu cầu, sửa, đồng ý — tách
khỏi quyết định riêng, kèm vì sao — có thì ghi theo `lessons`. Tóm phiên để quét: `Agent/Tools~/context_audit.py digest`.

**Luật cứng — mọi bàn giao kết bằng đề xuất *Học cách triển khai***, cả khi Không ghi: một câu hỏi
một chạm, mời tổng hợp, đúc rút kinh nghiệm triển khai, tri thức, quy trình của task — phiên này và các phiên nó mở —
vào Horcrux, lưu tool, script tái dùng được vào Horcrux. Đồng ý thì theo tra cứu › Học cách triển khai; lượt ấy không
đề xuất lại.

## Tra cứu — `workflow/reference.md`

| Chạm | Mục |
|---|---|
| commit, `index.lock`, working tree có sửa dở, submodule, file đổi giữa phiên, developer thao tác git song song | Git |
| file nhiễu, worktree | File nhiễu, worktree |
| phỏng vấn, đọc code, asset, cấu hình để đối chiếu; thêm dạng, thêm ô, đổi nghĩa bản ghi nhiều nơi đọc | Đối chiếu |
| viết đề xuất, mở đầu tài liệu, Plan; đề xuất công cụ | Thiết kế |
| đổi đơn vị, trục, công thức của số trong asset, bảng cấu hình, remote config | Config nháp |
| soát diff, chọn ca khó, viết test, đối chứng | Nghiệm thu |
| chọn cách đo, ngưỡng, phạm vi của một bước soát; vét cạn | Heuristic, vét cạn |
| sửa cách tính của một phép đo; so số trước và sau; số đã ghi, đã duyệt dựa trên phép đo vừa đổi | Đo trước–sau |
| hướng dẫn developer tự làm, Play qua công cụ, cheat để kiểm, wire format, test trên asset nội dung | Kiểm trên dữ liệu thật |
| giao việc cho subagent, chạy Plan bằng subagent, soát chéo | Subagent |
| chia việc sang phiên mới, phiên đã dài, viết brief | Phiên mới |
| lượt Học cách triển khai: quét phiên, script tạm thành công cụ | Học cách triển khai |
| chạy script Python, lệnh bị harness từ chối | Công cụ |
| lượt kiểm dài, giao developer chạy; lệnh chạy nền, chờ kết quả, chạy song song trong một lệnh | Lệnh chạy nền |
| heredoc, script bash, pipeline, Git Bash | Shell trên Windows |
| viết selftest Python, cây tạm, dữ liệu thử | Selftest |
| script gọi CLI ngoài, git, đọc file chương trình khác ghi; xoá hàm module | Script công cụ |
| ghi nguyên tử, ghi nối, khoá liên tiến trình trên Windows | Khoá, ghi file |
