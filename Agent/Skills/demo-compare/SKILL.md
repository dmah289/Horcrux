---
name: demo-compare
description: Dùng khi so màn game với ảnh demo hay ảnh chụp máy thật, khi bố cục trên máy khác Editor, trước khi build để xem màn trên máy có tai thỏ, thanh home, tỉ lệ khác, hoặc khi demo là video (mp4) cần dựng, chỉnh anim, hiệu ứng theo. Đo bằng số trên ảnh chụp và trên video, không bằng mắt.
---

# demo-compare — so demo ở Game view và trên máy giả lập

Dựng prefab UI theo demo: `ui-reskin`. Số đo là điểm xuất phát; cảm giác do developer chơi thử (`workflow` › Nghiệm thu).

| Câu hỏi | Tài liệu tool (`docs/Editor/`) |
|---|---|
| chạy nhiều cỡ, nhiều máy; chọn, thêm máy Simulator; đo khung object | `Probe.md` |
| dò dải màu, ghép ảnh cạnh nhau, số lệch, fit vầng sáng | `UIReskin.md` (`DemoCompare`) |
| video demo: lưới khung, đoạn động, bám vật ra thời lượng và ease, mốc từng lớp, so nhịp với bản quay Unity | `VideoDemo.md`; quay bản Unity bằng `FrameRecorder` của Probe |

## Tư tưởng

- **Đo ra số, không ước bằng mắt:** demo, Game view, Simulator, ảnh máy, video đo bằng cùng một phép đo; đặt cạnh nhau chỉ
  để tìm chỗ cần đo.
- **Video cho thứ ảnh tĩnh không có** — thứ tự lớp, thời lượng, ease, độ vượt: đọc ra số trước khi dựng. Bản quay chưa phải
  nhịp gốc; preview của hoạ sĩ chưa phải thứ game diễn.
- **Đúng ở Game view chưa phải đúng trên máy:** Game view đúng cỡ demo trả lời *khớp thiết kế không*, Simulator theo máy trả
  lời *người chơi thấy gì*. Build là bước nghiệm thu cuối, không phải chỗ đầu tiên thấy lệch.
- **Ảnh máy thật lệch thì tái hiện trước khi sửa**, tách lệch do tỉ lệ màn khỏi lệch do vùng an toàn.
- **So ở trạng thái cao nhất:** phần tử hiện theo gameplay ép hiện với nội dung dài nhất rồi mới đo.
- **Khoảng trống thiết kế và inset không cộng dồn;** khối neo theo mép cộng khoảng cách.
- **World và HUD co cùng một luật** ở mọi tỉ lệ màn.
- **Mỗi phép đo là một lệnh chạy lại được**, trả Editor về trạng thái cũ; developer nghiệm thu hình, agent báo số lệch còn lại.

## Tra cứu — `demo-compare/reference.md`

| Chạm | Mục |
|---|---|
| demo là video: đo nhịp, bản quay, preview của hoạ sĩ, cỡ vật world, so với bản quay Unity | Demo là video |
| chọn Game view hay Simulator, máy đại diện, ảnh máy thật lệch, thêm file máy Simulator | Game view và Simulator |
| đo ảnh, so theo khối, chữ art nhiều lớp, ép trạng thái để đo, kịch bản đo của màn | Đo bằng số |
| tai thỏ, thanh home, dải trống trên cùng của demo, neo khối theo mép | Vùng an toàn |
| bố cục lệch theo tỉ lệ màn, camera world kề HUD | Tỉ lệ màn |
