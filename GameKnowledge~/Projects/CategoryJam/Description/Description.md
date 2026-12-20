# CategoryJam

Dòng: Jam

## Tổng quan

Chưa viết. Phiên học đầu tiên viết cùng developer: game là gì, người chơi làm gì, vòng lặp chính, các vật cản và booster
người chơi gặp.

## Mục lục

<!-- knowledge_html.py dựng mục này từ file vai trò; không sửa tay -->
- [`Art2D`](../Art2D.md) · 13 khối
  - Hai màn giới thiệu cùng chen vào đầu một level — vật cản mới và công cụ mới
  - Màn giới thiệu chỉ để xem, không có bước tiếp theo — cách đóng
  - Câu mô tả luật trên popup giới thiệu — giọng câu và ai chốt nội dung
  - Màn giới thiệu một thứ mới trên bàn chơi — bố cục và họ popup
  - Nền sau popup giữa màn chơi — mờ, không đen kịt
  - Vật cản mới được trình bày như phần thưởng
  - Chữ tên thứ mới trên popup giới thiệu — vật cản và công cụ phối khác nhau
  - Chọn font cho cả game dòng jam
  - Thắng đã chắc mà màn thắng chưa tới — HUD rời màn
  - Vật nhấc khỏi bàn — bóng nằm lại chỗ cũ để đọc ra độ cao
  - Tile đang giấu thông tin — lớp che phủ cả mặt, tan đi khi lộ
  - Hai vật buộc đi cùng nhau mà vẫn là hai vật — dính bằng chất dẻo ở khe, giữ khía tách
  - Popup mời hồi sinh phủ dim gần đen — xem bàn bằng giữ, chữ hướng dẫn ở khoảng dim trống dưới panel
- [`VFX`](../VFX.md) · 8 khối
  - Vầng sáng giới thiệu vật cản khác màu VFX phần thưởng
  - Hiệu ứng giới thiệu bị vỡ ảnh, mờ — đổi Spine sang hạt
  - Hiệu ứng màn giới thiệu nhẹ hơn hiệu ứng nhận công cụ
  - Vệt bay của vật đứng diễn tại chỗ — chỉ bật khi vật rời chỗ
  - Booster làm việc qua nhiều pha — mỗi pha một hiệu ứng, mạnh nhất ở pha chốt
  - Hiệu ứng trên vật nhiều màu chở tile nhiều màu — chỗ nào nhiều màu, chỗ nào theo màu chủ
  - Ánh sáng quanh vật Spine — làm bằng hạt, không vẽ trong xương
  - Vật rời kệ — bụi nổ tại chỗ cũ, rời cache hay box thì không
- [`Anim`](../Anim.md) · 6 khối
  - Nhiều cụm UI cùng rời màn để nhường chỗ màn kết — nhịp và kiểu chuyển động
  - Vật cuối của level được diễn riêng trước khi rời chỗ — nhấc, lắc "tada", lấy đà
  - Khoảnh khắc điểm nhấn trong game chill nháp quá nhẹ — tăng tới khi tách khỏi nền
  - Anim của vật cản lặp nhiều lần mỗi level — gọn để giữ nhịp chơi
  - Vật của booster tween bằng code trông cứng, không hồn — chuyển sang anim khung xương của hoạ sĩ
  - Nhả nhiều vật từ một booster tự động — mỗi vật một lượt diễn trọn, không gộp loạt
- [`GameDesign`](../GameDesign.md) · 6 khối
  - Chữ luật trên màn giới thiệu vật cản sai với luật thật
  - Mốc báo thắng — lúc không còn đường thua, không phải lúc trình diễn xong
  - Vật cuối của level — vật về đích sau cùng, không phải vật người chơi chạm sau cùng
  - Booster làm hộ người chơi phần việc tự động — vật đại diện chỉ lộ khi đang làm việc
  - Chỗ đặt vật chứa tile lấy từ thanh chờ — bên nào của thanh
  - Thua vì không nhận ra tile thuộc category nào, popup hồi sinh che mất bàn — giữ để nhìn lại bàn trước khi chọn
- [`Audio`](../Audio.md) · 1 khối
  - Âm của vật cuối — vào đúng nhịp lắc, kéo dài phủ cả chuỗi kết
