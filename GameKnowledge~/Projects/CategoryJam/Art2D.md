# Art2D — CategoryJam

### Hai màn giới thiệu cùng chen vào đầu một level — vật cản mới và công cụ mới
`2026-12` · gặp 1 · thêm mới · nguồn: developer nói
**Tình huống:** level vừa mở có cả blocker chưa giới thiệu lẫn booster vừa mở khoá; mỗi thứ có popup riêng. **Quyết định:** popup blocker trước, đóng xong mới tới popup booster; một level giới thiệu tối đa một blocker. **Vì:** blocker nằm trên bàn ngay khi vào — người chơi phải hiểu bàn đang khó ở đâu trước khi được trao công cụ để gỡ. **Áp khi:** hai màn giới thiệu (thứ cản người chơi, thứ giúp người chơi) cùng tới một lúc.
**Hiện thực:** `Assets/_CategoryJam/Bridge/BlockerIntro.md`

### Màn giới thiệu chỉ để xem, không có bước tiếp theo — cách đóng
`2026-12` · gặp 1 · thêm mới · nguồn: developer nói
**Tình huống:** popup giới thiệu blocker không có lựa chọn, sau nó là chơi tiếp. **Quyết định:** chạm bất kỳ đâu thì đóng (chữ TAP TO CONTINUE); bàn tối phía sau chặn chạm vào tile; nút back không đóng; chỉ cú chạm mới tính là đã xem, rời level trước đó thì lần gặp sau hiện lại. **Vì:** màn chỉ để xem, chạm đâu cũng được cho nhanh nhịp; back không tính là đã xem. Popup mở khoá booster thì ngược lại, chỉ nút "Show me!" đóng, vì sau nó còn icon bay về nút và tut dùng thử. **Áp khi:** popup báo tin không có việc tiếp theo; có việc tiếp theo thì dùng nút rõ ràng.
**Liên quan:** `Art2D` › Nền sau popup giữa màn chơi — mờ, không đen kịt **Hiện thực:** `Assets/_CategoryJam/Bridge/BlockerIntro.md`

### Câu mô tả luật trên popup giới thiệu — giọng câu và ai chốt nội dung
`2026-12` · gặp 1 · thêm mới · nguồn: bộ phận xác nhận
**Tình huống:** popup giới thiệu vật cản có một câu nói luật. **Quyết định:** UI giữ giọng câu — mệnh lệnh ngắn, nói việc người chơi làm và hệ quả ("Push a neighboring tile up to reveal it!"); nội dung luật do game design chốt, chữ trên demo chỉ là nháp. **Ràng buộc từ:** `GameDesign` › Chữ luật trên màn giới thiệu vật cản sai với luật thật **Áp khi:** chép chữ luật từ demo vào game.

### Màn giới thiệu một thứ mới trên bàn chơi — bố cục và họ popup
`2026-12` · gặp 1 · thêm mới · nguồn: bộ phận xác nhận
**Tình huống:** popup toàn màn lần đầu gặp blocker. **Quyết định (UI tự chọn cho game này):** tên vật cản chữ vàng–cam (style Text Title-Yellow-Orange) + "Unlocked!" · icon vẽ y hình trên bàn, giữa vầng sáng · một câu mô tả · TAP TO CONTINUE · không nút. Cùng họ với popup mở khoá booster. **Vì:** icon giống trên bàn để người chơi nhận ra ngay khi vào chơi và để nhất quán; chung họ với booster vì cả hai là thứ mới xuất hiện dần khi level càng cao; bỏ nút vì sau popup không có tương tác nào. **Áp khi:** giới thiệu một loại nội dung sẽ còn ra thêm theo tiến độ.
**Liên quan:** `VFX` › Hiệu ứng màn giới thiệu nhẹ hơn hiệu ứng nhận công cụ **Hiện thực:** `ui-reskin` › Tổ chức prefab · `demo-compare` · `Assets/_CategoryJam/Bridge/BlockerIntro.md`

### Nền sau popup giữa màn chơi — mờ, không đen kịt
`2026-12` · gặp 1 · thêm mới · nguồn: bộ phận xác nhận
**Tình huống:** popup phủ lên bàn chơi đã dựng. **Quyết định:** bàn tối nhưng vẫn thấy hình, không phủ đen kịt. **Vì:** UI: hé lộ một chút thử thách sắp tới cho người chơi. Tìm hiểu thêm (chưa xác nhận): đen kịt làm mất ngữ cảnh — popup thành màn khác chứ không phải lớp trên trận đang chơi; vầng sáng và chữ vàng sáng trên nền đen tuyệt đối gây tương phản gắt, lóa, nhoè quanh vùng sáng, mỏi mắt; lớp phủ không còn chiều sâu vì không gì tối hơn đen. **Áp khi:** popup chen giữa lúc chơi. Popup bắt quyết định chi tiêu thì ngược lại: `Art2D` › Popup mời hồi sinh phủ dim gần đen — xem bàn bằng giữ, chữ hướng dẫn ở khoảng dim trống dưới panel.
**Liên quan:** `VFX` › Vầng sáng giới thiệu vật cản khác màu VFX phần thưởng

### Vật cản mới được trình bày như phần thưởng
`2026-12` · gặp 1 · thêm mới · nguồn: bộ phận xác nhận
**Tình huống:** lần đầu người chơi gặp một loại blocker. **Quyết định:** gọi là "Unlocked!", tiêu đề vàng như lúc mở khoá booster; vầng sáng giữ hình tia nhưng đổi màu cam. **Vì:** với dòng jam, giải đố, gặp loại vật cản mới là được "thưởng" một thứ khó hơn để giải; gỡ rối được thì thoả mãn, tạo dopamine. Người chơi dòng này tìm khó khăn có thể gỡ được, không né nó. **Áp khi:** báo một luật, vật cản mới tăng độ khó cho tập người chơi thích giải đố.
**Liên quan:** `Art2D` › Chữ tên thứ mới trên popup giới thiệu — vật cản và công cụ phối khác nhau · `VFX` › Vầng sáng giới thiệu vật cản khác màu VFX phần thưởng

### Chữ tên thứ mới trên popup giới thiệu — vật cản và công cụ phối khác nhau
`2026-12` · gặp 1 · thêm mới · nguồn: developer nói
**Tình huống:** hai popup cùng họ (giới thiệu blocker, mở khoá booster) đều có tên thứ mới ở đầu. **Quyết định:** lõi chữ tên đều vàng; blocker viền cam `#E67505` (style Text Title-Yellow-Orange), không bóng đổ; booster viền đôi navy–xanh cùng bóng đổ navy (Text Title-Yellow-Blue). "Unlocked!" chữ trắng viền đen mảnh, không màu. **Vì:** vàng là màu phần thưởng; hai loại phối viền khác nhau để người chơi không thấy nhàm; tên vàng, "Unlocked!" trắng để mắt đọc tên trước; icon booster 37–63% xanh, khớp màu chính của game, nên viền xanh như món đồ thuộc bộ công cụ; icon blocker gần như không màu, viền cam cùng họ ấm với vầng sáng cam; nền phủ navy làm viền navy chìm, viền cam vẫn tách chữ khỏi nền (tương phản 6.2:1). **Ràng buộc từ:** `VFX` › Vầng sáng giới thiệu vật cản khác màu VFX phần thưởng **Áp khi:** đặt chữ tiêu đề cho các họ nội dung mới khác nhau trong cùng khuôn popup.
**Hiện thực:** `ui-reskin` › Chữ art

### Chọn font cho cả game dòng jam
`2026-12` · gặp 1 · thêm mới · nguồn: developer nói
**Tình huống:** một font display dùng cho mọi chữ của game. **Quyết định:** FC Lilita One — nét rất dày, bo tròn; bản FC đủ dấu tiếng Việt. **Vì:** hỗ trợ tiếng Việt, về sau dễ localize; game jam hay dùng kiểu chữ này; nét đủ dày thì thêm viền 8–10% cỡ chữ mà không bít lỗ chữ; nét dày đọc được ở cỡ nhỏ trên điện thoại; dáng tròn thân thiện, hợp tile bo góc. **Áp khi:** chọn font cho game casual cần nhiều ngôn ngữ, chữ hay mang viền.
**Liên quan:** `Art2D` › Chữ tên thứ mới trên popup giới thiệu — vật cản và công cụ phối khác nhau **Hiện thực:** `ui-reskin` › Chữ art

### Thắng đã chắc mà màn thắng chưa tới — HUD rời màn
`2026-12` · gặp 1 · thêm mới · nguồn: developer nói
**Tình huống:** kệ cuối rỗng: không còn đường thua, nhưng tile còn bay, box cuối chưa vọt, popup thắng chưa hiện. **Quyết định:** mọi cụm HUD (Lv, ô đếm, coin, hàng booster, Pause) dạt ra mép gần nhất, cùng khuất một lúc; coin cũng đi vì popup thắng có thanh coin riêng. Không rung, không VFX; nếu thêm thì chỉ âm thanh, bản này chưa thêm. Vào level kế, HUD hiện ngay tại chỗ, không trượt vào. **Vì:** báo cho người chơi biết sắp thắng mà không bắt chờ lâu mới thấy màn thắng; rung, VFX thêm vào chỉ làm rối. Cảm xúc nhắm tới: tới tile cuối người chơi đã đoán "chắc thắng rồi nhỉ"; tile cuối tada, HUD dạt đi, đoán thành chắc — "oh yeah" — phần còn lại chỉ là đợi phần thưởng. Soát code: hai tín hiệu đều chỉ đi sau mốc không còn đường thua, nhưng theo hai luật — HUD theo kệ rỗng, tada theo tile cuối được giao vào box. Tile cuối rời kệ bay thẳng vào box thì hai tín hiệu đi cùng lúc; nó vào cache, hay còn tile chờ ở cache, thì HUD đi trước, tada tới sau trên tile cuối từ cache. Tìm hiểu thêm (chưa xác nhận): tín hiệu xác nhận điều người chơi đã đoán, nên khoảnh khắc "oh yeah" gắn vào cú chạm của chính họ — họ thấy mình giỏi, không thấy game cho; tada nằm trên tile mắt đang nhìn, HUD chuyển động ở rìa, mà rìa mắt nhạy với chuyển động, nên nhận cả hai mà không đổi chỗ nhìn; hai kênh độc lập cùng nói một điều thì tin chắc hơn một kênh; sau khi đã chắc, hồi hộp hết, phần đợi phải ngắn và không đòi thao tác, kéo dài thì "oh yeah" thành sốt ruột. Đầu level người chơi vào chơi luôn, thấy ngay mình có gì — chọn theo hướng thiết kế nhanh nhịp, không phải vì trượt vào kém hơn. Tìm hiểu thêm (chưa xác nhận): công cụ biến mất tự nói "không còn gì phải quyết" mà không cần chữ; mở một quãng chờ ngắn trước phần thưởng, phấn khích dâng lúc chờ thứ chắc chắn tới; dọn sân khấu cho cú vọt của box cuối; người chơi nhớ level qua đỉnh và đoạn kết, trau đoạn kết là rẻ nhất; lặp mỗi level thành nghi thức báo thắng; booster, Pause rời tầm tay thì không phí booster hay mở menu giữa lúc ăn mừng. **Ràng buộc từ:** `GameDesign` › Mốc báo thắng — lúc không còn đường thua, không phải lúc trình diễn xong **Áp khi:** kết quả đã khoá trước khi trình diễn xong, và màn kết có chỗ riêng cho thứ cụm HUD đang giữ (thanh coin của popup thắng). Không áp lúc thua: người chơi cần bàn và nút để quyết hồi sinh.
**Hiện thực:** `Assets/_CategoryJam/Scripts/Layout.md` **Tham khảo:** Hungry Bees — HUD dạt khỏi màn khi đã chắc nhặt hết mảnh voxel.

### Vật nhấc khỏi bàn — bóng nằm lại chỗ cũ để đọc ra độ cao
`2026-12` · gặp 1 · thêm mới · nguồn: developer nói
**Tình huống:** tile cuối nhấc thân lên gần một tile rồi lắc tada tại chỗ. **Quyết định:** bóng bật ở alpha gốc, nằm lại chỗ cũ, co theo độ cao; gốc đứng yên, chỉ thân nhấc. **Vì:** độ cao đọc từ khoảng cách tile–bóng, cùng luật với chuyến bay (cung thấp, bóng đi thẳng dưới đất). Tìm hiểu thêm (chưa xác nhận): thiếu bóng thì vừa nhấc vừa to lên đọc thành phóng to tại chỗ; bóng neo vật vào chỗ cũ, cho thấy nó đã rời bàn. **Áp khi:** vật 2D phải đọc ra đang nhấc khỏi mặt bàn, không có camera 3D.
**Liên quan:** `Anim` › Vật cuối của level được diễn riêng trước khi rời chỗ — nhấc, lắc "tada", lấy đà **Hiện thực:** `Assets/_CategoryJam/Scripts/Feel.md`

### Tile đang giấu thông tin — lớp che phủ cả mặt, tan đi khi lộ
`2026-12` · gặp 1 · thêm mới · nguồn: developer nói
**Tình huống:** tile "?" (Hidden): người chơi chưa biết tile là gì cho tới khi tile bên cạnh rời kệ. **Quyết định:** đám mây xanh nhạt mang dấu "?" xanh phủ kín mặt tile, rộng hơn khung khoảng 3%, nằm ở lớp riêng trên icon, tan đi lúc lộ. **Vì:** game thị trường đã làm vậy và hợp style tile của game; lớp che cả mặt đọc ra "có thứ đang bị che", không bị đọc thành một tile mang icon "?"; mây là thứ tan được nên khớp luật lật; xanh cùng họ màu chủ đạo nên tile ẩn chìm hơn icon thật, không giành chỗ của tile đang chơi được. **Áp khi:** vật trên bàn tạm giấu thông tin và lộ ra theo một luật của bàn.
**Liên quan:** `Anim` › Anim của vật cản lặp nhiều lần mỗi level — gọn để giữ nhịp chơi **Hiện thực:** `Assets/_CategoryJam/Scripts/Level/TileMechanics.md`

### Hai vật buộc đi cùng nhau mà vẫn là hai vật — dính bằng chất dẻo ở khe, giữ khía tách
`2026-12` · gặp 1 · thêm mới · nguồn: developer nói
**Tình huống:** cặp Linked: chạm một tile là lấy cả hai, nhưng mỗi tile vẫn vào box riêng. **Quyết định:** keo hồng dạng chất dẻo chạy dọc tâm khe, cao bằng khung; hai khung nới ngang tới khi chạm nhau, góc bo giữ nguyên nên đáy chỗ nối còn khía lõm. **Vì:** game thị trường làm vậy và hợp style tile; khía lõm cho người chơi thấy cặp này tách ra được khi tap, khiến họ tò mò; keo dẻo gợi "dính, đi cùng nhau", khớp câu luật "Tap one, take both", còn xích gợi bị khoá; hồng tách được khỏi mặt tile trắng và nền xanh. **Áp khi:** hai vật trên bàn gắn với nhau mà mỗi vật vẫn được tính riêng. Lấp kín khe thành một khối thì mất khía, cặp đọc thành một vật to.
**Liên quan:** `Anim` › Anim của vật cản lặp nhiều lần mỗi level — gọn để giữ nhịp chơi **Hiện thực:** `Assets/_CategoryJam/Scripts/Level/TileMechanics.md`

### Popup mời hồi sinh phủ dim gần đen — xem bàn bằng giữ, chữ hướng dẫn ở khoảng dim trống dưới panel
`2026-12` · gặp 1 · thêm mới · nguồn: developer nói
**Tình huống:** popup hồi sinh cần người chơi tập trung vào hai lựa chọn, mà người chơi cũng cần thấy bàn. **Quyết định:** dim giữ gần đen (alpha 0.985) — chủ ý, để tập trung; xem bàn bằng giữ, không làm dim nhạt đi. Chữ "Hold to see the board" ở khoảng dim trống dưới panel, trên hàng booster (GD chọn chỗ); chữ trắng trơn cỡ 60, không viền (developer đặt, UI art chưa vẽ). Chữ mờ cùng popup để bàn sạch khi xem. **Vì:** tập trung thì dim tối, nhu cầu xem bàn đi qua thao tác giữ — hai thứ không phải đánh đổi. Tìm hiểu thêm (chưa xác nhận): khoảng dim trống duy nhất không đè panel, nút; ở nửa dưới, trong tầm ngón cái; chữ nằm ngay trên vùng phải giữ nên vừa là hướng dẫn vừa chỉ chỗ đặt ngón; mắt tới đó sau khi đã đọc hai lựa chọn. **Ràng buộc từ:** `GameDesign` › Thua vì không nhận ra tile thuộc category nào, popup hồi sinh che mất bàn — giữ để nhìn lại bàn trước khi chọn **Áp khi:** popup bắt quyết định chi tiêu đè lên bàn người chơi cần đọc. Popup chỉ để xem thì ngược lại: bàn còn thấy hình.
**Liên quan:** `Art2D` › Nền sau popup giữa màn chơi — mờ, không đen kịt
