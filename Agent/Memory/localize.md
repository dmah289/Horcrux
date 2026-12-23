# localize — kinh nghiệm

### Soát ảnh chụp ghi "vừa khung, khoảng 75–80%", đo ra 61%
`2026-12` · vấp 1 · đã đo · đúng với chữ autosize: khung hẹp thì chữ tự nhỏ đi, không tràn
**Thấy:** người dịch xem ảnh từng màn cạnh bản gốc, ước một nhãn nút còn 75–80% cỡ câu gốc; đo trong khung prefab ra 61%. Cùng đợt, một câu sửa cho rõ nghĩa qua được kiểm mù, hiện đẹp ở popup cho xuống dòng, nhưng còn 70% ở màn khác dùng chung key mà khung chỉ một dòng. **Vì:** autosize giấu lỗi: không chữ nào bị cắt nên mắt chỉ thấy "vừa"; chữ của font dự phòng có bề rộng khác font gốc nên khó ước; một key nằm ở nhiều khung.
**Làm:** sau mỗi lần đổi chữ, chạy `LabelFitAudit` (`docs/Editor/LocalizationAudit.md`): nó đo mọi khung mà key xuất hiện, ở mọi ngôn ngữ; ảnh chụp để bắt chữ bị cắt, đè, xuống dòng xấu, không để ước cỡ.

### Nới khung chữ hay tăng cỡ tối đa xong, mức chặn theo phần trăm bắt nhầm chuỗi trước đây chỉ bị cảnh báo
`2026-12` · vấp 1 · đã đo · đúng với ngưỡng cỡ chữ ghi theo phần trăm của cỡ tối đa trên nhãn autosize
**Thấy:** khung nhãn rộng ra, cỡ tối đa tăng 9%; test mẫu "3 dòng chỉ bị cảnh báo" đỏ, thử mẫu khác thì mọi chuỗi 3 dòng đều còn đúng 68% nên rơi dưới mức chặn 70%, dù cỡ chữ thật không nhỏ hơn mức cũ. **Vì:** chuỗi nhiều dòng thì chiều cao khung quyết định cỡ, không phải độ dài chữ; phần trăm tính trên cỡ tối đa mới nên cùng một cỡ thật ra số nhỏ hơn.
**Làm:** đổi khung hay cỡ tối đa thì so cỡ thật ở mỗi ngưỡng trước–sau rồi đưa developer chọn ngưỡng, không đi tìm chuỗi mẫu khác cho test xanh. Cùng lượt đo lại các bản dịch từng bị ngắt từ, rút ngắn, ghi ngoại lệ vì khung cũ. Một key hiện ở nhiều khung thì khung không được nới là giới hạn.
