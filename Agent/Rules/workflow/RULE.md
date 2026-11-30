---
name: workflow
description: Dùng cho mọi việc tạo, sửa: phỏng vấn tới khi chốt kịch bản, đối chiếu với developer, báo cáo, nghiệm thu, chưng cất bài học, công cụ, ngân sách ngữ cảnh, git.
---

# workflow — một việc, từ nhận việc tới báo cáo

Rule dưới `Agent/horcrux.md` (NT, tầng, ký hiệu định nghĩa ở đó).

Trình tự: **phỏng vấn tới khi chốt kịch bản** → **đối chiếu code với developer** → `reuse-gate` → làm theo kịch bản →
**nghiệm thu đúng loại** → **quét cuối việc** (`docs` › Agent).

## Phỏng vấn — hỏi tới khi chốt kịch bản

Đoán thừa là hàm không caller; đoán thiếu là chữ ký chặn hướng dùng thật. Hỏi đủ năm nhóm, mỗi vòng gom câu hỏi lại,
**nhiều vòng tới khi hết chỗ mơ hồ**; nhóm đã biết chắc thì nêu giả định để xác nhận.

| Nhóm | Với tài liệu | Với code hoặc plan |
|---|---|---|
| **Ai dùng** | ai đọc, để làm gì, biết sẵn tới đâu | ai gọi, ở đâu, có caller thật **ngay bây giờ** chưa |
| **Mục tiêu** | đọc xong làm được gì | hành vi hay cảm giác gì, nghiệm thu bằng gì |
| **Ngân sách** | sâu, dài bao nhiêu | nhịp (NT3), hot path, platform |
| **Ranh giới** | giải ở đây hay trỏ đi | class này hay hệ khác; độc lập hay kết hợp; dự án hay Horcrux |
| **Hướng thật** | hệ sắp đổi gì | **chắc chắn** sắp cần gì; *có thể* cần thì chưa |

**Chốt bằng kịch bản viết lại:** *ai làm gì → hệ phản ứng gì → thấy gì* · ca biên đã thống nhất · thứ cố ý không làm ·
nghiệm thu bằng gì. Developer xác nhận mới làm.

- **Hai câu trả lời chọi nhau** thì hỏi lại đúng chỗ va kèm một ví dụ số, không tự chọn câu thắng.
- **Khó đảo ngược** (luôn hỏi): ghi đè hay xoá dữ liệu đã author (level, save, asset) · migration schema, wire format · thứ
  ngoài version control.
- **Hướng developer chưa nghĩ tới** thì nêu một dòng kèm giá, không tự đưa vào output. Thứ developer tự nêu thì hỏi lại một
  lần để cân đắt–lợi, rồi theo developer.
- **Đổi vai của một khái niệm là đổi mô hình:** soát mọi thứ sinh ra từ vai cũ rồi đề xuất trên mô hình mới; đổi tên mà giữ
  cơ chế cũ là chưa đổi.

## Đối chiếu với developer

Code cho biết cái gì chạy, không cho biết vì sao. Với **mỗi phát hiện ảnh hưởng quyết định đang bàn**: **thấy gì** (đường
dẫn, dòng) · **hiểu ý định là gì** — phát biểu lại, hỏi khớp thiết kế không · **developer biết chưa** — chủ ý hay đã trôi.
Không kể lại code.

- **Sắp thay hay dựa vào một thứ có sẵn thì soát nó có chạy thật không** — code gọi mà asset không vẽ thì không lỗi nào báo.
- **Giá trị sống ngoài repo** (remote config, server): bản đang chạy là bản ngoài; nêu cả hai bản, sửa số trong repo chưa
  phải sửa hành vi.
- **File đổi giữa phiên mà mình không chạm** thì đọc `git log -- <file>`, `git status` trước khi gán nguyên nhân: developer
  và session khác sửa song song, bản họ đã commit thắng bản mình.

## Báo cáo và trình bày

Viết theo NT12, thêm: thuật ngữ buộc dùng thì giải nghĩa lần đầu · gọi khái niệm **đúng tên trong code** · ví dụ kiểm trên
code trước khi đưa · **việc developer làm tay trong Editor gom một mục cuối** (kể cả bước công cụ bị từ chối).

**Bày phương án rồi chốt một:** mỗi phương án một dòng *là gì · được gì · mất gì*, rồi chốt và nói vì sao thắng — tiêu chí
là hợp tám yêu cầu nhất, không phải dễ làm nhất. Quyết định thuộc developer (NT1) thì chỉ thu hẹp; tên gợi ý chưa áp vào
code hay tài liệu trước khi developer chốt.

**Ngữ cảnh đã chốt** — tài liệu nêu ở mở đầu, đề xuất nêu trước khi viết Plan: người dùng · mục tiêu · ranh giới · chỗ đặt
· **thứ cố ý KHÔNG làm, kèm lý do** · **quyết định trái trực giác** · **"Mở rộng sau"** — hướng đã tính chưa làm, mỗi dòng
một hướng, kèm bản tạm và Plan nếu có.

## Nghiệm thu — phép kiểm theo loại tiêu chí

**Công sức đắt nhất là của developer. Kiểm vừa đủ:** developer còn tự chơi thử, QA còn kiểm logic, nên agent kiểm thứ hai
bước đó không thấy hoặc thấy muộn — biên dịch, test tự động bị chạm, số đo được hỏi, dữ liệu ghi ra. Không chạy lại phép
kiểm đã xanh khi phần đổi sau đó không chạm nó; không dựng phép kiểm cho thứ chơi thử thấy ngay.

| Tiêu chí | Bằng chứng | Ai chạy |
|---|---|---|
| thuật toán tất định, công thức, parser, serialize | phép kiểm chạy được, đi qua đúng cửa hệ dùng thật | agent |
| tên, tham chiếu, đồng bộ tài liệu | grep quét | agent |
| hiệu năng | số trước–sau tại chỗ đo | agent |
| đúng–sai xác định được mà làm tay chậm, sót | vét cạn | agent, **tự đề xuất** |
| cảm giác chơi, nhịp, độ khó, hình ảnh | **chơi thử** | **developer** |
| kịch bản hành vi trên build | chơi qua kịch bản, cheat rút đường | developer, QA; agent khi máy thật nối được (`feel-tune`) |

- **Phép kiểm phải đỏ được:** mỗi bước của thuật toán có ít nhất một case đỏ khi bỏ bước đó, chạy đối chứng một lần; case
  đỏ oan dạy người đọc bỏ qua màu đỏ. Lỗi chập chờn thì đối chứng với bản chưa sửa trên cùng máy, nhiều lượt, báo tỉ lệ hỏng.
- **Số đo nằm trên đúng vật được hỏi**, ở đúng điều kiện nơi dùng thật; mắt developer trái số đo thì nghi chỗ đo trước.
- **Cảm giác — dừng và giao, không dựng proxy.** Báo *"cần chơi thử"* kèm kịch bản: *vào đâu* · *làm gì* (chuỗi ngắn nhất) ·
  *nhìn gì* · *khác trước ra sao* · *dấu hiệu hỏng*. Play qua công cụ chỉ cho thứ developer **không cảm được** (trace, số
  đo, trạng thái nội bộ).
- **Hướng dẫn developer tự làm cũng là output phải nghiệm thu:** mỗi giá trị, thứ tự, tên ô đã dựng thử trên engine.
- **Vét cạn** khi có đáp án xác định được và một dấu hiệu: *sức* (không gian đầu vào lớn) · *thiên kiến* (ca biên khó nghĩ
  hết) · *tầm nhìn* (chứng minh **vắng mặt**) · *nhất quán chéo* (nhiều bản buộc khớp). Sai ở đó hỏng dữ liệu ghi ra hay
  thuật toán lõi thì làm luôn; còn lại đề xuất một dòng. **Đổi mô hình của hệ thì chạy lại mọi dòng kịch bản đã chốt** trên
  dữ liệu asset thật.
- **Cheat mở đường tới kịch bản, không mở nắp kỹ thuật** (tra cứu › Cheat); agent dùng cheat khi nó **không đổi chính thứ
  đang kiểm**, báo cáo nêu cheat nào và vì sao.

## Công cụ và ngân sách ngữ cảnh

**Việc lặp lại thì đề xuất công cụ ngay lượt đó** (lần thứ hai làm cùng chuỗi thao tác, hoặc biết sẽ làm lại): một dòng
*việc gì · lặp mấy lần · công cụ trông thế nào · chỗ đặt · công viết · tiết kiệm mỗi lần*. Mặc định đặt ở Horcrux (tool
Editor, script `Tools~`); dự án giữ lớp nối. Developer đồng ý thì viết công cụ, tài liệu tool, cập nhật skill hoặc mở skill
mới kèm hàng trong bảng chỉ dẫn.

**Ngân sách ngữ cảnh** (thêm vào `horcrux.md` › Nạp ngữ cảnh): một phiên một việc; việc mới không cần ngữ cảnh đang có thì
đề xuất phiên mới · file lớn không phải luật thì grep rồi đọc đoạn · kết quả tool đọc bản tóm tắt, không đổ log, JSON, diff
thô; ảnh thu nhỏ, cắt đúng vùng · một lần đo là một lệnh chạy cả kịch bản; đi từng bước qua MCP chỉ khi còn dò mình cần nhìn
gì · lệnh dài hơn một phút chạy nền · không chạy song song hai lệnh cùng chiếm Editor.

**Chưng cất cuối việc là bắt buộc, không đợi nhắc:** tìm tư tưởng, bài học dùng chung từ thứ developer yêu cầu, sửa, đồng
ý — tách khỏi quyết định riêng, kèm vì sao, phép kiểm *đúng cho ít nhất hai loại game khác nhau không?* — rồi ghi theo
`docs` › Agent. Bài học ghi ngay lúc vấp, không đợi cuối. Tóm phiên để quét: `Agent/Tools~/context_audit.py digest`.

## Git

Commit chỉ mang phần của việc mình (pathspec), không đụng thứ developer đã stage, không `stash` khi còn đường khác · commit
trong Horcrux thì commit luôn con trỏ submodule ở dự án · sau một lượt chờ dài, đọc lại trạng thái trước bước ghi ra ngoài
(push, commit) · việc nhiều bước chia commit theo nhóm bước, theo thứ tự phụ thuộc, mỗi commit compile sạch.

## Tra cứu — `workflow/reference.md`

| Chạm | Mục |
|---|---|
| commit khi working tree có sửa dở, submodule, file nhiễu, worktree, developer thao tác git song song | Git |
| phỏng vấn, đọc code, asset, cấu hình để đối chiếu | Đối chiếu |
| viết test, đo, Play qua công cụ, vét cạn, test trên asset nội dung | Nghiệm thu |
| viết cheat, lệnh debug, panel cho QA | Cheat |
| giao việc cho subagent, chạy Plan bằng subagent, soát chéo | Subagent |
| chạy script Python, lệnh shell bị harness từ chối | Công cụ |
