Code: `Editor/ImageViewer/ImageViewerWindow.cs`, `Editor/ImageViewer/ImageViewer.uss`

# ImageViewer — xem một ảnh PNG/JPG ở cỡ thật, phóng, kéo, kèm hộp khoanh

Cửa sổ Editor mở một file ảnh theo đường dẫn tuyệt đối, kể cả file ngoài `Assets/` mà Unity không import. Dùng khi một
tool khác vẽ ảnh nhỏ (thumbnail, ảnh trên form) và người xem cần thấy chi tiết: bấm ảnh nhỏ thì tool gọi `Open`.

## Ngữ cảnh đã chốt

| Mục | Chốt |
|---|---|
| Người dùng | developer, mở từ một tool Editor khác; không có menu riêng |
| Đầu vào | đường dẫn file PNG/JPG; tuỳ chọn danh sách hộp `Rect` tính bằng pixel ảnh, gốc trên-trái, và nhãn cùng thứ tự |
| Đầu ra | không ghi gì; chỉ xem |
| Bộ nhớ | đọc byte vào một `Texture2D` (`HideAndDontSave`), huỷ khi đóng cửa sổ, khi mở ảnh khác và trước domain reload; sau reload nạp lại từ đường dẫn đã lưu |
| Ranh giới | không biết gì về tool gọi nó: không từ vựng của dự án, không đọc file nào ngoài ảnh |

## Gọi

```csharp
using Horcrux.Editor.ImageViewer;

ImageViewerWindow.Open(path);                       // chỉ ảnh
ImageViewerWindow.Open(path, boxes, labels);        // boxes: IReadOnlyList<Rect> pixel ảnh, gốc trên-trái
```

Một cửa sổ dùng lại cho mọi lần gọi: lần gọi sau thay ảnh và hộp, về lại vừa khung.

## Thao tác

| Làm | Thấy |
|---|---|
| mở | ảnh vừa khung, giữa cửa sổ; thanh trên: tên file, `rộng×cao px`, phần trăm phóng |
| lăn chuột | phóng quanh con trỏ: pixel dưới con trỏ đứng yên; 2% tới 3200% |
| kéo chuột trái hoặc giữa | dời ảnh |
| **1:1** | mỗi pixel ảnh một pixel màn, giữ điểm giữa khung |
| **Vừa khung** | về lại vừa khung; đổi cỡ cửa sổ khi chưa phóng tay thì ảnh tự vừa lại |
| ảnh có hộp | viền vàng 2 px và nhãn nền tối ở góc trên-trái mỗi hộp, phóng theo ảnh |

Từ 200% trở lên ảnh vẽ không lọc (point) để thấy từng pixel.

## Kiểm

`Tests/EditMode/ImageViewMathTests.cs` kiểm phép tính phóng (`ImageViewMath`: vừa khung lấy cạnh chật hơn, phóng quanh con trỏ giữ nguyên pixel dưới nó) và dựng UI Toolkit theo `HorcruxTheme` (`Open_WithTempPngAndBoxes_BuildsThemedUIToolkitView`). Cảm giác lăn chuột/kéo pan trên ảnh lớn kiểm trực quan trên Editor.
