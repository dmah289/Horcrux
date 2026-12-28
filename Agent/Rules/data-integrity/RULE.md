---
name: data-integrity
description: Dùng khi viết, sửa hay thiết kế hệ ghi dữ liệu sống lâu hơn một lời gọi — save, tracking gửi bên phân tích, kinh tế và giao dịch, hàng chờ gửi SDK hay server — bốn bảo đảm ACID, kịch bản bắt buộc, cách kiểm.
---

# data-integrity — dữ liệu ghi ra giữ đủ ACID

Chỗ đặt cửa ghi: `code-design` › Bất biến; đặt cọc, lệnh tới hệ ngoài: `code-design` › tra cứu › Thao tác có giá và lệnh hệ ngoài.

Dữ liệu ghi ra (save, event gửi bên phân tích, giao dịch tiền tệ, lệnh chờ SDK hay server) sống lâu hơn code sinh ra nó
và hỏng **im lặng**: sai chỉ lộ trên dashboard, trong save người chơi, sau phát hành. Hệ loại này giữ đủ bốn tính chất;
bỏ tính nào thì ghi tại chỗ kèm giá, và developer duyệt.

| Tính chất | Cần đạt | Hỏng thì |
|---|---|---|
| **Atomicity** — nguyên tử | thao tác ghi nhiều phần (trừ giá và cộng hàng · event và đủ tham số · cờ "đã làm" và bản ghi chờ gửi) xảy ra **trọn hoặc không gì cả**, kể cả khi ném giữa chừng hay app chết | event thiếu tham số · tiền trừ mà không có hàng · cờ bật mà event mất |
| **Consistency** — nhất quán | mọi bản ghi qua **một cửa ghi** kiểm hợp đồng (khoá bắt buộc, kiểu, giới hạn của hệ nhận, bất biến nghiệp vụ); sai thì **từ chối cả bản ghi** kèm `LogError`, không cắt cụt, không sửa hộ | hệ nhận cắt hay bỏ im lặng; dashboard có hàng mà sai nghĩa |
| **Isolation** — cô lập | bản ghi **chụp giá trị tại mốc xảy ra**; hai thao tác chồng nhau (`await`, callback SDK từ thread khác, listener ghi tiếp giữa lúc dispatch) không thấy trạng thái dở dang của nhau | event mang giá trị lúc gửi thay vì lúc xảy ra; hai lượt ghi đè nhau |
| **Durability** — bền | thứ đã báo "xong" cho người chơi hay hệ khác sống qua app chết; mỗi loại dữ liệu nói rõ **mất được bao nhiêu** và xuống đĩa ở mốc tương ứng | mất phần thưởng đã thấy; event "chỉ một lần" mất hẳn hoặc gửi hai lần |

## Cách đạt

- **Dựng ở nháp, chốt bằng một lệnh.** Bản ghi dựng trong vùng riêng, kiểm xong mới công bố bằng một phép gán hay một
  lệnh ghi; ném khi dựng thì bỏ nháp. Các phần cùng sống cùng chết đổi trong **cùng một đoạn đồng bộ** (không `await`
  giữa) và xuống đĩa trong **cùng một lượt ghi**.
- **Hợp đồng kiểm ở cửa ghi, một lần.** Giới hạn của hệ nhận (độ dài, số tham số, bộ ký tự) là một phần hợp đồng; luật
  biết được lúc authoring thì thêm test duyệt mọi loại bản ghi.
- **Nhãn theo kịch bản người đọc báo cáo tách.** Nhãn phân loại gửi bên phân tích (nơi nhận, nguồn, nhóm) đặt theo kịch
  bản trên báo cáo, không theo chỗ code chạy: một kịch bản một giá trị, khai một hằng mọi chỗ gửi dùng chung; đề xuất ghi
  bảng *kịch bản → `trường = giá trị`*, không viết tắt ghép hai trường.
- **Chụp, không tham chiếu.** Bản ghi là giá trị bất biến dựng lúc xảy ra, không giữ tham chiếu tới state sống để đọc
  lúc gửi. Callback từ thread khác về main thread trước khi chạm state; cửa ghi bị gọi giữa lúc dispatch thì xếp sau
  lượt đang chạy, không tái nhập.
- **Độ bền theo giá mất:** thứ mất được một chu kỳ autosave thì để autosave; thứ người chơi đã thấy hay đã trả, sự kiện chỉ xảy ra một lần thì xuống đĩa **ngay ở mốc cam kết**, không đợi rời phiên (`async-presentation` › tra cứu › Stack async). Ghi ngay đắt, chỉ dành cho loại hiếm.
- **Giao cho hệ ngoài thì chọn tường minh** *tối đa một lần* hay *ít nhất một lần*. Hệ nhận không xác nhận thì không có
  "đúng một lần": tài liệu hệ ghi lựa chọn và cửa sổ trùng hay mất còn lại.
- **Hàng chờ có trần và luật tràn gọi tên được** (bỏ mới, bỏ cũ, giữ loại bền); tràn thì log kèm số đếm.

## Kịch bản bắt buộc

Kịch bản đã chốt (NT1) và bảng case rà qua 8 tình huống dưới, **chỉ đưa vào những tình huống thật sự có trong kiến trúc của hệ** (hệ không có hàng chờ hay SDK ngoài thì bỏ qua nhóm đó, không viết dòng miễn trừ cho thành phần không tồn tại): chết giữa hai phần của một thao tác · chết giữa lúc giao và lúc xoá khỏi hàng chờ · ném khi dựng bản ghi · hai thao tác chồng nhau · bản ghi sai hợp đồng · hệ nhận chưa sẵn sàng, hay không bao giờ sẵn sàng · hàng chờ tràn · phiên sau gặp dữ liệu dở dang. Tình huống **có thật trong hệ** mà cố ý không bảo đảm mới ghi vào Không làm kèm giá.

## Kiểm

| Tính chất | Phép kiểm phải đỏ được |
|---|---|
| Atomicity | ném giữa lúc dựng → không bản ghi nào lộ ra, cờ đi kèm không đổi |
| Consistency | mỗi luật hợp đồng một case → bản ghi bị từ chối nguyên vẹn, có `LogError` |
| Isolation | đổi state sau mốc ghi, trước lúc gửi → bản ghi giữ giá trị lúc ghi |
| Durability | "phiên sau" dựng bằng cách nạp lại từ kho qua đúng đường boot, không `new` state trong test (`workflow` › tra cứu › Kiểm trên dữ liệu thật) |

## Tra cứu — `data-integrity/reference.md`

| Chạm | Mục |
|---|---|
| event gửi bên phân tích, user id, remote config chọn nhóm, mã giao dịch IAP | Tracking |
| đối chiếu spec tracking, event giao cho SDK, báo cáo QA về event | Spec tracking |
