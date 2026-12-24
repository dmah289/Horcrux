---
name: feel-tune
description: Dùng khi chỉnh, refactor hay dò lỗi feeling của game Unity — tween, trình diễn, hiệu ứng, nhịp, juice — hoặc đo GC, batches trong lúc trình diễn, hoặc dò một luồng runtime trong Play (treo, không chuyển màn, quảng cáo, popup kẹt) bằng trạng thái nội bộ, hoặc đo FPS, giật, CPU và chơi qua kịch bản trên máy Android thật đang cắm cáp. Chọn công cụ đo dựng sẵn trong Horcrux theo câu hỏi, thay vì viết script chạy ngầm mới mỗi lần.
---

# feel-tune — chỉnh feeling với công cụ dựng sẵn

Khi nào được vào Play, khi nào giao developer chơi thử:
`workflow` › Nghiệm thu. Số tinh chỉnh là nháp: `workflow` › tra cứu › Config nháp. Sửa theo `async-presentation`.

## Tư tưởng

- **Tách phần đo được khỏi cảm giác trước khi giao chơi thử:** chạy đúng đích, màu có đổi, trạng thái nghỉ có trả, GC/batches không vọt là đúng–sai đo bằng số; "đã tay", nhịp vừa mắt do developer chơi thử quyết.
- **Chỉnh số đang có trước, thêm logic sau:** developer nêu một điều về cảm giác thì dò các config hiện có xem có gỡ được đúng điều đó không; đã đo mà không số nào gỡ được mới thêm logic, và mỗi config mới trả bằng một hành vi không số đang có nào chỉnh được. Bộ config ít thì developer mới hiểu và tự kiểm soát được; nhiều số thì tốn công dò mà không đổi được gì.
- **Đo đúng điều developer mô tả:** lời chê nói về thứ tự, nhịp hay hướng thì phép đo phải đo đúng thứ đó; số thay thế (hình dạng, trung bình) không đổi theo lời chê thì đổi phép đo trước khi dò tiếp.
- **Đo bằng công cụ dựng sẵn theo câu hỏi** (tra cứu › Chọn công cụ); thiếu cơ chế đo thì mở rộng công cụ Horcrux, phần đưa game tới trạng thái cần đo đặt ở lớp `*Probe` của dự án (NT6). Chỉ nạp bản tóm, ảnh lưới cắt gọn vào context (`horcrux.md` › Nạp ngữ cảnh).
- **Refactor giữ chuyển động phải chứng minh bằng trace tất định**, không bằng mắt — khoá frame rate, hai lần quay mốc chênh 0 rồi mới so trước–sau. Trace chứng minh "không đổi", không thay chơi thử.
- **Luồng kẹt giữa chừng thì giữ nguyên Play:** đọc console tới dòng cuối trước khi im và trạng thái hai đầu chỗ đứt (hệ ngoài đã trả chưa, bên chờ còn sống không) — dừng Play là xoá mất hiện trường.
- **Lỗi bố cục thì dump tĩnh prefab trước**, không vào Play.

## Tra cứu — `feel-tune/reference.md`

| Chạm | Mục |
|---|---|
| chọn công cụ Horcrux theo câu hỏi đo feeling, dò luồng Play, đo trên máy thật | Chọn công cụ |
| tối ưu CPU, bộ nhớ, phần vẽ của một hệ mà hành vi đã chốt | Tối ưu giữ nguyên hành vi |
