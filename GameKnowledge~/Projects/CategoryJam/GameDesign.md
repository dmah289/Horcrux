# GameDesign — CategoryJam

### Chữ luật trên màn giới thiệu vật cản sai với luật thật
`2026-12` · gặp 1 · thay đổi · nguồn: bộ phận xác nhận
**Tình huống:** demo popup Linked Tile (UI vẽ) ghi câu không đúng luật Linked. **Quyết định:** game design duyệt lại câu luật trước khi vào game; câu mới nói đúng cơ chế cặp: chạm một ô lấy cả hai. **Áp khi:** chữ nói luật chơi đi qua tay bộ phận khác (UI, demo, bản dịch).
**Trước → Sau:** "Contains 1 tile per tray" → "Tap one, take both. Linked tiles move as a pair!" **Vì sao đổi:** chữ demo sai luật; câu mới do game design duyệt.

### Mốc báo thắng — lúc không còn đường thua, không phải lúc trình diễn xong
`2026-12` · gặp 1 · thêm mới · nguồn: developer nói
**Tình huống:** từ lúc kệ cuối rỗng tới lúc popup thắng hiện, tile còn bay, box cuối còn đóng nắp rồi vọt. **Quyết định:** tín hiệu thắng (HUD rời màn) đi ngay lúc kệ cuối rỗng, không chờ màn thắng. **Vì:** vừa sớm nhất vừa chính xác nhất — từ mốc này không nhánh nào thua được nữa. Tìm hiểu thêm (chưa xác nhận): báo thắng ở mốc còn đường thua mà rồi thua thì người chơi mất tin vào tín hiệu ở mọi level sau. **Áp khi:** chọn mốc cho tín hiệu báo kết quả đến trước phần trình diễn kết quả.
**Hiện thực:** `Assets/_CategoryJam/Scripts/Layout.md`

### Vật cuối của level — vật về đích sau cùng, không phải vật người chơi chạm sau cùng
`2026-12` · gặp 1 · thêm mới · nguồn: developer nói
**Tình huống:** level kết được bằng nhiều đường vào box (tap từ kệ, cache lên box, giỏ PackBooster, nam châm, autoplay); tile tap cuối có thể vào cache, rồi tile khác mới vào box sau cùng. **Quyết định:** tile cuối là tile được giao ô box mà, không tính chính nó, không còn tile nào cần box; áp cho mọi đường vào box; mỗi level nhiều nhất một; golden tile không tính. **Vì:** tada luôn khớp với cú đóng nắp cuối và popup thắng, kể cả khi level kết bằng tile từ cache. Tín hiệu HUD rời màn theo luật khác (kệ rỗng): tile cuối bay thẳng từ kệ thì hai tín hiệu đi cùng lúc, đi từ cache thì HUD dạt trước, tada tới sau — developer: thứ tự đó ổn. Ba ca biên developer chơi thử và duyệt: cue thả của giỏ bật khoảng 0.6 s trước khi tile cuối rời giỏ · kệ rơi biến ngay nên tada diễn trên khoảng trống · golden tile trồi lên chạm tile đang nhấc. **Áp khi:** chọn vật mang trình diễn kết level trong game có nhiều đường đưa vật về đích.
**Liên quan:** `GameDesign` › Mốc báo thắng — lúc không còn đường thua, không phải lúc trình diễn xong · `Art2D` › Thắng đã chắc mà màn thắng chưa tới — HUD rời màn **Hiện thực:** `Assets/_CategoryJam/Scripts/Feel.md`

### Booster làm hộ người chơi phần việc tự động — vật đại diện chỉ lộ khi đang làm việc
`2026-11` · gặp 1 · thay đổi · nguồn: developer nói
**Tình huống:** booster cất tile khỏi thanh chờ vào một vật chứa; vật tự nhả tile khi có box nhận, người chơi không thao tác gì thêm. **Quyết định:** vật chỉ hiện khi tile vào hoặc ra; xong thì rời hẳn khỏi màn, không dấu hiệu đang giữ tile; nhả hết thì biến mất tại chỗ. **Vì:** nhả là việc của hệ thống; vật đứng mãi cạnh thanh khiến người chơi rối, tưởng phải theo dõi hay làm gì với nó. Booster hỗ trợ là để bớt việc phải nghĩ, nên thứ người chơi không cần quan tâm thì không bày ra. **Áp khi:** vật đại diện cho một cơ chế tự chạy, chiếm chỗ ở vùng thao tác chính. Demo của hoạ sĩ có thể để vật đứng suốt màn chỉ vì cách quay; hoạ sĩ đồng ý ẩn.
**Trước → Sau:** bình đứng yên cạnh phải thanh cache suốt màn → nắp sập, bình nhún một nhịp rồi trượt ra ngoài mép phải; trượt vào khi hút hay nhả. **Vì sao đổi:** bình che ô mới khi dùng booster thêm ô, và đứng đó làm người chơi rối dù việc nhả là tự động.
**Liên quan:** `GameDesign` › Chỗ đặt vật chứa tile lấy từ thanh chờ — bên nào của thanh · `Art2D` › Thắng đã chắc mà màn thắng chưa tới — HUD rời màn **Hiện thực:** `Assets/_CategoryJam/Scripts/Feel.md` §11 · `feel-tune` **Tham khảo:** Hungry Bees — HUD dạt khỏi màn khi đã chắc thắng: thứ người chơi không cần để ý nữa thì rời màn

### Chỗ đặt vật chứa tile lấy từ thanh chờ — bên nào của thanh
`2026-11` · gặp 1 · thêm mới · nguồn: developer nói
**Tình huống:** booster hút tile từ thanh chờ vào một vật đứng cạnh thanh. **Quyết định:** cạnh phải thanh, hơi cao hơn thanh, rộng khoảng 1.2 ô; tile bay về phía phải. **Vì:** người chơi đa số thuận tay phải, mắt quen nhìn phía đó; hút về bên trái thấy lệch và ít được để ý. **Áp khi:** chọn hướng cho vật bay ra, bay vào quanh vùng thao tác chính. Mép phải cũng là chỗ booster thêm ô mở ô mới: hai booster tranh một chỗ, nên vật chứa phải rời màn khi không làm việc.
**Liên quan:** `GameDesign` › Booster làm hộ người chơi phần việc tự động — vật đại diện chỉ lộ khi đang làm việc **Hiện thực:** `Assets/_CategoryJam/Scripts/Layout.md`
