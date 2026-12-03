Code: `Editor/IosBuild/`

# IosBuild — sửa project Xcode sau khi Unity build iOS

Unity sinh lại `Info.plist` ở mỗi lần build, nên khóa thêm tay trong Xcode mất ở lần build sau. Các bước sửa project Xcode
chạy trong `IPostprocessBuildWithReport`, tự áp ở mọi lần build iOS, không cần thao tác Editor.

| File | Ghi gì | Vì |
|---|---|---|
| `ExportComplianceInfoPlist.cs` | `ITSAppUsesNonExemptEncryption = false` vào `Info.plist` | App Store Connect đọc khóa này khi xử lý bản upload; thiếu thì mỗi bản TestFlight phải trả lời export compliance bằng tay. Khóa không phụ thuộc phiên bản iOS |

**Hình dạng một bước:** `OnPostprocessBuild` chỉ lọc nền tảng rồi gọi `internal static void Apply(string xcodeProjectPath)`;
mọi thao tác nằm trong `Apply`. `BuildReport` chỉ Unity tạo được, nên tách thế này thì `xcode_dryrun.py` chạy được bước ngoài
Unity. Bước mới giữ hình dạng này và phải chạy lặp lại an toàn: build iOS chọn *Append* ghi vào thư mục cũ, nơi file có
thể còn phần bước đã ghi ở lần trước (chưa kiểm trên Mac Unity giữ lại những khóa nào).

**Bẫy**

- Khóa phải nằm trong `Info.plist` ở gốc thư mục build: target app đọc `INFOPLIST_FILE = Info.plist`.
  `UnityFramework/Info.plist` là của framework; `GoogleService-Info.plist` hay plist khác Apple không đọc.
- Giá trị `false` chỉ đúng khi game chỉ dùng HTTPS/TLS của hệ thống (SDK quảng cáo, analytics, IAP đều thuộc loại này).
  Dự án tự mã hoá dữ liệu bằng thuật toán riêng thì xoá file này khỏi dự án đó và khai export compliance trên App Store
  Connect.
- File bọc trong `#if UNITY_IOS`: chỉ compile khi target đang là iOS, nên `verify.sh` trên target Android không bắt lỗi của
  nó. Kiểm bằng `define_check.py --platform ios --csproj com.horcrux.editor.csproj` (`CompileCheck.md` › `define_check.py`).

## Chạy thử ngoài Mac — `xcode_dryrun.py`

Chạy các bước trên bản sao `Info.plist`, `UnityFramework/Info.plist`, `Unity-iPhone.xcodeproj/project.pbxproj` lấy từ
`PlaybackEngines/iOSSupport/Trampoline/` của bản Unity, hai lần, rồi in khóa plist và dòng pbxproj đã đổi. Biên dịch bằng csc
đi kèm Unity, chạy bằng `MonoBleedingEdge/bin/mono.exe` của Unity; chỉ cần iOS Build Support đã cài. Mã thoát 1 khi biên
dịch, chạy lỗi, hoặc lần hai còn đổi.

```bash
python -X utf8 -I "<horcrux>/Editor/IosBuild/Tools~/xcode_dryrun.py" [--step <TênClass> ...] [--set KEY=VALUE ...] \
  [--keep <thư mục>] [--project <gốc>] [--unity <…/Editor/Data>]
```

| Cờ | Nghĩa |
|---|---|
| `--step` | class bước, không namespace; bỏ trống thì chạy mọi class có `Apply(string)` theo tên |
| `--set` | đặt khóa gốc `Info.plist` trước khi chạy (`true`, `false`, chuỗi) — giả lập plugin khác đã ghi khóa đó |
| `--keep` | chép project Xcode sau khi chạy ra thư mục này để mở xem |
| `--unity` | thư mục `Editor/Data`; mặc định lấy từ `HintPath` của csproj ở gốc project |

| Thấy | Nghĩa |
|---|---|
| `Info.plist  + KEY = …` · `~ KEY: a → b` · `- KEY` | khóa thêm, đổi, xoá so với mẫu; khóa lồng in theo đường `a.b[0].c` |
| `project.pbxproj  + <dòng>` | dòng pbxproj thêm hay bớt |
| `chạy lần hai: ĐỔI — bước không lặp lại an toàn` + dòng đổi | bước ghi thêm mỗi lần chạy (mảng `AddDict` không kiểm trùng): build Append sẽ nhân đôi mục |
| `MISSING X (available: …)` | không có class X có `Apply(string)` |

Mẫu Trampoline là project trước mọi bước post-process của Unity và plugin khác (AppLovin, Firebase, Adjust), nên dry-run
chứng minh bước tự nó đúng; tương tác với plugin khác chỉ giả lập được bằng `--set`, còn lại kiểm trên bản build thật.

**Nghiệm thu** (6000.0.73f1): `ExportComplianceInfoPlist` → `+ ITSAppUsesNonExemptEncryption = False`, lần hai không đổi ·
`--set ITSAppUsesNonExemptEncryption=true` → `~ True → False` · một bước giả `AddDict` vào `SKAdNetworkItems` → lần hai
`ĐỔI` với `SKAdNetworkItems[1]`, mã 1.

## Soát trước bản iOS đầu của dự án đang chỉ build Android

Cấu hình iOS thường để trống mà không gì báo cho tới lúc build, upload hay chạy trên máy. Soát:

| Chỗ | Tìm gì |
|---|---|
| asset cấu hình SDK (quảng cáo, attribution, IAP, remote config) | trường theo nền tảng (`ios…`, `iOS…`, `appleAppId`) còn rỗng: ad unit, app token, product id |
| Player Settings › iOS | bundle id (có thể khác Android) · Target minimum iOS Version ≥ mức `@available` cao nhất trong plugin native `Assets/Plugins/iOS/` mà code gọi không rẽ nhánh · icon iOS |
| Firebase | `GoogleService-Info.plist` có `BUNDLE_ID` khớp bundle iOS; app iOS có thể nằm ở project Firebase khác Android |
| ATT | SDK attribution có bật chờ consent không; có `NSUserTrackingUsageDescription` khi SDK nào xin quyền theo dõi |
| export compliance | bước `ExportComplianceInfoPlist` ở trên |
| máy build | iOS Build Support cùng bản Unity; CocoaPods trên Mac khi dự án dùng External Dependency Manager |
