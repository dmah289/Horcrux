# Quick Access Window

Code: `Editor/QuickAccess/`.

## Mở cửa sổ

Menu: **Horcrux > Quick Access**

Dựng bằng UI Toolkit trên `Editor/UI/` (`docs/Editor/EditorUI.md`), tối ưu cho panel dock dọc hẹp (tối thiểu `240×220px`), tự thích nghi Dark/Light theo skin Unity Editor, accent **Warm Amber**.

---

## Bố cục

### Thanh trên cùng (cố định)

| Nút | Chức năng |
|---|---|
| **+ Group** | Tạo một group mới (mở sẵn ô sửa tên và focus ngay) |
| **Scene: \<tên\> ▾** | Dropdown pill chọn loading scene từ **Build Settings** cho nút Play Game |

### Nút Play Game (Hero pill)

1. Lưu scene đang mở
2. Mở loading scene đã chọn trong dropdown
3. Vào chế độ Play

Nút dùng màu accent **Warm Amber**, tự vô hiệu hóa khi chưa chọn loading scene.

### Groups (Card bo tròn trong ScrollView)

Mỗi group là một card bo `12px` chứa các shortcut asset và folder đã ghim.

| Điều khiển trên header | Chức năng |
|---|---|
| **Vùng tiêu đề (chevron + tên + badge đếm)** | Đóng / mở danh sách item (lưu theo phiên trong `SessionState`) |
| **Edit (bút chì)** | Bật / tắt ô `TextField` (`isDelayed = true`) đổi tên group — chỉ lưu khi Enter hoặc rời focus, giữ nguyên trạng thái đóng/mở |
| **↑ / ↓** | Đổi thứ tự group |
| **Trash** | Xóa group (chỉ đổi đỏ khi hover; có hộp thoại xác nhận) |

### Danh sách item (Pinned)

Hiển thị lần lượt các asset rồi các folder đã ghim vào group; mỗi dòng có ô icon bo `6px` (`AssetPreview.GetMiniThumbnail`), tên cắt dấu `...` khi hẹp và nút hành động gọn bên phải. Folder ghim chỉ là tham chiếu, không quét nội dung bên trong.

| Loại dòng | Hành động |
|---|---|
| **Asset** | Bấm dòng để mở asset + focus Inspector · icon **Ping** highlight trong Project · icon **✕** gỡ khỏi group |
| **Folder** | Bấm dòng để ping trong Project · icon **✕** gỡ khỏi group |
| **\<missing\>** | Hiện khi asset/folder đã bị xóa ngoài Project — dòng và nút Ping bị vô hiệu hóa, icon **✕** vẫn hoạt động để dọn entry |

---

## Kéo thả (Drag and Drop)

Kéo asset hoặc folder từ Project window vào bất kỳ card group nào để ghim (card sáng viền và nền tint theo màu accent).
- Thả ra ngoài card bị từ chối.
- Item đã có trong group bị bỏ qua (không trùng lặp).

---

## Chiến lược cập nhật và hiệu năng

- **Retained mode (UI Toolkit):** không có `OnGUI`; ở trạng thái tĩnh không chạy code C# mỗi frame, hiệu ứng hover/active xử lý bằng CSS transition của USS.
- **Event-driven:** chỉ cập nhật header khi `EditorBuildSettings.sceneListChanged`, chỉ dựng lại danh sách card khi user thao tác hoặc `EditorApplication.projectChanged`.
- **Cache:** danh sách Build Settings đọc tên bằng `Path.GetFileNameWithoutExtension` + `AssetPathToGUID` (không `LoadAssetAtPath`); `QuickAccessGroup` cache tên item vào `List<string>` tái sử dụng và đọc `SessionState` một lần mỗi phiên.

---

## Cấu trúc file

| File | Vai trò |
|---|---|
| `QuickAccessWindow.cs` | `EditorWindow` (UI Toolkit `CreateGUI`) — thanh trên, hero Play, card group, kéo thả, lắng nghe `sceneListChanged` và `projectChanged` |
| `QuickAccess.uss` | Style bố cục riêng của Quick Access trên nền `Editor/UI/` |
| `QuickAccessConfig.cs` | `ScriptableSingleton` — lưu `ProjectSettings/manhnd_sdk_QuickAccessConfig.asset` mỗi thay đổi hợp lý |
| `QuickAccessGroup.cs` | Lớp dữ liệu serializable — sở hữu `pinnedAssets`, `pinnedFolders`, mutation và cache hiển thị |

Config lưu tại: `ProjectSettings/manhnd_sdk_QuickAccessConfig.asset`
