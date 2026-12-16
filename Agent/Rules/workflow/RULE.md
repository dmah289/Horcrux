---
name: workflow
description: Dùng cho mọi việc tạo, sửa — sáu bước từ hỏi rõ tới bàn giao, cổng ra mỗi bước, lúc dừng và hỏi, nghiệm thu theo loại tiêu chí.
---

# workflow — một việc, từ nhận việc tới bàn giao

| Bước | Làm | Cổng ra — thứ mang sang bước sau |
|---|---|---|
| 1 · Hỏi rõ | phỏng vấn tới khi hết chỗ mơ hồ | **kịch bản** developer xác nhận |
| 2 · Khảo sát | `reuse-gate` › Có sẵn chưa · đối chiếu phát hiện với developer | bảng *Đã khảo sát*; phát hiện đổi quyết định đã được hỏi |
| 3 · Thiết kế | `reuse-gate` › Có cần không, Đặt ở đâu · bày phương án | phương án đã chốt, chỗ đặt, *Ngữ cảnh đã chốt*; cải tiến Horcrux đã vào phương án, đề xuất NT7 đã nêu |
| 4 · Triển khai | làm theo kịch bản, luật miền theo bảng chỉ dẫn | mỗi thay đổi truy về một dòng kịch bản |
| 5 · Nghiệm thu | phép kiểm theo loại tiêu chí | mỗi dòng kịch bản có bằng chứng, hoặc đã giao developer chơi thử; ca khó chưa kiểm đã nêu |
| 6 · Bàn giao | báo cáo, chưng cất bài học | khối Bàn giao |

Bước 1 và 2 **xen kẽ**: khảo sát nhanh trước để không hỏi điều code đã trả lời; khảo sát lộ chỗ mơ hồ thì hỏi tiếp. Sang
Thiết kế chỉ khi kịch bản đã chốt; bước sau lộ chỗ mơ hồ thì quay lại bước 1. **Qua mỗi cổng ra viết một dòng** *bước vừa
xong · thứ mang sang*, để cả hai bên biết đang ở đâu. Việc nhỏ vẫn đi đủ sáu bước, gộp nhiều cổng vào một dòng.

## Chia phiên

Context lớn dần làm mọi lượt sau đắt hơn; phiên mới trắng kèm brief cắt được phần đó, nhưng trả lại sàn cố định và phần
nạp lại. Tách khi **brief ngắn gói được thứ phần sau cần**, không theo ngưỡng cứng. **Ở Thiết kế:** việc có phần độc lập —
không cần kết quả của nhau, không chạm cùng file, không cùng chiếm Editor — thì đề xuất mỗi phần một phiên. **Ở mỗi cổng
ra:** phiên đã dài mà phần còn lại còn nhiều lượt, cần ít thứ trong context, thì đề xuất phiên mới; không cắt giữa bước.
Đề xuất, developer quyết. Đo, dấu hiệu, brief: tra cứu › Phiên mới.

## Dừng và hỏi

Dừng, hỏi, chờ trả lời khi:

- kịch bản chưa chốt, hoặc cần lệch khỏi kịch bản đã chốt;
- khe hở **lớn** hoặc **không đảo ngược được** (khe nhỏ: giả định theo NT1, làm tiếp);
- thao tác **khó đảo ngược**: ghi đè hay xoá dữ liệu đã author (level, save, asset) · migration schema, wire format · thứ
  ngoài version control;
- quyết định **thuộc developer**: phạm vi · tên, thuật ngữ · chỗ đặt dự án hay Horcrux · thứ developer đã quyết · đụng
  một trong ba ranh giới cứng (NT9);
- hai câu trả lời chọi nhau — hỏi lại đúng chỗ va kèm một ví dụ số, không tự chọn câu thắng;
- hai yêu cầu va nhau mà bảng Phân xử không có · hai luật nói khác nhau, theo `horcrux.md` › Thứ tự khi va chạm;
- số config chưa rõ là nháp hay mốc (Triển khai).

**Developer bảo đừng hỏi, làm nhanh** thì bớt số vòng, không bớt điểm dừng: khe nhỏ giả định theo NT1; gặp điểm dừng ở
trên thì vẫn dừng trước khi lên plan hay làm, hỏi gom một lượt, mỗi câu kèm phương án đề xuất để trả lời một chữ, rồi chờ.
Mặc định tự chọn rồi làm tiếp, chờ duyệt cả gói, không thay được câu hỏi: đoán sai phạm vi là bỏ cả phần đã làm.

**Đề xuất không phải chỗ dừng** — module hoá, công cụ, hướng developer chưa nghĩ tới: nêu một dòng kèm giá rồi làm tiếp
phần đã chốt. Vào output khi nào: Phân xử NT1 × NT7 (chờ duyệt), NT1 × NT6 (cải tiến Horcrux việc đang cần thì áp luôn).

## Hỏi rõ

Đoán thừa là hàm không caller; đoán thiếu là chữ ký chặn hướng dùng thật. Hỏi đủ năm nhóm, mỗi vòng gom câu hỏi lại,
**nhiều vòng tới khi hết chỗ mơ hồ**; nhóm đã biết chắc thì nêu giả định để xác nhận.

| Nhóm | Với tài liệu | Với code hoặc plan |
|---|---|---|
| **Ai dùng** | ai đọc, để làm gì, biết sẵn tới đâu | ai gọi, ở đâu, có caller thật **ngay bây giờ** chưa |
| **Mục tiêu** | đọc xong làm được gì | hành vi hay cảm giác gì, nghiệm thu bằng gì |
| **Ngân sách** | sâu, dài bao nhiêu | nhịp (NT3), hot path, platform |
| **Ranh giới** | giải ở đây hay trỏ đi | class này hay hệ khác; độc lập hay kết hợp; dự án hay Horcrux |
| **Hướng thật** | hệ sắp đổi gì | **chắc chắn** sắp cần gì; *có thể* cần thì chưa |

**Kịch bản** viết lại để developer xác nhận: *ai làm gì → hệ phản ứng gì → thấy gì* · ca biên đã thống nhất · thứ cố ý
không làm · nghiệm thu bằng gì. Thứ developer tự nêu thì hỏi lại một lần để cân đắt–lợi, rồi theo developer.

## Khảo sát

Code cho biết cái gì chạy, không cho biết vì sao. Với **mỗi phát hiện ảnh hưởng quyết định đang bàn**: **thấy gì** (đường
dẫn, dòng) · **hiểu ý định là gì** — phát biểu lại, hỏi khớp thiết kế không · **developer biết chưa** — chủ ý hay đã trôi.
Không kể lại code. **Sắp thay hay dựa vào một thứ có sẵn thì soát nó có chạy thật không** — code gọi mà asset không vẽ thì
không lỗi nào báo.

## Thiết kế

**Bày phương án rồi chốt một:** mỗi phương án một dòng *là gì · được gì · mất gì*, chốt và nói vì sao thắng — tiêu chí là
hợp tám yêu cầu nhất, không phải dễ làm nhất. Quyết định thuộc developer thì chỉ thu hẹp; tên gợi ý chưa vào code, tài liệu
trước khi developer chốt. Đề xuất, tài liệu, Plan mở đầu bằng *Ngữ cảnh đã chốt* (tra cứu › Thiết kế).

**Săn module hoá (NT7)** trên mỗi phần logic sắp viết, sửa. **Việc lặp lại thì đề xuất công cụ** (lần thứ hai cùng chuỗi
thao tác, hoặc biết sẽ làm lại); mặc định ở Horcrux, dự án giữ lớp nối.

## Triển khai

Mỗi thay đổi truy về một dòng kịch bản; thay đổi không có dòng nào là phạm vi mới — dừng và hỏi. **Số config là nháp của
developer** tới khi developer nói chốt: đổi đơn vị, trục, công thức thì giữ hành vi thuật toán, không tự ánh xạ giá trị cũ
(tra cứu › Config nháp). Commit chỉ mang phần việc mình, theo pathspec; việc đã xác nhận xong thì đề xuất gộp
commit, cả dự án và submodule (tra cứu › Git).

## Nghiệm thu

**Kiểm vừa đủ:** developer còn tự chơi thử, QA còn kiểm logic, nên agent kiểm thứ hai bước đó không thấy hoặc thấy muộn.
Không chạy lại phép kiểm đã xanh khi phần đổi sau không chạm nó; không dựng phép kiểm cho thứ chơi thử thấy ngay.

**Ca dễ phủ hết, ca khó chọn có chủ đích.** Đường chính của mỗi dòng kịch bản là chỗ người chơi gặp nhiều nhất: phủ hết,
gom trong một phép kiểm dạng bảng cho rẻ. Lỗi thật hay nằm ở ca khó: trước khi viết phép kiểm, liệt kê chỗ hệ dễ sai
(tra cứu › Nghiệm thu › Ca khó); ca mà sai thì hỏng dữ liệu ghi ra, thuật toán lõi hay tiến độ người chơi phải có phép
kiểm, ca còn lại nêu ở *Chưa kiểm*. Trăm ca dễ xanh không thay được một ca khó.

| Tiêu chí | Bằng chứng | Ai chạy |
|---|---|---|
| thuật toán tất định, công thức, parser, serialize | phép kiểm chạy được, đi qua đúng cửa hệ dùng thật | agent |
| tên, tham chiếu, đồng bộ tài liệu | grep quét | agent |
| code C# đã sửa | `compile-check` | agent |
| hiệu năng | số trước–sau tại chỗ đo | agent |
| đúng–sai xác định được mà làm tay chậm, sót | vét cạn | agent, **tự đề xuất** |
| cảm giác chơi, nhịp, độ khó, hình ảnh | **chơi thử** | **developer** |
| kịch bản hành vi trên build | chơi qua kịch bản, cheat rút đường | developer, QA; agent khi máy thật nối được (`feel-tune`) |

- **Đối chiếu kịch bản:** mỗi dòng kịch bản đã chốt ứng với một bằng chứng hoặc một kịch bản chơi thử đã giao; dòng không
  có gì là chưa xong.
- **Soát phần thêm của diff** theo yêu cầu không phép kiểm nào khác bắt: NT3 nhịp và cấp phát · NT4, NT8 chiều phụ
  thuộc, từ vựng dự án · NT5 code tự tìm, nối (tra cứu › Nghiệm thu › Soát diff).
- **Đáp án độc lập với code đang kiểm:** giá trị mong đợi lấy từ kịch bản, tính tay hay một cách tính khác (vét cạn, bản
  cũ đã đúng); không gọi lại hàm đang kiểm, không chép công thức của nó — cùng một cách hiểu thì sai cùng nhau mà vẫn xanh.
- **Phép kiểm phải đỏ được** khi bỏ bước nó canh, và **tất định**: không dựa vào giờ thật, frame thật, random không seed,
  state sót từ lượt trước, thứ tự chạy; đỏ chập chờn là lỗi phải tìm, không chạy lại tới khi xanh. **Số đo nằm trên đúng
  vật được hỏi**, ở điều kiện nơi dùng thật.
- **Cảm giác — dừng và giao, không dựng proxy.** Báo *"cần chơi thử"* kèm kịch bản: *vào đâu* · *làm gì* (chuỗi ngắn nhất) ·
  *nhìn gì* · *khác trước ra sao* · *dấu hiệu hỏng*. Play qua công cụ chỉ cho thứ developer **không cảm được** (trace, số
  đo, trạng thái nội bộ).

## Bàn giao

Báo cáo theo NT11, thêm: thuật ngữ buộc dùng thì giải nghĩa lần đầu · gọi khái niệm **đúng tên trong code** · ví dụ kiểm
trên code trước khi đưa. Trước khi báo, đọc lại trạng thái git nếu đã có lượt chờ dài (tra cứu › Git). Kết bằng khối, bỏ
dòng trống:

```
Kịch bản        <dòng> → <bằng chứng | cần chơi thử: …>
Chưa kiểm       <ca khó không có bằng chứng> — vì <lý do>
Thao tác Editor <việc developer làm tay, kể cả bước công cụ bị từ chối>
Đề xuất         <module hoá, cải tiến Horcrux, công cụ, nâng bậc bài học> — vì <lý do>
Học             <nhiệm vụ> · <các vai trò chạm tới> · <điều đáng học> — task đưa asset, thiết kế của bộ phận khác vào dự án
Đã ghi          <file> · "<tiêu đề>" (mới | vấp n → n+1)
Về bạn          <nhận xét cho mục developer-only, nếu có>
Không ghi       <khi phiên không có gì đáng ghi>
Tiếp theo       <việc nên làm kế> · <agent tự làm | cần developer> · <điều kiện vào, thứ đang chờ ai> — hết việc thì ghi "không còn"
```

**Chưng cất là bắt buộc, không đợi nhắc:** tìm tư tưởng, bài học dùng chung từ thứ developer yêu cầu, sửa, đồng ý — tách
khỏi quyết định riêng, kèm vì sao — có thì ghi theo `lessons`. Tóm phiên để quét: `Agent/Tools~/context_audit.py digest`.

Dòng Học chỉ đề xuất, không đọc `GameKnowledge~`; đồng ý thì brief theo `role-learn` › tra cứu › Brief.

**Luật cứng — mọi bàn giao kết bằng đề xuất *Học cách triển khai*** (khác dòng Học), cả khi Không ghi: một câu hỏi
một chạm, mời tổng hợp, đúc rút kinh nghiệm triển khai, tri thức, quy trình của task — phiên này và các phiên nó mở —
vào Horcrux, lưu tool, script tái dùng được vào Horcrux. Đồng ý thì theo tra cứu › Học cách triển khai; lượt ấy không
đề xuất lại.

## Tra cứu — `workflow/reference.md`

| Chạm | Mục |
|---|---|
| commit, working tree có sửa dở, submodule, file nhiễu, worktree, file đổi giữa phiên, developer thao tác git song song | Git |
| phỏng vấn, đọc code, asset, cấu hình để đối chiếu | Đối chiếu |
| viết đề xuất, mở đầu tài liệu, Plan; đề xuất công cụ | Thiết kế |
| đổi đơn vị, trục, công thức của số trong asset, bảng cấu hình, remote config | Config nháp |
| soát diff, chọn ca khó, viết test, đo, hướng dẫn developer tự làm, Play qua công cụ, vét cạn, cheat để kiểm, test trên asset nội dung | Nghiệm thu |
| giao việc cho subagent, chạy Plan bằng subagent, soát chéo | Subagent |
| chia việc sang phiên mới, phiên đã dài, viết brief bàn giao phiên | Phiên mới |
| lượt Học cách triển khai: quét phiên, script tạm thành công cụ | Học cách triển khai |
| chạy script Python, lệnh shell bị harness từ chối | Công cụ |
