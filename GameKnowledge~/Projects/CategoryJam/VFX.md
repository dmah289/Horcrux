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
