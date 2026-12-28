---
name: docs
description: Dùng khi viết hoặc cập nhật tài liệu — .md cho agent, .html cho developer và designer, Plan cho developer tự gõ, tài liệu gõ lại để học hệ đã có, Manual cho người dùng tool — và kỷ luật viết chung cho mọi loại.
---

# docs — .md, .html, Plan, tài liệu gõ lại, Manual

Mỗi hệ và tool có tài liệu riêng, **không đặt cạnh code**, tên theo tên hệ, `.md` mở đầu bằng dòng `Code:` trỏ thư mục code
tính từ gốc Horcrux. **Hệ Runtime có đủ cặp** `.md` + `.html` trong `docs/Runtime/<Hệ>/` — utility thuần cũng là hệ Runtime;
**tool Editor chỉ `.md`**, phẳng ở `docs/Editor/`; Plan ở `Plans/`. **Thay đổi hệ thì cập nhật tài liệu trong cùng lần làm.**

| Loại | Người đọc, vai trò | Vòng đời |
|---|---|---|
| **`.md`** | **agent** — bản đặc, đủ mọi tầng tới code; nguồn sinh `.html` | cùng lần làm với mỗi thay đổi |
| **`.html`** | **developer, designer** — dùng hệ không cần đọc code; agent không đọc khi đã có `.md` | cùng lần làm với `.md` |
| **Plan** | developer **tự gõ** — khi được yêu cầu, hoặc code runtime vào Horcrux (viết trước nếu không gấp; ưu tiên tiến độ thì xuất 1 lần khi bản tạm đã ổn định) | hệ dựng xong có tài liệu module thì xoá Plan |
| **Tài liệu gõ lại** | developer **học một hệ đã chạy** bằng cách tự dựng lại — khi được yêu cầu | giữ lại; hệ đổi thì sửa cùng lần làm |
| **Manual** | người dùng tool không phải developer, để **thao tác** | cạnh tài liệu của tool |
| **Rule, Skill, Reference, Memory** | agent mọi dự án | qua cổng ghi (`lessons`) |

Agent viết mọi loại; nghiệm thu là đối chiếu máy móc với code; developer chốt nội dung. Quy trình: phỏng vấn và đối chiếu
(`workflow`) → đọc **tất cả** source, hiểu data flow, lifecycle, lý do mỗi quyết định → `.md` → `.html` chọn từ `.md`.
**Chuỗi sự thật một chiều `code → .md → .html`:** `.html` là tập con chọn lọc của `.md`, dựng được không mở source; lệch thì
sửa xuôi chuỗi. **Tài liệu Horcrux** theo NT8: ví dụ tên trung tính (`Piece`, `IMySaveData`), không kịch bản chơi thử, không
preset số cho một game.

## `.md` — tài liệu cho agent

Tổ chức theo **đường đi của dữ liệu** (input → processing → output), luồng vẽ ASCII; code chỉ xuất hiện khi đoạn code *là*
thứ cần minh hoạ. **Mục bắt buộc "Trước khi chạy" với hệ cần wire tay:** người chưa từng mở hệ dựng lại được **từ 0** chỉ
bằng mục này, viết bằng **thao tác và nhãn thật trên UI**, mỗi bước kèm *"thiếu thì hỏng ở đâu"*. Còn lại là kho mục để
chọn, không phải form — mỗi mục gọi tên được câu hỏi người đọc nó trả lời.

## `.html` — tài liệu dùng hệ cho developer

Bốn phần chọn từ `.md`: **Kịch bản** · **Cách dùng** · **Flow** · **Lưu ý**; thứ chỉ người sửa hệ cần thì không mang sang.
Biểu đồ → bảng → văn xuôi chỉ khi hai dạng trước không biểu thị được. **Trang là chương trình chạy trên máy người đọc** —
NT3 áp nguyên; nội dung không phụ thuộc trang trí. `.md` đổi thì soát lại **cả trang**.

## Plan — để developer tự triển khai

Developer gõ lại để **hiểu hệ, không chỉ để hệ chạy**: Plan mang kịch bản, flow, thuật toán, code; văn xuôi là phương án
cuối, lý do nằm ở comment *vì sao* trong code và dòng Không làm. **Tự chứa**, kể cả Editor setup. **Dựng theo luồng, chia
theo giai đoạn — không theo file:** mỗi giai đoạn nối thêm một chặng, kết ở trạng thái **chạy được, thấy được**; member thêm
vào có caller thật trong cùng giai đoạn (NT2). **Code trong Plan là code developer gõ nguyên và tin:** khớp file thật ở chỗ
neo, đã qua compiler, thuật toán đã qua bản mẫu; code gọi hàm có sẵn và mọi con số đã chạy trên dữ liệu thật lúc viết, kèm
lệnh tái lập. Lõi developer viết, test agent viết; việc phát sinh lúc làm Plan thì đầu ra
là Plan, không tạo file code.

## Tài liệu gõ lại — để developer học hệ đã có

Khác Plan ở mục đích: hệ đã chạy, người đọc gõ để **hiểu dần mà không ngợp**, nên giải thích dài tới đâu cũng được miễn phục
vụ chặng đang gõ; mốc văn xuôi tham khảo và khuôn bảy khối của Plan không áp. Đích là bản đang chạy; chỗ cố ý khác bản đó thì nêu.
**Mỗi chặng thêm một ý vào bản đang chạy được:** vấn đề người đọc vừa thấy ở chặng trước → ý giải nó → code gõ → chạy thử,
**phải thấy gì**. Thứ tự chặng theo điều thấy được khi chạy thật, không theo mức "nâng cao" của khái niệm.
**Đã gõ thử trước khi giao:** làm đúng từng bước như người đọc thì mỗi chặng biên dịch được và chạy đúng như tài liệu tả,
chặng cuối khớp hành vi bản gốc; số và ảnh lấy từ chính các chặng đó.

## Kỷ luật viết — mọi đầu ra: chat, tài liệu, comment

Đủ để người đọc tự làm việc của họ — *đang có*, *sẽ đổi*, *đánh đổi*, kèm số hay đường dẫn để kiểm; dòng không đổi gì
trong việc người đọc thì cắt. Kết luận trước, lý do sau; một khẳng định một câu lý do. **Đổi rồi thì chỉ còn một hệ:**
không "trước đây là", không hai đơn vị song song, không tên cũ làm cầu — trừ khi gọi tên được người dùng thật (payload cũ
phải deserialize, developer yêu cầu). Lịch sử ở commit. **Cắt trước khi giao:** câu dẫn · tóm tắt lại · câu chuyển · nhận xét chất lượng thiết kế · ẩn dụ · một ý
hai lần · lý do dài cho khẳng định hiển nhiên; cắt xong vẫn dài thì **tách file**. Bảng cho so sánh, diagram cho luồng, công
thức cho định lượng, một câu cho trực giác; dễ → khó, tổng quan → chi tiết.

- **Mỗi tài liệu một người đọc.** Chép nội dung loại này sang loại kia là sai cả hai. Manual theo **nhãn thật trên UI** —
  *bấm gì ra gì, dùng khi nào*, không tên class.
- **Không chép lại thứ người đọc đã cầm:** *xoá dòng này người đọc mất gì?* — "mở file kia xem" thì bỏ. Ngoại lệ: chữ ký
  API trong `.md`.
- **Viết cho người đọc lần đầu, ở thì hiện tại**; ngoại lệ là bẫy — ghi bài học, không tường thuật.
- **Mâu thuẫn thì sửa dòng cũ**, không thêm dòng nói ngược. Ngoại lệ: dòng developer đặt và luật trong rule, skill — nêu để
  developer phân xử.
- **Tri thức sinh trong hội thoại vào tài liệu trước khi báo xong:** câu hỏi của người đọc → câu trả lời ở lại tài liệu ·
  bug âm thầm vừa sửa → một dòng bẫy · quy ước mới → tài liệu module. Liệt kê nguyên văn trong báo cáo; đủ chung thì qua
  cổng ghi.

## Tra cứu — `docs/reference.md`

| Chạm | Mục |
|---|---|
| viết `.md` của hệ, công thức KaTeX, đồng bộ tài liệu | `.md` |
| chọn nội dung, hình thức, nghiệm thu trang `.html` | `.html` |
| thư viện ngoài, demo, Canvas, màu, Mermaid của trang `.html` | Trang là chương trình |
| khối của Plan, thứ tự khối | Plan |
| đưa nguyên văn chữ, code, số đo vào Plan; làm theo số của Plan | Thứ trích trong Plan |
| viết, sửa Plan; so code developer gõ với Plan | Viết Plan |
| đồng bộ, nghiệm thu Plan; gõ thử Plan, tài liệu gõ lại | Kiểm Plan |
