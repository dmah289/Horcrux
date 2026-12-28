# docs — kinh nghiệm

### Tài liệu, bước kiểm tay kỳ vọng kết quả khác asset hiện tại
`2026-12` · vấp 1 · đã đo · đúng với hành vi phụ thuộc khoá config/asset developer còn đổi
**Thấy:** tài liệu và kịch bản kiểm tay ghi cứng kết quả của cấu hình cũ mà không nêu tên khoá nên asset đổi không ai biết sửa tài liệu. **Vì:** chép giá trị tại thời điểm viết thay vì gọi tên khoá nguồn.
**Làm:** ghi rõ tên khoá kèm `"hiện là X"` và luôn đối chiếu tài liệu với asset hiện tại trước khi tin.

### Dòng "thiếu thì hỏng ở đâu" tả triệu chứng theo mục đích của bước, code thật hỏng kiểu khác
`2026-12` · vấp 1 · suy luận · đúng với chỗ thiếu bị guard bỏ qua, caller bắt ngoại lệ hoặc kẹt cờ bận
**Thấy:** mục *Trước khi chạy* đoán triệu chứng theo vai trò của ô, trái hẳn hành vi thật khi thiếu ref/key. **Vì:** suy luận từ mục đích bước setup thay vì lần theo đường chạy qua guard, `catch` và cờ trạng thái.
**Làm:** lần trực tiếp trong code từ chỗ đọc giá trị thiếu (ném ở đâu, ai bắt, cờ nào kẹt) và chép nhãn từ `MenuItem` (`workflow` › tra cứu › Kiểm trên dữ liệu thật).

### Con trỏ gãy vì đích bị viết lại, được sửa bằng cách xoá con trỏ
`2026-12` · vấp 1 · đã đo · đúng với file trỏ vào mục vừa được đổi tên/tái cấu trúc
**Thấy:** khi `check_agent.py` báo con trỏ gãy, con trỏ bị xoá luôn vì câu văn bỏ nó đi vẫn đọc trôi. **Vì:** quên mất con trỏ là cầu duy nhất dẫn sang nơi định nghĩa chi tiết, còn nội dung chỉ dời sang mục khác.
**Làm:** xem nội dung mục cũ qua `git show <rev>:<file>`, grep tìm mục mới đang giữ nó để cập nhật con trỏ; chỉ xoá khi nội dung đã bỏ hẳn và báo rõ dòng đó.

### Tài liệu bền trích bằng chứng bằng tên job, số phiên, thư mục đo của một đợt việc
`2026-12` · vấp 1 · đã đo · đúng với ngưỡng/quyết định ghi lúc đợt việc tạm đang chạy
**Thấy:** tài liệu chính và phép kiểm trích dẫn tên job, số phiên, thư mục đo tạm sắp xoá làm hàng loạt tham chiếu thành chữ chết. **Vì:** trỏ bằng chứng vào dữ liệu ngắn hạn thay vì tài liệu bền.
**Làm:** ghi thẳng số ca và số đo ngay cạnh ngưỡng, chỉ trỏ nguồn về tài liệu bền (`docs/Editor/RepoAudit.md` soát từ cấm của đợt việc).

### Số trong lời commit, báo cáo lệch số đếm lại từ git, mà commit khác đã nằm trên nên không sửa lời được
`2026-12` · vấp 1 · đã đo · đúng với việc sửa nhiều vòng một bộ dữ liệu trước khi commit
**Thấy:** con số trong commit message lệch hẳn số đếm thực tế từ diff của commit đó. **Vì:** chép lại thống kê từ vòng duyệt trước mà không đếm lại sau các lượt sửa cuối.
**Làm:** luôn chạy lệnh đếm/diff ngay sát trước lúc commit (`run_diff.py records` — `docs/Editor/RunDiff.md`); đã có commit đè lên thì đính chính ở tài liệu kết quả, không viết lại lịch sử.

### Ví dụ trong tài liệu công cụ ra số khác khi gõ đúng lệnh tài liệu nêu
`2026-12` · vấp 1 · đã đo · đúng với công cụ có cả đường gọi lẻ lẫn đường qua pipeline tiền xử lý
**Thấy:** chạy nguyên văn lệnh ví dụ trong tài liệu công cụ trên đúng vật mẫu lại ra kết quả khác số ghi trong tài liệu. **Vì:** số trong tài liệu lấy từ đường pipeline đã lọc tiền xử lý, khác đường gọi CLI trực tiếp.
**Làm:** chạy thật từng lệnh ví dụ ngay trước khi commit; nếu hai đường khác nhau thì ghi rõ kết quả thuộc đường nào và bước chuẩn bị cần có.

### Dàn ý chặng gõ lại xếp theo khái niệm, chạy thật tới chặng giữa thì quá chậm hoặc không thấy được điều chặng đó dạy
`2026-12` · vấp 1 · đã đo · đúng với tài liệu gõ lại hệ đã có theo từng chặng chạy được
**Thấy:** xếp phần tối ưu/sửa lỗi xuống chặng cuối làm chặng giữa chạy mất 75 ms/bước hoặc sai kết quả ngay ở quy mô thử nghiệm. **Vì:** chia chặng trên giấy theo bản cuối đã hoàn chỉnh nên không thấy điểm gãy khi thiếu mảnh sau.
**Làm:** dựng và chạy thử từng chặng ở đúng quy mô người đọc sẽ thử trước khi chốt dàn ý, lấy số đo và ảnh từ chính từng chặng đó.
