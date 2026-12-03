Code: `Editor/IosBuild/`

# IosBuild — sửa project Xcode sau khi Unity build iOS

Unity sinh lại `Info.plist` ở mỗi lần build, nên khóa thêm tay trong Xcode mất ở lần build sau. Các bước sửa project Xcode
chạy trong `IPostprocessBuildWithReport`, tự áp ở mọi lần build iOS, không cần thao tác Editor.

| File | Ghi gì | Vì |
|---|---|---|
| `ExportComplianceInfoPlist.cs` | `ITSAppUsesNonExemptEncryption = false` vào `Info.plist` | App Store Connect đọc khóa này khi xử lý bản upload; thiếu thì mỗi bản TestFlight phải trả lời export compliance bằng tay. Khóa không phụ thuộc phiên bản iOS |

**Bẫy**

- Khóa phải nằm trong `Info.plist` của app. Đặt trong `GoogleService-Info.plist` hay plist khác thì Apple không đọc.
- Giá trị `false` chỉ đúng khi game chỉ dùng HTTPS/TLS của hệ thống (SDK quảng cáo, analytics, IAP đều thuộc loại này).
  Dự án tự mã hoá dữ liệu bằng thuật toán riêng thì xoá file này khỏi dự án đó và khai export compliance trên App Store
  Connect.
- File bọc trong `#if UNITY_IOS`: chỉ compile khi target đang là iOS, nên `compile-check` trên target Android không bắt
  lỗi của nó.
