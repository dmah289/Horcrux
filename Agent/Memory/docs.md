# docs — kinh nghiệm

### Tài liệu, bước kiểm tay kỳ vọng kết quả khác asset hiện tại
`2026-12` · vấp 1 · đã đo · đúng với hành vi phụ thuộc một khoá remote hay asset mà developer còn đổi
**Thấy:** tài liệu và bước cheat kỳ vọng nhánh dự phòng về nhóm A, asset đã đặt nhóm khác; không test nào đỏ. **Vì:** tài liệu chép giá trị lúc viết mà không gọi tên khoá; đổi khoá rồi grep tên khoá không ra tài liệu đó.
**Làm:** hành vi phụ thuộc config thì viết tên khoá kèm "hiện là X"; bước kiểm tay nói bước nào đổi khi khoá đổi; khảo sát hệ có config thì so tài liệu với asset hiện tại trước khi tin tài liệu.
