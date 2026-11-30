---
name: ui-reskin
description: Dùng khi dựng hoặc reskin UI hay art world (SpriteRenderer trên vật thể) theo ảnh demo, hay thêm art: cách tổ chức prefab UI để đúng demo và dễ mở rộng, chữ art nhiều lớp (màu, viền, bóng đổ) đúng số theo demo, chia atlas và bundle cho art UI, cách làm việc với Editor qua công cụ (MCP, eval) khi dựng, soát, chụp, đo, và hành vi của UGUI, prefab, sprite, TMP cần biết.
---

# ui-reskin — prefab UI theo demo

Skill dưới `Agent/horcrux.md` (NT, tầng, ký hiệu định nghĩa ở đó). Luật thao tác Editor chung: `editor-first` › Agent thao
tác Editor qua công cụ. So với demo ở Game view và máy giả lập: `demo-compare`.

## Tổ chức prefab

- **Skin là lớp hình đặt lên prefab đang có hành vi, không phải prefab viết lại.** Script, address, reference đã nối là hợp
  đồng với code; dựng lại là nối lại từng ô và mất override. Cây hình cũ **tắt** thay vì xoá để merge với prefab gốc không
  vỡ — chỉ an toàn khi code không với tới object tắt; **cây giữ, art cũ thì gỡ** (art khác style không quay lại).
- **Nguồn hình là màn tham chiếu thì mọi thuộc tính hình lấy từ đó; prefab cũ chỉ góp hành vi.** Màu, nhãn skin cũ gán theo
  ý nghĩa cũng là skin cũ. Vai tham chiếu không có hình cho thì hỏi.
- **Đổi art của một khối thì soát mọi nơi còn vẽ art cũ** (theo GUID): bản sao trong tool thiết kế, preview, prefab song
  song không báo lỗi khi lệch. Nêu từng nơi cho developer quyết.
- **Thứ lặp lại là một khối dùng chung; khác dữ liệu là variant; khác hình dạng là khối riêng.** Đổi kiểu ở một chỗ thì mọi
  chỗ theo; thêm mục mới là *thêm*, không chép. Số tầng variant theo số lý do thay đổi thật (NT2); sửa cho một nhóm variant
  đặt ở **prefab gốc hẹp nhất phủ đúng nhóm đó**.
- **Vị trí do layout tính, số tay chỉ cho thứ demo đặt tự do.** Override mà layout ghi đè mỗi lần tính là nhiễu — gỡ sau mỗi
  lần dựng, xem danh sách trước khi gỡ hàng loạt.
- **Demo là nguồn số đo** — một pixel demo là một đơn vị UI khi reference resolution bằng cỡ demo. Số hiển thị đọc từ dữ
  liệu thật; demo là chữ giữ chỗ.
- **Chữ đổi theo dữ liệu thì co trong vùng art cho phép**, không cỡ cố định: khung co là vùng chữ được phép nằm (lòng trừ
  viền, gờ, icon), không phải rect của Image; nghiệm thu bằng chuỗi dài nhất có thật. Phần chạy theo nhịp (chấm, số đếm) neo
  về phía phần đứng yên.
- **Neo theo màn, không theo một máy:** nền phủ ra ngoài safe area, nội dung bấm được nằm trong; khối thiết kế theo một bề
  rộng thì giữ bề rộng đó.
- **Khung nổi (bubble, tooltip) xếp ràng buộc cứng trước, thẩm mỹ sau:** nằm trọn vùng an toàn và chỉ đúng vật là cứng; phía
  ưu tiên, mũi tên giữa hộp nhường khi thiếu chỗ.
- **Trang trí trong lòng một thanh co giãn (vạch chia, vân) thì cắt, không co;** mốc dữ liệu trùng mốc art.
- **9-slice là dữ liệu của art:** đọc border hiện có trước khi ghi.
- **Câu hỏi về hành vi thuộc developer** (nút demo chưa có logic, nút cũ không còn chỗ, chữ demo khác chữ code): hỏi trước
  khi dựng (NT1), ghi câu trả lời vào tài liệu thiết kế của màn.

## Chữ art

**Chữ art là một chồng lớp; dựng đủ mọi lớp demo có, mỗi lớp đúng số** — ruột, viền, bóng đổ, gờ sáng. Tách lớp bằng số
trên demo trước khi chọn kiểu chữ; kiểu có sẵn chỉ dùng khi khớp số từng lớp, sửa kiểu dùng chung là đổi mọi chữ khác đang
dùng nó. **Nghiệm thu theo lớp**, không bằng khung bao hay sai khác trung bình — lớp mỏng chìm trong đó. Màu đặt đúng mà
ảnh ra khác thì tìm khâu đổi màu, không chỉnh mò.

## Atlas

- **Chia atlas theo thứ hiện cùng lúc, không theo thư mục art:** một màn vẽ từ ít atlas nhất, không nạp trang mà phần lớn
  nó không dùng. Thiếu atlas không lộ qua ảnh chụp — soát mỗi khi thêm art.
- **Thứ không nên pack:** to hơn trang, chỉ một trong vài bản hiện, art của scene nằm sẵn trong build mà atlas đi gói nạp
  riêng. Sprite to mà vừa trang thì so hai phương án bằng số.
- **Atlas nhiều bundle cùng dùng là entry tường minh**, group theo vòng đời; khai ở bảng layout của dự án, không thêm tay.
- **Reference serialize là dependency dù không dùng, object tắt vẫn nạp art của nó.**
- **Nghiệm thu bằng số trước–sau** trên cùng màn: batch, số trang và fill, không còn trùng; ảnh trước–sau sai khác ~0.

## Chọn công cụ

| Câu hỏi | Công cụ |
|---|---|
| cây, override, wiring của prefab trước và sau khi sửa | `PrefabDump`, `PrefabAudit` |
| sửa, thay khối, tạo variant prefab | `PrefabEdit` |
| bố cục ngoài Play; một look ở vài giá trị; vật world | `UICapture` |
| vùng chữ được phép nằm, lớp của chữ art, số lệch với demo | `DemoCompare` |
| chữ có tràn khung không, cả thư mục | `PrefabAudit.TextFit` |
| chuyển chữ TMP sang UniText giữ kiểu viền bóng | `TmpToUniText` |
| atlas thiếu, trùng, trang thưa; art cũ object tắt còn giữ | `AtlasAudit`, `SpriteAtlasBuilder`, `HiddenArt` |
| màn cần service, nhiều cỡ màn | `playrun.sh` với `SIZES` (`Probe`) |

Lệnh, API: `docs/Editor/UIReskin.md`, `TmpToUniText.md`, `SpriteAtlasBuilder.md`, `Probe.md`; hạt và Spine trên canvas khi
dự án dùng hai thư viện đó: `docs/ToolUsage/UIParticle.md`, `Spine.md`.

## Tra cứu — `ui-reskin/reference.md`

| Chạm | Mục |
|---|---|
| tắt cây skin cũ, variant, override, layout, chữ co, thanh co giãn, 9-slice, Edit mode hay Play | Dựng prefab |
| tách lớp chữ art, đo màu và bề dày | Chữ art |
| chia atlas, pack hay để lẻ, Addressables, gỡ art cũ | Atlas |
| dựng, lưu, apply prefab; sprite, border, atlas, bundle; hạt và shader trên canvas; chữ TMP, UniText; SerializedProperty; ảnh chụp lệch, diff có dòng lạ | Hành vi UGUI, prefab, sprite cần biết |
