# Editor UI Kit (UI Toolkit)

Code: `Editor/UI/`.

Hệ thống thiết kế dùng chung cho các cửa sổ Editor của Horcrux xây trên Unity UI Toolkit: bo tròn phân tầng (canvas → card → row → pill), tự thích nghi Dark/Light theo `EditorGUIUtility.isProSkin`, màu accent mặc định **Warm Amber** và cho phép mỗi cửa sổ đổi accent riêng.

## Dùng trong một `EditorWindow`

```csharp
private static StyleSheet _sheet;

private void CreateGUI()
{
    HorcruxTheme.Apply(rootVisualElement); // hoặc HorcruxAccent.Coral / Emerald / Sky / Violet
    _sheet ??= HorcruxTheme.LoadRelativeStyleSheet("MyWindow.uss");
    if (_sheet != null) rootVisualElement.styleSheets.Add(_sheet);
}
```

- `HorcruxTheme.Apply(root, accent)` nạp và cache `Styles/HorcruxTokens.uss` + `Styles/HorcruxComponents.uss`, gắn class `.hx-root`, `.hx-dark`/`.hx-light` theo skin Editor và preset accent.
- `HorcruxTheme.SetAccent(root, accent)` đổi preset accent lúc runtime.
- `HorcruxTheme.ApplySkin(root, isDark)` ép Dark/Light (hữu ích khi kiểm giao diện hai chế độ).
- `HorcruxTheme.LoadRelativeStyleSheet(relativePath)` nạp `.uss` tương đối theo `[CallerFilePath]`, không hardcode `Assets/Horcrux/...`.
- `HorcruxTheme.LoadIcon(iconName)` tra và cache `Texture2D` từ `EditorGUIUtility.FindTexture`.

### Đổi màu accent ngoài preset

Gắn thêm `.uss` của cửa sổ sau `HorcruxTheme.Apply` và ghi đè 6 biến trên `.hx-root`:
`--hx-accent`, `--hx-accent-hover`, `--hx-accent-active`, `--hx-accent-text`, `--hx-accent-soft`, `--hx-accent-border`.

## Token chính (`Styles/HorcruxTokens.uss`)

| Nhóm | Biến |
|---|---|
| Bề mặt | `--hx-bg-canvas`, `--hx-bg-card`, `--hx-bg-surface`, `--hx-bg-hover`, `--hx-bg-active`, `--hx-bg-inset` |
| Viền | `--hx-border-subtle`, `--hx-border-strong` |
| Chữ | `--hx-text-primary`, `--hx-text-secondary`, `--hx-text-muted` |
| Nhấn & ngữ nghĩa | `--hx-accent*`, `--hx-danger`, `--hx-danger-soft`, `--hx-danger-border`, `--hx-success`, `--hx-success-soft`, `--hx-warning`, `--hx-warning-soft`, `--hx-warning-border`, `--hx-info`, `--hx-info-soft`, `--hx-violet`, `--hx-violet-soft` |
| Bo góc | `--hx-radius-card` (`12px`), `--hx-radius-md` (`8px`), `--hx-radius-sm` (`6px`), `--hx-radius-pill` (`13px` — khớp nửa chiều cao nút `26px`, tránh méo ellipse trên UI Toolkit) |

## Factory sẵn có (`HorcruxControls`)

| Hàm | Tạo gì |
|---|---|
| `CreatePillButton` | Nút pill phụ, chính (`primary: true` dùng `--hx-accent`), hoặc nguy hiểm (`danger: true` chỉ đổi đỏ khi hover), hỗ trợ icon |
| `CreateDropdownPill` | Nút pill có mũi tên `▾`, trả `(Button, Label)` để cập nhật nhãn tại chỗ |
| `CreateIconButton` | Nút icon tròn `26×26px` (icon `16×16`), `danger: true` chỉ đổi đỏ khi hover |
| `CreateBadge` | Pill nhỏ gọn (`.hx-badge`), hỗ trợ modifier màu `.hx-badge--accent/info/success/warning/violet` |
| `CreateEmptyHint` | Khung gợi ý trạng thái rỗng (`.hx-empty-hint`) |
| `CreateDelayedTextField` | `TextField` bo tròn `isDelayed = true`, chỉ phát callback khi Enter hoặc blur |
| `CreateSearchField` | Thanh tìm kiếm dạng pill (`.hx-search`) có icon kính lúp, placeholder và nút xoá tự ẩn/hiện, trả `(VisualElement, TextField)` |
| `CreateNotice` | Khung thông báo/cảnh báo bo tròn (`.hx-notice`, `.hx-notice--warning`) thay `HelpBox` |
| `CreateStatusBar` | Thanh trạng thái đáy cửa sổ (`.hx-statusbar`), trả `(VisualElement, Label)` |
