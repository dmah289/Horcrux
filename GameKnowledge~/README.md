# GameKnowledge — tri thức nghề của các vai trò ngoài developer

Kho này ghi **vì sao** các vai trò khác (art, UI, game design…) quyết định như vậy khi làm ra asset và thiết kế, không ghi
cách developer tích hợp chúng. Người đọc: developer (qua `Description.html`), phiên học kế tiếp, và về sau một đội agent
phân tích, phát triển game. File này tự chứa: đọc nó là đủ để hiểu khuôn của cả kho.

Hệ ở ngoài kho chỉ có một cửa vào là skill `Agent/Skills/role-learn/`. Task hằng ngày không đọc kho.

## Cây thư mục

```
README.html                     trang cho developer: hệ chạy thế nào; README, role-learn đổi thì sửa theo
Market.md                       game tham khảo khi nghiên cứu thị trường, developer chọn
General/<Dòng>/                 tri thức của cả dòng game, không gọi tên dự án nào
  Description/Description.md    tổng quan dòng + mục lục
  Description/Description.html  dựng tự động, không sửa tay
  <VaiTrò>.md
Projects/<Game>/                tri thức của một game, giữ từ vựng và con số của game đó
  Description/Description.md    dòng `Dòng: <Dòng>` · game là gì · vòng lặp chính · mục lục
  Description/Description.html
  <VaiTrò>.md
  Questions.md                  câu hỏi đang chờ bộ phận khác trả lời
```

- Mỗi dự án thuộc đúng một dòng.
- **Mục lục** trong `Description.md`: mỗi file vai trò một mục, mỗi khối một dòng. Đọc mục lục là chọn được file cần mở.
  Script dựng trang viết lại mục này từ file vai trò; không sửa tay.
- File vai trò chỉ tạo khi có khối đầu tiên. Trần **12 KB**; vượt thì tách thành thư mục `<VaiTrò>/`, mỗi chủ đề một file,
  mục lục sửa theo.
- `Description.html` và mục lục dựng bằng `python -X utf8 -I Agent/Tools~/knowledge_html.py build <thư mục dự án hoặc dòng>`
  (cách dùng: `docs/Editor/KnowledgeHtml.md`).

## Tám vai trò

Tên cố định ở mọi dự án và dòng, dùng làm tên file; cột Icon là tên icon [Lucide](https://lucide.dev/icons) trên trang:

| Tên | Gồm | Icon |
|---|---|---|
| `Gameplay2D` | art 2D trong màn chơi: vật, ô, nền, đọc được trạng thái | `shapes` |
| `UI` | màn, popup, HUD, bố cục, chữ, luồng thao tác | `layout-dashboard` |
| `Art3D` | model, chất liệu, ánh sáng, render 3D | `box` |
| `VFX` | hiệu ứng hạt, shader hiệu ứng, juice | `sparkles` |
| `Anim` | chuyển động nhân vật, vật thể, UI theo khung hình hay xương | `move` |
| `GameDesign` | luật chơi, độ khó, kinh tế, Level Design, LiveOps | `puzzle` |
| `Audio` | nhạc, âm hiệu, phản hồi âm thanh | `audio-lines` |
| `Monetization` | quảng cáo, IAP, gói, chỗ đặt và nhịp mời mua | `coins` |

## Khối tri thức

```markdown
### <tình huống — dấu hiệu nhận ra>
`YYYY-MM` · gặp <n> · <thêm mới | thay đổi> · nguồn: <developer nói | bộ phận xác nhận | suy luận, chưa xác nhận | thị trường>
**Tình huống:** … **Quyết định:** … **Vì:** … **Ràng buộc từ:** `<VaiTrò>` › <khối> **Áp khi:** …
**Trước → Sau:** … **Vì sao đổi:** …
```

- Tiêu đề là **dấu hiệu nhận ra tình huống**, không phải tên asset hay tên giải pháp.
- `thêm mới`: asset, thiết kế mới vào game. `thay đổi`: team sửa cái đã có — bài học về cái cũ chưa tốt và hướng cải thiện.
- `Trước → Sau` chỉ có ở khối *thay đổi*. `Vì sao đổi` chỉ ghi lời developer hoặc bộ phận; chưa có thì nguồn là *suy luận,
  chưa xác nhận* và câu hỏi nằm ở `Questions.md`.
- `Ràng buộc từ` có khi quyết định bị vai trò khác ép. **Quyết định liên bộ phận nằm ở vai trò ra quyết định**; vai trò bị
  ràng buộc ghi một khối ngắn trỏ sang.
- Gặp lại cùng tình huống thì tăng `gặp n` và bổ sung `Áp khi`, không viết khối thứ hai.
- Nguồn `thị trường`: điều thấy ở game trong `Market.md`, ghi tên game trong *Vì*.

## `Questions.md`

```markdown
### <câu hỏi ngắn>
`YYYY-MM-DD` · hỏi: <vai trò hoặc người> · khối chờ: `<VaiTrò>` › <khối>
<câu hỏi đã nháp để developer gửi nguyên văn>
```

Có trả lời thì đưa vào khối chờ, đổi nguồn của khối, xoá câu hỏi.

## Lên `General`

Một khối lên `General/<Dòng>` khi có bằng chứng từ **hai dự án cùng dòng**, hoặc **một dự án cộng nghiên cứu thị trường**
do developer yêu cầu. Developer duyệt từng khối. Chưa đủ mà developer vẫn muốn ghi thì dòng nhãn thêm `· giả thuyết từ một
dự án`.

Khối `General` viết ở mức cơ chế, không gọi tên dự án, màn, con số riêng; thêm dòng cuối:

```markdown
**Từ:** <Game> › `<VaiTrò>` › <khối> · <Game khác> › …
```

Khối của dự án không bị xoá khi lên `General`.

## Quyền ghi

| Chỗ | Ai ghi |
|---|---|
| `Projects/` | agent nháp, developer duyệt, rồi agent ghi |
| `General/` | agent đề xuất, developer duyệt từng khối |
| `Description.html` | chỉ script dựng |
