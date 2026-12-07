# Audio — CategoryJam

### Âm của vật cuối — vào đúng nhịp lắc, kéo dài phủ cả chuỗi kết
`2026-12` · gặp 1 · thêm mới · nguồn: developer nói
**Tình huống:** tile cuối lắc tada rồi bay vào box, box đóng nắp, vọt đi, popup thắng hiện. Bản đầu cố ý không âm, để ở "mở rộng sau"; ba tuần sau mới thêm. **Quyết định:** bộ phận Audio chọn `last_tile.ogg` (2.0 s); phát đúng lúc thân bắt đầu lắc (sau pha nhấc), huỷ chuyến bay trước mốc đó thì không phát; âm kéo qua chuyến bay và cú đóng nắp. **Vì:** phủ cả chuỗi kết. Tìm hiểu thêm (chưa xác nhận): vào đúng nhịp lắc thì âm và chuyển động cùng nói "ta-da"; một âm liền khép tada, chuyến bay, đóng nắp thành một khoảnh khắc thay vì nhiều tiếng rời; tắt tiếng vẫn còn chuyển động nên không mất thông tin. **Áp khi:** âm cho khoảnh khắc kết màn gồm nhiều pha trình diễn nối nhau.
**Liên quan:** `Anim` › Vật cuối của level được diễn riêng trước khi rời chỗ — nhấc, lắc "tada", lấy đà **Hiện thực:** `Assets/_CategoryJam/Scripts/Feel.md`
