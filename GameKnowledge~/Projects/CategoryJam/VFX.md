# VFX — CategoryJam

### Vầng sáng giới thiệu vật cản khác màu VFX phần thưởng
`2026-12` · gặp 1 · thêm mới · nguồn: bộ phận xác nhận
**Tình huống:** demo UI vẽ vầng sáng vàng sau icon blocker. **Quyết định (VFX):** tia và quầng cam san hô `#FF6750`, bụi hồng nhạt `#FFBABA`; chữ tên vẫn vàng. **Vì:** màu chính của game là xanh nước biển, các VFX khác (booster, coin) đã vàng nên blocker để hơi cam cho khác; cam gợi sự "cản trở". Chữ vàng nói phần thưởng, VFX cam nói thử thách — gộp lại: thử thách mới đáng để giải. Cam chỉ là màu của màn giới thiệu, không phải màu nhận diện blocker: VFX trên bàn của Hidden xanh, Linked hồng tím. Cam hue 8° gần đối nghịch nền xanh 215°, nổi nhất trên nền và người mù màu vẫn phân biệt được; cam là cảnh báo nhẹ hơn đỏ. **Áp khi:** đặt màu hiệu ứng cho thứ vừa là phần thưởng vừa là cản trở, trên game đã có màu chủ đạo và màu "nhận thưởng".
**Hiện thực:** `docs/Editor/ParticleCanvasMaterials.md`

### Hiệu ứng giới thiệu bị vỡ ảnh, mờ — đổi Spine sang hạt
`2026-12` · gặp 1 · thay đổi · nguồn: developer nói
**Tình huống:** vầng sáng sau icon ở popup giới thiệu blocker và popup mở khoá booster. **Quyết định:** dùng hạt (UIParticle, shader Additive) với texture tia, quầng, sao lấp lánh. **Áp khi:** hiệu ứng ánh sáng phóng to giữa màn, cần nét ở mọi tỉ lệ màn.
**Trước → Sau:** Spine hai bó tia xoay (Appear 2 s → Idle lặp 8 s) → ba lớp hạt tia, quầng, bụi lặp liên tục. **Vì sao đổi:** bản Spine vỡ ảnh, không nét, chưa đủ gây ấn tượng.
**Liên quan:** `VFX` › Hiệu ứng màn giới thiệu nhẹ hơn hiệu ứng nhận công cụ **Hiện thực:** `docs/Editor/ParticleCanvasMaterials.md`

### Hiệu ứng màn giới thiệu nhẹ hơn hiệu ứng nhận công cụ
`2026-12` · gặp 1 · thêm mới · nguồn: developer nói
**Tình huống:** popup giới thiệu blocker so với popup mở khoá booster, cùng khuôn ba lớp hạt. **Quyết định:** blocker nhỏ hơn (scale 300 so với 550), thưa hơn (bụi 12 so với 60 hạt/giây); tia 15 hạt/giây sống 1.2 s, quầng nhấp nháy 5 lần/giây xoay ngẫu nhiên; không cú nổ khi mở, vầng sáng tự dày dần trong khoảng 1 s; không âm thanh, không rung. **Vì:** blocker là thử thách, không phải món đồ được nhận; màn chỉ giới thiệu nên chưa cần cầu kỳ, có thể đổi sau. **Áp khi:** hiệu ứng cho màn báo tin so với màn trao thưởng.
**Liên quan:** `Art2D` › Vật cản mới được trình bày như phần thưởng **Hiện thực:** `docs/Editor/ParticleCanvasMaterials.md`

### Vệt bay của vật đứng diễn tại chỗ — chỉ bật khi vật rời chỗ
`2026-12` · gặp 1 · thêm mới · nguồn: developer nói
**Tình huống:** mọi chuyến vào box có vệt sáng PF_SparkTrail; tile cuối đứng lắc tada tại chỗ trước khi bay. **Quyết định:** vệt bật đúng lúc tile rời chỗ, sau tada; lúc nhấc và lắc không có vệt. **Vì:** vệt nói hướng đi; bật sớm thì đuôi vẽ quanh tile đang lắc — spec coi đó là dấu hiệu hỏng. Tìm hiểu thêm (chưa xác nhận): tada giữ sạch hai kênh cỡ và góc, vệt tới sau thành nhịp thứ hai "giờ thì đi". **Áp khi:** vật có vệt bay mà diễn tại chỗ trước khi đi.
**Liên quan:** `Anim` › Vật cuối của level được diễn riêng trước khi rời chỗ — nhấc, lắc "tada", lấy đà **Hiện thực:** `Assets/_CategoryJam/Scripts/Feel.md`

### Booster làm việc qua nhiều pha — mỗi pha một hiệu ứng, mạnh nhất ở pha chốt
`2026-12` · gặp 1 · thay đổi · nguồn: developer nói
**Tình huống:** bình Pack nhận tile, phun tile ra, sập nắp; một lần dùng lặp các pha này nhiều lần. **Quyết định:** ba bộ hạt riêng, xếp bậc độ mạnh. Hit (tile đáp vào miệng) nhỏ, sống 0.2–0.45 s, phát theo từng tile thật đáp, không theo event `Hit_1…4` của clip. Phun (tile trồi ra) vừa, có vòng thứ hai trễ 0.1 s và 5 đốm lấp lánh sống 0.7–1.1 s. Dong_nap (nắp sập) mạnh nhất: vòng cỡ 2, 8 sao bay nhanh. **Vì:** nắp sập chốt "đã cất xong, an toàn" và kết một lượt nên mạnh nhất. Phun để lại dư âm khi tile đã bay đi, như vừa được nhận quà. Hit theo tile thật vì số tile và nhịp so le mỗi lượt khác clip, hoạ sĩ đồng ý vì như vậy mới hợp lý. Tìm hiểu thêm (chưa xác nhận): Hit nhỏ để nhiều tile đáp sát nhau, Hit chồng lên nhau mà không rối. Chưa soát giá trên máy yếu (Phun có 8 hệ hạt) vì chưa cần. **Áp khi:** một vật làm việc qua nhiều pha lặp lại, người chơi cần đọc được pha nào đang diễn và lúc nào xong.
**Trước → Sau:** một bụi `PF_Puff` chung cho lúc nhận và lúc nhả → ba bộ hạt, mỗi pha một bộ. **Vì sao đổi:** bản bụi do agent tự dựng, developer không can thiệp nhiều; về sau hoạ sĩ làm lại.
**Liên quan:** `Anim` › Vật của booster tween bằng code trông cứng, không hồn — chuyển sang anim khung xương của hoạ sĩ · `GameDesign` › Booster làm hộ người chơi phần việc tự động — vật đại diện chỉ lộ khi đang làm việc **Hiện thực:** `Assets/_CategoryJam/Scripts/Feel.md` · `docs/Editor/PrefabYaml.md`

### Hiệu ứng trên vật nhiều màu chở tile nhiều màu — chỗ nào nhiều màu, chỗ nào theo màu chủ
`2026-12` · gặp 1 · thêm mới · nguồn: developer nói
**Tình huống:** bình Pack phối nhiều màu, có vành vàng; tile mỗi category một màu. **Quyết định (bên anim):** sao của Hit lấy ngẫu nhiên 7 màu cầu vồng. Phần còn lại theo vành vàng: Phun vàng ấm, Dong_nap vàng → cam. Chấm dùng bảng trắng, vàng, đỏ hồng, xanh. **Vì:** bình và tile đều nhiều màu nên khoảnh khắc tile chạm bình cũng nhiều màu; phần còn lại đồng bộ theo vành vàng để đỡ rối. Vàng cũng là màu sẵn có của VFX booster và phần thưởng trong game. **Áp khi:** đặt màu hiệu ứng cho vật nhiều màu, trong game đã có sẵn màu nhận thưởng.
**Liên quan:** `VFX` › Booster làm việc qua nhiều pha — mỗi pha một hiệu ứng, mạnh nhất ở pha chốt · `VFX` › Vầng sáng giới thiệu vật cản khác màu VFX phần thưởng **Hiện thực:** `docs/Editor/PrefabYaml.md`

### Ánh sáng quanh vật Spine — làm bằng hạt, không vẽ trong xương
`2026-12` · gặp 1 · thêm mới · nguồn: bộ phận xác nhận
**Tình huống:** bình Pack là Spine, cần loé, vòng, sao lúc nhận, phun, sập nắp. **Quyết định:** trong Spine chỉ có hình, chuyển động và vệt chuyển động (slot `trail`); cả 51 slot đều blend normal. Mọi ánh sáng là hạt riêng, code phát theo event hoặc theo tile thật. **Vì:** ① code chọn được lúc và chỗ phát, còn event trong clip thì cố định · ② mỗi lần phát ngẫu nhiên nên Hit lặp không thành bản sao · ③ hạt có material cộng màu và dùng texture chung của bộ VFX, không phải nhét vào atlas Spine · ④ chỉnh hạt không phải xuất lại Spine. Hoạ sĩ anim xác nhận cả bốn lý do. **Áp khi:** vật có anim Spine cần ánh sáng, tia, lấp lánh ăn theo nhịp gameplay.
**Liên quan:** `VFX` › Hiệu ứng giới thiệu bị vỡ ảnh, mờ — đổi Spine sang hạt · `VFX` › Booster làm việc qua nhiều pha — mỗi pha một hiệu ứng, mạnh nhất ở pha chốt **Hiện thực:** `docs/Editor/SpineJson.md` · `docs/Editor/PrefabYaml.md`

### Vật rời kệ — bụi nổ tại chỗ cũ, rời cache hay box thì không
`2026-12` · gặp 1 · thêm mới · nguồn: developer nói
**Tình huống:** tile rời kệ (tap, nam châm), kể cả tile cuối trước khi nhấc lên tada. **Quyết định:** bụi PF_Puff nổ tại chỗ cũ; tile rời ô cache hay box thì không. **Vì:** để tạo khác biệt, không có lý do gì đặc biệt hơn. **Áp khi:** đánh dấu vật rời chỗ đứng gốc trên bàn, khác với rời chỗ chờ tạm.
**Liên quan:** `VFX` › Vệt bay của vật đứng diễn tại chỗ — chỉ bật khi vật rời chỗ **Hiện thực:** `Assets/_CategoryJam/Scripts/Feel.md`
