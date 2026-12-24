# docs — kinh nghiệm

### Tài liệu, bước kiểm tay kỳ vọng kết quả khác asset hiện tại
`2026-12` · vấp 1 · đã đo · đúng với hành vi phụ thuộc một khoá remote hay asset mà developer còn đổi
**Thấy:** tài liệu và bước cheat kỳ vọng nhánh dự phòng về nhóm A, asset đã đặt nhóm khác; không test nào đỏ. **Vì:** tài liệu chép giá trị lúc viết mà không gọi tên khoá; đổi khoá rồi grep tên khoá không ra tài liệu đó.
**Làm:** hành vi phụ thuộc config thì viết tên khoá kèm "hiện là X"; bước kiểm tay nói bước nào đổi khi khoá đổi; khảo sát hệ có config thì so tài liệu với asset hiện tại trước khi tin tài liệu.

### Dòng "thiếu thì hỏng ở đâu" tả triệu chứng theo mục đích của bước, code thật hỏng kiểu khác
`2026-12` · vấp 1 · suy luận · đúng với bước setup mà chỗ thiếu bị guard bỏ qua, bị caller bắt, hoặc đặt cờ trước chỗ ném
**Thấy:** soát cuối đọc code bác bốn dòng của một mục *Trước khi chạy* và một đường menu: "key trống → lặp lại mỗi lần mở app" trong khi entry bị bỏ lúc quét, giá trị null, mỗi lần dùng ném và caller bắt — không bao giờ hiện; "thiếu ref → kẹt" trong khi popup vẫn đóng sau timeout còn container giữ cờ bận cả phiên. **Vì:** triệu chứng suy từ việc bước đó để làm gì; đường thật đi qua `continue` của guard, field không serialize để null, `catch` của caller, cờ đặt trước chỗ ném.
**Làm:** mỗi dòng lần từ chỗ đọc thứ bị thiếu: ném ở đâu · ai bắt · trạng thái nào đã đặt và còn kẹt · người chơi thấy gì; nhãn menu chép từ `MenuItem`; không lần được thì ghi "chưa kiểm" (`workflow` › tra cứu › Kiểm trên dữ liệu thật: hướng dẫn developer tự làm cũng là output).

### Con trỏ gãy vì đích bị viết lại, được sửa bằng cách xoá con trỏ
`2026-12` · vấp 1 · đã đo · đúng với file trỏ vào mục của skill, rule, tài liệu mà phiên khác vừa viết lại
**Thấy:** `check_agent.py all` báo bốn con trỏ gãy sau khi skill đích được viết lại; ba con trỏ dời sang mục mới, một bị xoá vì câu không có nó vẫn đọc được. Developer: "thêm con trỏ dòng 47 sang Feedback". **Vì:** con trỏ là đường người đọc tới lý do và chi tiết ở nơi duy nhất định nghĩa nó; câu còn đọc được không chứng minh người đọc còn đủ thứ cần; nội dung của mục cũ thường chỉ dời mục, không mất.
**Làm:** con trỏ gãy thì lấy chữ của mục cũ (`git show <rev trước>:<file đích>`), grep trong file đích hiện tại, trỏ sang mục đang giữ nó; chỉ bỏ con trỏ khi nội dung đã rời mọi nơi, và nêu dòng đó trong báo cáo.

### Plan đưa nguyên văn chữ, code hay số đo không khớp với repo lúc làm
`2026-12` · vấp 3 · đã đo
**Thấy:** một Plan đưa nguyên văn hai gạch đầu dòng cho một `SKILL.md` còn 7 byte dưới trần; làm đúng như Plan thì `check_agent all` đỏ. Vấp 2: một Plan đưa nguyên văn hàm gọi một helper đo ảnh như thể nó luôn trả hộp; helper trả `None` khi không thấy vùng cần tìm, ca kiểm của chính Plan ném `TypeError`; cùng Plan ghi số ca đo hôm trước (13 ca, 34 ảnh, 200 hộp), hôm sau đếm lại ra 16, 72, 408 trên dữ liệu không đổi. Vấp 3: bản thiết kế ghi kết quả mong đợi của một phép dò là hai commit, do người viết tự lần; công cụ làm xong trả ba, và công cụ đúng: commit thứ ba chạm một file mà thẻ có trích. **Vì:** Plan viết khi chưa chạy thứ nó trích trên repo và dữ liệu thật; trần, nhánh trả về rỗng của hàm có sẵn, số đếm chỉ ràng buộc lúc làm.
**Làm:** Plan thêm chữ vào file `Agent/` thì ghi kích thước và chỗ còn trống của từng đích (`check_agent.py all --sizes`); đích hết chỗ thì nêu chữ đi đâu (file reference cho Sổ tay) hay cắt gì. Plan đưa code gọi hàm có sẵn thì đọc nhánh trả về rỗng của hàm ấy và chạy đoạn code một lần trên dữ liệu thật; số đo trong Plan kèm lệnh tái lập. Người làm theo Plan chạy ca kiểm và lệnh đếm của Plan trước khi dựa vào chúng; lệch thì tìm bên sai trước (công cụ hay Plan), sửa đúng bên đó, ghi vào báo cáo; không chỉnh công cụ cho ra số của Plan. Đề xuất nâng ③: "code, số trong Plan đã chạy trên dữ liệu thật lúc viết, kèm lệnh tái lập" vào `docs` › Plan.

### Tài liệu bền trích bằng chứng bằng tên job, số phiên, thư mục đo của một đợt việc
`2026-12` · vấp 1 · đã đo · đúng với ngưỡng, phép kiểm, quyết định ghi trong lúc một đợt việc dài còn chạy
**Thấy:** dọn repo sau một đợt dựng lại hệ: 18 dòng phép kiểm ghi nguồn bằng tên job và thư mục số đo của đợt, tài liệu công cụ viết "từ job X vòng 2", "ảnh 11 của job Y", tài liệu chính nói "phiên 7", "hệ cũ"; job, dự án thử và thư mục đo sắp xoá, con trỏ thành chữ không tra được. Giữa lượt dọn, regex từ cấm trên mọi file trong git còn 1577 chỗ trúng, phần lớn trong thư mục đo. **Vì:** bằng chứng trỏ vào dữ liệu sống ngắn hơn tài liệu trỏ nó; lúc viết thì tra được nên không ai thấy giá. **Làm:** số biện minh một ngưỡng ghi ngay cạnh ngưỡng (bao nhiêu ca, đọc ra bao nhiêu); nguồn trỏ tài liệu bền (skill, tài liệu tool), không trỏ job, phiên, thư mục đo; chữ của đợt việc vào danh sách từ cấm của repo, lệnh kiểm `Agent/` soát nó (`docs/Editor/RepoAudit.md`).

### Dàn ý chặng gõ lại xếp theo khái niệm, chạy thật tới chặng giữa thì quá chậm hoặc không thấy được điều chặng đó dạy
`2026-12` · vấp 1 · đã đo · đúng với tài liệu dựng lại một hệ đã có theo từng chặng chạy được
**Thấy:** dàn ý đã được duyệt để phần tối ưu ở cuối vì là "nâng cao"; chạy từng chặng thì bản chưa tối ưu tốn 75 ms một bước ở khoảng một nghìn vật, và kết quả đã hỏng từ vài trăm vật vì phần sửa nó nằm ở chặng sau. Phải đổi chỗ hai chặng sau khi đã viết. **Vì:** thứ tự lấy từ bản cuối, nơi mọi phần cùng có mặt; ở chặng giữa thì phần thiếu lộ ra.
**Làm:** trước khi trình dàn ý, dựng nhanh code từng chặng và chạy ở quy mô người đọc sẽ thử; chặng nào không chạy nổi hay không cho thấy điều nó dạy thì kéo phần gỡ nó lên trước. Số và ảnh trong tài liệu lấy từ chính các chặng đó, không lấy từ bản cuối.
