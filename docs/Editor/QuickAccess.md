# Quick Access Window

Code: `Editor/QuickAccess/`.

## Mở cửa sổ

Menu: **Horcrux > Quick Access**

---

## Bố cục

### Thanh công cụ (toolbar)

| Nút | Chức năng |
|---|---|
| **Add Group** | Tạo một group mới (mở sẵn khung `Edit` để đặt tên) |
| **Scene: \<tên\>** | Dropdown chọn loading scene từ **Build Settings** cho nút Play Game |

### Nút Play Game

1. Lưu scene đang mở
2. Mở loading scene đã chọn trong dropdown
3. Vào chế độ Play

Nút bị vô hiệu hóa khi chưa chọn loading scene.

### Groups

Các nhóm tự tạo để ghim (pin) shortcut tới asset và folder trong Project.

---

## Groups

### Các nút trên header

| Nút | Chức năng |
|---|---|
| **Tên group (foldout)** | Đóng / mở danh sách item (trạng thái lưu theo phiên trong `SessionState`) |
| **Edit** | Bật / tắt khung sửa tên group |
| **▲ / ▼** | Đổi thứ tự group |
| **Trash (đỏ)** | Xóa group (có hộp thoại xác nhận) |

### Chế độ Edit

Chứa ô **Title** (`DelayedTextField`): chỉ cập nhật tên và ghi file config khi nhấn Enter hoặc rời focus, không ghi đĩa theo từng phím gõ. Đổi tên group giữ nguyên trạng thái đóng/mở hiện tại.

### Danh sách item (Pinned)

Hiển thị lần lượt các asset rồi các folder đã ghim vào group. Folder ghim chỉ là tham chiếu (bấm để ping), không quét nội dung bên trong.

| Loại dòng | Hành động |
|---|---|
| **Asset** | **Ping** (highlight trong Project) · **Tên** (mở asset + focus Inspector) · **Remove** (gỡ khỏi group) |
| **Folder** | **Tên** (ping trong Project) · **Remove** (gỡ khỏi group) |
| **\<missing\>** | Hiện khi asset/folder đã bị xóa ngoài Project — các nút mở/ping bị vô hiệu hóa, nút **Remove** vẫn hoạt động để dọn entry |

---

## Kéo thả (Drag and Drop)

Kéo asset hoặc folder từ Project window vào bất kỳ group nào để ghim (viền hover màu vàng amber).
- Thả ra ngoài group sẽ bị từ chối.
- Item đã có trong group bị bỏ qua (không trùng lặp).

---

## Chiến lược cache và hiệu năng (`OnGUI`)

| Giai đoạn | Khi nào | Cách làm |
|---|---|---|
| Build scenes | `OnEnable` và `EditorBuildSettings.sceneListChanged` | Đọc tên bằng `Path.GetFileNameWithoutExtension` + kiểm tồn tại qua `AssetPathToGUID` (không `LoadAssetAtPath`) |
| Tên item & tiêu đề | `OnEnable`, `EditorApplication.projectChanged`, và mọi mutation trên `QuickAccessGroup` | Cache `List<string>` tái sử dụng buffer và `GUIContent` tiêu đề; `OnGUI` chỉ gán `.text` lên 1 `_itemLabel` dùng lại |
| Trạng thái foldout | Đọc `SessionState.GetBool` 1 lần/group khi nạp; ghi `SessionState.SetBool` chỉ khi giá trị đổi | Không gọi `SessionState` trong `OnGUI` khi trạng thái giữ nguyên |
| Bố cục & culling | `DrawGroupHeader` dùng 1 `GetControlRect`; `DrawGroupItems` dùng 1 `GUILayoutUtility.GetRect` cho cả danh sách rồi cắt `Rect` vẽ bằng `GUI.Button` | `EventType.Layout` thoát sớm ngay sau khi đặt chỗ `Rect`; các event khác chỉ vẽ những dòng nằm trong vùng nhìn thấy của `ScrollView` |
| Kỷ luật IMGUI | Mọi handler đổi cấu trúc UI gọi `GUIUtility.ExitGUI()`; hộp thoại xóa group chạy ngoài `BeginScrollView`/`BeginVertical`; không dùng `new EditorGUI.DisabledScope` trong vòng lặp | Tránh lệch control group và giảm cấp phát heap trong `OnGUI` |

---

## Cấu trúc file

| File | Vai trò |
|---|---|
| `QuickAccessWindow.cs` | `EditorWindow` — vẽ giao diện, culling theo scroll, kéo thả, lắng nghe `sceneListChanged` và `projectChanged` |
| `QuickAccessConfig.cs` | `ScriptableSingleton` — lưu `ProjectSettings/manhnd_sdk_QuickAccessConfig.asset` mỗi thay đổi hợp lý |
| `QuickAccessGroup.cs` | Lớp dữ liệu serializable — sở hữu `pinnedAssets`, `pinnedFolders`, mutation và cache hiển thị |

Config lưu tại: `ProjectSettings/manhnd_sdk_QuickAccessConfig.asset`
