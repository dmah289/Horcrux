---
name: code-design
description: Dùng khi viết hoặc sửa code runtime — SOLID, bậc cấu trúc, module và phân tầng phụ thuộc, hiệu năng, bất biến, guard, naming.
---

# code-design — hình dạng, module, hiệu năng, bất biến, naming

## Hình dạng — SOLID, bậc cấu trúc

- **S** — một class một **lý do thay đổi** (NT2, NT6, `reuse-gate`), không tách cho gọn mắt hay theo pattern. **O** — cấm đổi hành vi đường cũ; phải sửa đường cũ là trách nhiệm mới → tách class. **L** — subtype thay được base, không side-effect lạ. **I** — interface nhỏ theo consumer. **D** — consumer nhận phụ thuộc vào (class cụ thể hay `[SerializeField]`), chỉ factory/pool/container mới `new`.

**Bậc cấu trúc leo từ dưới, chỉ leo khi bậc dưới không đạt** (NT2):

| Bậc | Leo lên khi |
|---|---|
| logic tại chỗ | có **người gọi thứ hai**, hoặc một ý quá một màn hình |
| hàm tách riêng (tên rõ mục đích, không state) | phát sinh **state**, hoặc cụm hàm cùng giữ một nhóm dữ liệu |
| class hoặc struct (gọi được tên trách nhiệm) | có **implementation thứ hai đang có thật** |
| delegate làm tham số (chỉ khác **một thao tác** không state) | biến thể cần state hoặc hơn một thao tác |
| interface hoặc abstract | — hoặc framework gọi sang assembly không được tham chiếu (**chiều phụ thuộc**) |

- **Bất biến của vòng lặp** (thứ tự, tiến độ, lỗi, điểm thoát khi huỷ) chỉ có **một bản**; không nhân vòng lặp hay chèn `if` biến thể.
- **Biến thể là cửa riêng, không mọc cờ trên cửa chung:** chế độ loại trừ → overload/spec riêng · kịch bản mới của service chung → consumer mới truyền tham số · component dùng nhiều nơi không giữ cờ chế độ trên instance.
- **Đóng gói theo vòng đời:** thuần từ tham số → `static` · dữ liệu tĩnh → `ScriptableObject` (tra cứu › Stack và quy ước) · chạy theo thời gian → `MonoBehaviour` hoặc class thuần có chủ tắt tin cậy. Không dùng `partial` để chẻ class nhiều trách nhiệm (tra cứu › Quy ước code).
- **Mặc định không composite:** chỉ dùng cây composite khi dữ liệu thật lồng nhau; chỉ xé nhiều `MonoBehaviour` khi các mảnh thật sự lắp lẫn giữa nhiều prefab đang có.
- **Gọi và dọn tường minh:** **một** callback của **một chủ** gọi tuần tự các hàm có tên; trả tài nguyên cho hệ khác ở đường rời chủ động trước unload, `OnDestroy` chỉ dừng việc riêng.

## Module — độc lập trước, kết hợp là ngoại lệ (NT4, NT8)

- **Giao tiếp qua contract** (interface, event, dữ liệu thuần) để đổi một bên không sửa bên kia; consumer cần gì contract có đó. Phân tầng từ đầu: hệ **độc lập** · hệ **kết hợp** · **Utilities** static.
- **Không kéo domain dự án vào framework:** từ vựng dự án đi qua **type parameter** có ràng buộc, dự án chốt bằng class con (*không cast, gõ số hay chuỗi ở call site/asset*). Tập giá trị ngoài quyết thuộc dữ liệu, không `enum`. Hàm kiểm framework chỉ kiểm bất biến hình dạng dữ liệu, không kiểm kịch bản dự án.
- **Trừu tượng hoá khi có caller thứ hai thật:** hàm thuần → `Utilities` · khác 1 giá trị → tham số · còn lại leo bậc, đặt ở **tầng thấp nhất cả hai tới được**. Kế thừa cắt ở ranh *cơ chế (base) / quyết định (con)*.

## Hiệu năng (NT3)

Hỏi theo thứ tự trước khi tối ưu: **bỏ hẳn phép tính** → **tính lúc authoring** → **đổi cấu trúc dữ liệu**. Nhịp chậm vẫn cấm rác; `Update`/polling/`OnGUI` lặp trên cùng state nên việc nặng về event hoặc authoring. Đo "0 cấp phát" kèm **đối chứng** bắt được cấp phát cỡ đang tìm.

## Bất biến — bảo vệ bằng cấu trúc, không bằng kỷ luật

**"Phải nhớ đừng…" là đặt sai chỗ** — đổi cấu trúc để việc "đừng" thành bất khả thi. Tập "tất cả X" chỉ gom phần tử cùng hành vi.

| Luật | Nghĩa là |
|---|---|
| **Một sự thật = một chủ sở hữu** | một nơi giữ bản gốc; cache rõ ai dựng lại, khi nào, bám dirty/version sẵn có; một cờ tiêu thụ một nơi |
| **Hai bản buộc khớp suy từ MỘT nguồn** | đo–vẽ, vẽ–hit-test, ẩn–hiện chung một hàm; định danh khai một lần phía phát; phản hồi đa kênh gọi chung hàm |
| **Một trạng thái = một cửa ghi, một chủ gọi** | mở/huỷ/chốt trong một class, nơi khác chỉ phát sự kiện sự thật; hệ quả rẻ luôn xảy ra ở setter; lời gọi đi đôi gộp một cửa |
| **Một bảo đảm phủ MỌI đường vào** | mọi cửa ghi qua chung chỗ bảo đảm — đếm đủ API ghi trước khi đọc thân |
| **Một phép biến đổi áp ở MỘT tầng** | runner đã ease thì thân nhận `t` đã ease; hai tầng thì một tầng `Linear` |
| **Cấu trúc theo bảo đảm cần dùng** | `Dictionary` để tra, không vẽ danh sách; thứ tự cấu hình tất định; mặc định bằng tên; nguồn ngẫu nhiên nhận từ caller |

Bất biến thao tác có giá, đếm tiến độ, lệnh hệ ngoài, lý do trạng thái: tra cứu › Bất biến, Thao tác có giá và lệnh hệ ngoài, Sự kiện và bộ đếm.

**Guard theo thời điểm lộ lỗi:** lộ ngay authoring/Play đầu → **để nổ** (kiểm vế nổ) · thiếu wire không nổ → **`LogError` rồi thoát** · sai âm thầm giữa gameplay / dữ liệu ngoài → **guard đầy đủ** · chưa tới lượt hợp lệ → thoát im lặng. Dữ liệu ngoài kiểm một lần ở cửa vào bằng hàm thuần (hàm thuần không log, host quyết log; config đổi gameplay chốt một mốc boot có hạn giờ). `try/catch` chỉ cho nguồn ném gọi được tên và phải xử lý (`catch (Exception)` chỉ ở biên trên cùng). Quy ước chỉ thay guard khi viết ngay chỗ người sửa nhìn.

## Naming — self-documenting code

- **Tên giải thích thứ nhất, comment phương án cuối:** đủ ngữ nghĩa (*lúc nào, đếm hay vị trí, đã xảy ra*), method rõ mục đích (không `Process`, `Handle`), boolean là câu hỏi, cờ nêu thứ đang chờ, chế độ loại trừ dùng `enum` thay `bool`.
- **Comment mặc định không có** — chỉ ghi **tại sao** (trái trực giác, bẫy, công thức nguồn). Trần tên, comment, XML doc: tra cứu › Naming.
- **Một từ = một nghĩa toàn hệ;** đặt tên theo **cơ chế**, không theo kịch bản đầu tiên.
- **Đổi tên/đơn vị là đổi trọn hệ** (NT11, quét grep); đụng khoá wire format / dữ liệu ngoài repo là **hai quyết định riêng**, hỏi tách trước.

## Tra cứu — `code-design/reference.md`

| Chạm | Mục |
|---|---|
| DI, `Init`, `[Service]`, `ScriptableObject`, callback, region | Stack và quy ước |
| `partial`, extension, attribute, field, log | Quy ước code |
| thư mục/namespace Horcrux, asmdef di sản, kế thừa, type parameter, kiểm dữ liệu | Module |
| cấp phát, cache, hot path, đo GC | Hiệu năng |
| guard, default field, DTO, `null` asset, config lúc boot | Guard |
| cửa ghi, định danh asset, thứ tự cấu hình, nguồn ngẫu nhiên | Bất biến |
| mua/trả/đặt cọc, lệnh hệ ngoài, lý do trạng thái | Thao tác có giá và lệnh hệ ngoài |
| sự kiện, bộ đếm tiến độ, danh sách lệnh kiêm vẽ | Sự kiện và bộ đếm |
| trần độ dài, đặt tên member/GameObject/namespace, đổi tên | Naming |
| cheat, lệnh debug, panel QA | Cheat |
| cheat trên SRDebugger | Cheat trên SRDebugger |
