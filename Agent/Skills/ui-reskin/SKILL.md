---
name: ui-reskin
description: Dùng khi dựng hoặc reskin UI hay art world (SpriteRenderer trên vật thể) theo ảnh demo, hay thêm art — cách tổ chức prefab UI để đúng demo và dễ mở rộng, chữ art nhiều lớp (màu, viền, bóng đổ) đúng số theo demo, chia atlas và bundle cho art UI, cách làm việc với Editor qua công cụ (MCP, eval) khi dựng, soát, chụp, đo, và hành vi của UGUI, prefab, sprite, TMP cần biết.
---

# ui-reskin — prefab UI theo demo

Thao tác Editor: `editor-first` › Agent thao tác Editor qua công cụ. So với demo ở Game view và máy giả lập: `demo-compare`.

## Tổ chức prefab

- **Skin là lớp hình đặt lên prefab đang có hành vi, không phải prefab viết lại** — wiring là hợp đồng với code.
- **Nguồn hình là màn tham chiếu thì mọi thuộc tính hình lấy từ đó;** prefab cũ chỉ góp hành vi.
- **Đổi art của một khối thì soát mọi nơi còn vẽ art cũ** — bản song song không báo lỗi khi lệch.
- **Thứ lặp lại là một khối dùng chung; khác dữ liệu là variant; khác hình dạng là khối riêng.** Số tầng variant theo số lý
  do thay đổi thật (NT2).
- **Vị trí do layout tính, số tay chỉ cho thứ demo đặt tự do.**
- **Demo là nguồn số đo;** số hiển thị đọc từ dữ liệu thật, chữ trên demo là chữ giữ chỗ.
- **Chữ đổi theo dữ liệu thì co trong vùng art cho phép**, nghiệm thu bằng chuỗi dài nhất có thật.
- **Neo theo màn, không theo một máy.** Khung nổi (bubble, tooltip) xếp ràng buộc cứng trước, thẩm mỹ sau.
- **Trang trí trong lòng một thanh co giãn thì cắt, không co. 9-slice là dữ liệu của art.**
- **Hành vi demo chưa nói rõ** (nút chưa có logic, nút cũ không còn chỗ, chữ demo khác chữ code) thuộc developer: hỏi
  trước khi dựng, ghi câu trả lời vào tài liệu thiết kế của màn.

## Chữ art

**Chữ art là một chồng lớp** — ruột, viền, bóng đổ, gờ sáng: tách lớp bằng số trên demo trước khi chọn kiểu chữ, dựng đủ mọi
lớp, mỗi lớp đúng số; **nghiệm thu theo lớp**, không bằng khung bao hay sai khác trung bình — lớp mỏng chìm trong đó.

## Atlas

**Chia atlas theo thứ hiện cùng lúc, không theo thư mục art;** thứ không nên pack thì để lẻ; reference serialize là
dependency dù không dùng. Thiếu atlas không lộ qua ảnh chụp — soát mỗi khi thêm art, nghiệm thu bằng số trước–sau.

## Tra cứu — `ui-reskin/reference.md`

| Chạm | Mục |
|---|---|
| chọn công cụ Horcrux dựng, soát, chụp prefab, đo chữ art, kiểm atlas | Chọn công cụ |
| tắt cây skin cũ, variant, override, layout, chữ co, thanh co giãn, 9-slice | Dựng prefab |
| nhìn cây trước khi sửa, chụp ngoài Play hay trong Play, hình lệch giữa Prefab Mode và Play | Soát prefab |
| đổi rect, cỡ chữ, padding, scale của chỗ chứa chữ; art mới làm khung chữ rộng ra hay hẹp lại | Đổi khung chữ |
| tách lớp chữ art, đo màu và bề dày | Chữ art |
| chia atlas, pack hay để lẻ, Addressables, gỡ art cũ | Atlas |
| dựng, lưu, apply prefab; sprite, border, atlas, bundle; SerializedProperty; diff có dòng lạ | Hành vi UGUI, prefab, sprite cần biết |
| hạt và shader trên canvas; chữ TMP, UniText; Canvas dựng lại, raycast; ảnh chụp lệch | Hành vi hạt, shader, chữ, Canvas |
