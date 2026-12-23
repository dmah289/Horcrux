# localize — kinh nghiệm

### Soát ảnh chụp ghi "vừa khung, khoảng 75–80%", đo ra 61%
`2026-12` · vấp 1 · đã đo · đúng với chữ autosize: khung hẹp thì chữ tự nhỏ đi, không tràn
**Thấy:** người dịch xem ảnh từng màn cạnh bản gốc, ước một nhãn nút còn 75–80% cỡ câu gốc; đo trong khung prefab ra 61%. Cùng đợt, một câu sửa cho rõ nghĩa qua được kiểm mù, hiện đẹp ở popup cho xuống dòng, nhưng còn 70% ở màn khác dùng chung key mà khung chỉ một dòng. **Vì:** autosize giấu lỗi: không chữ nào bị cắt nên mắt chỉ thấy "vừa"; chữ của font dự phòng có bề rộng khác font gốc nên khó ước; một key nằm ở nhiều khung.
**Làm:** sau mỗi lần đổi chữ, chạy `LabelFitAudit` (`docs/Editor/LocalizationAudit.md`): nó đo mọi khung mà key xuất hiện, ở mọi ngôn ngữ; ảnh chụp để bắt chữ bị cắt, đè, xuống dòng xấu, không để ước cỡ.
