# build-size — kinh nghiệm

### Gói thử chứa font UniText nhỏ bất thường, như thể font không có trong đó
`2026-12` · vấp 1 · đã đo · đúng với UniText 3.42 trên Android, gói dựng thử để đo font
**Thấy:** dựng gói chỉ có một bộ font bằng `BuildPipeline.BuildAssetBundles` ra 3,8 KB, không lỗi; cùng bộ font dựng bằng `CompatibilityBuildPipeline` của Scriptable Build Pipeline ra 64 KB. **Vì:** asset font không mang byte font; gói UniText nhét byte đó vào lúc build qua bước gắn vào Scriptable Build Pipeline (đường Addressables dùng), và qua bước riêng cho phần của Player. Đường dựng cũ không chạy bước nào.
**Làm:** đo bằng `AssetBuildSize.BundleBytes` (`docs/Editor/BuildSize.md`), không tự dựng gói thử. Số cuối vẫn là hai gói build trước và sau (`build-size`); hai gói đó build sạch, vì build dùng lại nội dung cũ mà không báo đã đóng gì thì UniText đóng mọi font, kèm cảnh báo *"A clean build restores the minimal payload"* (đọc mã gói).

### Asset nặng đã dời vào bundle mà build vẫn mang thêm một bản
`2026-12` · vấp 1 · đã đo · đúng với scene trong Build Settings, `Resources/` hay Preloaded Assets trỏ tới một asset dùng chung cả game
**Thấy:** thêm font cho vài ngôn ngữ vào bộ font chung nằm trong bundle; build tăng gấp đôi cỡ font. **Vì:** một dòng chữ ở scene boot trỏ bộ font đó, và Player đóng trọn mọi thứ scene của nó trỏ tới, qua cả ô dự phòng của asset.
**Làm:** `AssetBuildSize.PulledIntoPlayer(<asset nặng>)` chỉ ra gốc kéo vào. Nơi đó chỉ cần một phần nhỏ thì cho nó asset riêng cắt vừa đủ (font chỉ giữ chữ của vài câu: vài KB thay cho hơn 1 MB), không trỏ sang bản lớn qua ô dự phòng; viết câu hỏi đó thành test để lần sau kéo nhầm thì đỏ.
