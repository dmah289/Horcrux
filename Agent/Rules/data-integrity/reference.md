# data-integrity — tra cứu

## Tracking

> **Nền tảng** — khi dự án dùng Firebase Analytics:
> - Giới hạn: tên event 40 ký tự, 25 tham số mỗi event, giá trị chuỗi 100 ký tự. Khoá vi phạm bị bỏ, event vẫn đi và mang
>   `firebase_error` = mã, `error_value` = tên khoá, `error_length` = độ dài thật; test snapshot dùng giá trị mẫu ngắn
>   không thấy. Chuỗi dài thì đổi sang định danh ngắn đúng nghĩa, không cắt cụt.
> - `user_id` là tên user property giữ riêng: `SetUserProperty("user_id", …)` bị bỏ im lặng. User id đặt bằng `SetUserId`,
>   ra BigQuery là cột `user_id` của mọi event **sau** lúc đặt, không phải tham số; `SetUserId(null)` xoá id tới hết phiên.
>   Spec đòi "user_id" thì đặt bằng `SetUserId`, ghi `Giả định (cần xác nhận)` rằng cột đó là thứ team data cần.
> - SDK bên thứ ba (quảng cáo, attribution) có thể gọi thẳng `FirebaseAnalytics.LogEvent` với bộ action và tên khoá cố
>   định của nó; event đó không qua cửa ghi của game.

> **Nền tảng** — khi dự án dùng Firebase Remote Config: `FetchAsync()` không tham số giữ cache 12 giờ, đổi trên console
> không thấy ngay khi kiểm · fetch phiên đầu quá hạn chờ (khởi tạo SDK lần đầu nằm trong hạn đó) thì phiên đó chạy giá trị
> trong asset.

> **Nền tảng** — khi dự án dùng Unity IAP 5 trên Google Play: `order.Info.TransactionID` là purchaseToken (~140–150 ký
> tự); mã đơn `GPA.…` là `GooglePlayReceipt.orderID` trong kết quả `CrossPlatformValidator.Validate`.

## Spec tracking

**Sổ tay** — đối chiếu spec trước khi code: bảng *mọi chỗ giá trị đổi → hướng → nhãn đang gửi*, kể cả cheat, khôi phục,
code không còn ai gọi, để câu hỏi chỉ vào dòng cụ thể; mỗi trường neo vào thứ người chơi thấy hay một sự kiện gọi tên được.
Hỏi: đếm gồm gì · thời lượng từ đâu tới đâu, trừ gì (nền, quảng cáo, popup) · giá trị 0, nhóm cheat có gửi không · nguồn
chỉ phát khi trạng thái đổi thì input mới mà trạng thái giữ nguyên có gửi không · thứ spec có mà game không có thì bỏ hay giữ.
Bảng có thêm cột *bộ nhãn gửi đi* (placement, nhóm, mọi trường phân loại): hai kịch bản báo cáo cần tách mà trùng bộ nhãn là
lỗ, kể cả khi tài liệu ghi cách tách bằng thứ tự event (lượt tặng `value` 1 đi liền lượt dùng) — người đọc lọc theo cột, không
theo chuỗi. Spec **bỏ, gộp trường hay đổi tên nhóm** thì dựng lại cột này với bộ nhãn sau thay đổi trước khi xoá trường; giá trị
spec ghi là mẫu cách đặt tên thì hỏi chốt từng giá trị lệch, giá trị đổi là đổi số liệu trên dashboard từ bản đó.

**Sổ tay** — event spec định giao cho SDK: bảng *action của spec → SDK có gửi không (file:dòng trong package cache) → khoá
lệch*; action SDK không có thì game tự gửi cùng tên event, khoá theo spec; tài liệu module ghi chủ từng action. Khoá SDK
gửi lệch chỉ sửa được ở nhà SDK hoặc nhúng package: vá ở cổng game theo tên nội bộ của SDK thì nâng gói là vỡ im lặng.

**Sổ tay** — QA báo event thiếu khoá hay thiếu action. Một dòng báo cáo thường gộp nhiều gốc: bộ kiểm của QA đòi hợp tham
số mọi action trong khi spec không khai khoá đó cho action này · spec đòi giá trị chưa tồn tại lúc event xảy ra · SDK gửi
thẳng · hệ nhận bỏ khoá vi phạm giới hạn · code thiếu thật. Trước khi sửa: đếm theo nhóm trên log máy
(`docs/Editor/DeviceProbe.md` › Kiểm event analytics), build cũ có thiếu không, grep tên event và action ở cả `Assets` lẫn
package cache; mỗi lỗi một dòng *nguyên nhân · bằng chứng (file:dòng, giờ log) · loại: code thiếu / spec đòi thứ không có
/ SDK ngoài tầm · ai quyết*. Chỉ loại code thiếu sửa ngay; loại khác trả QA kèm đề xuất sửa spec hay báo nhà SDK, ghi vào
dấu hiệu hỏng của tài liệu module.
