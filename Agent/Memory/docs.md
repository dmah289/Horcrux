# docs — kinh nghiệm

### Tài liệu, bước kiểm tay kỳ vọng kết quả khác asset hiện tại
`2026-12` · vấp 1 · đã đo · đúng với hành vi phụ thuộc một khoá remote hay asset mà developer còn đổi
**Thấy:** tài liệu và bước cheat kỳ vọng nhánh dự phòng về nhóm A, asset đã đặt nhóm khác; không test nào đỏ. **Vì:** tài liệu chép giá trị lúc viết mà không gọi tên khoá; đổi khoá rồi grep tên khoá không ra tài liệu đó.
**Làm:** hành vi phụ thuộc config thì viết tên khoá kèm "hiện là X"; bước kiểm tay nói bước nào đổi khi khoá đổi; khảo sát hệ có config thì so tài liệu với asset hiện tại trước khi tin tài liệu.

### Dòng "thiếu thì hỏng ở đâu" tả triệu chứng theo mục đích của bước, code thật hỏng kiểu khác
`2026-12` · vấp 1 · suy luận · đúng với bước setup mà chỗ thiếu bị guard bỏ qua, bị caller bắt, hoặc đặt cờ trước chỗ ném
**Thấy:** soát cuối đọc code bác bốn dòng của một mục *Trước khi chạy* và một đường menu: "key trống → lặp lại mỗi lần mở app" trong khi entry bị bỏ lúc quét, giá trị null, mỗi lần dùng ném và caller bắt — không bao giờ hiện; "thiếu ref → kẹt" trong khi popup vẫn đóng sau timeout còn container giữ cờ bận cả phiên. **Vì:** triệu chứng suy từ việc bước đó để làm gì; đường thật đi qua `continue` của guard, field không serialize để null, `catch` của caller, cờ đặt trước chỗ ném.
**Làm:** mỗi dòng lần từ chỗ đọc thứ bị thiếu: ném ở đâu · ai bắt · trạng thái nào đã đặt và còn kẹt · người chơi thấy gì; nhãn menu chép từ `MenuItem`; không lần được thì ghi "chưa kiểm" (`workflow` › tra cứu › Nghiệm thu: hướng dẫn developer tự làm cũng là output).

### Con trỏ gãy vì đích bị viết lại, được sửa bằng cách xoá con trỏ
`2026-12` · vấp 1 · đã đo · đúng với file trỏ vào mục của skill, rule, tài liệu mà phiên khác vừa viết lại
**Thấy:** `check_agent.py all` báo bốn con trỏ gãy sau khi skill đích được viết lại; ba con trỏ dời sang mục mới, một bị xoá vì câu không có nó vẫn đọc được. Developer: "thêm con trỏ dòng 47 sang Feedback". **Vì:** con trỏ là đường người đọc tới lý do và chi tiết ở nơi duy nhất định nghĩa nó; câu còn đọc được không chứng minh người đọc còn đủ thứ cần; nội dung của mục cũ thường chỉ dời mục, không mất.
**Làm:** con trỏ gãy thì lấy chữ của mục cũ (`git show <rev trước>:<file đích>`), grep trong file đích hiện tại, trỏ sang mục đang giữ nó; chỉ bỏ con trỏ khi nội dung đã rời mọi nơi, và nêu dòng đó trong báo cáo.

### Plan trích sẵn đoạn thêm vào file `Agent/` đã sát trần
`2026-11` · vấp 1 · đã đo
**Thấy:** một Plan đưa nguyên văn hai gạch đầu dòng cho một `SKILL.md` còn 7 byte dưới trần; làm đúng như Plan thì `check_agent all` đỏ. **Vì:** Plan viết khi chưa có kích thước từng file; trần chỉ ràng buộc lúc làm, không lúc lập kế hoạch.
**Làm:** Plan thêm chữ vào file `Agent/` thì ghi kích thước và chỗ còn trống của từng đích (lấy từ `check_agent.py all --sizes`); đích hết chỗ thì nêu chữ đi đâu (file reference cho Sổ tay) hay cắt gì.
