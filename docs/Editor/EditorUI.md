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
- `HorcruxTheme.CheckerboardTexture` trả `Texture2D` caro trung tính `512×512` (ô `8×8`, đã cache) cho nền ảnh có kênh alpha (`.hx-checkerboard`), vẽ bằng 1 quad không lặp để tránh cấp phát mesh mỗi repaint.

### Đổi màu accent ngoài preset

Gắn thêm `.uss` của cửa sổ sau `HorcruxTheme.Apply` và ghi đè 6 biến trên `.hx-root`:
`--hx-accent`, `--hx-accent-hover`, `--hx-accent-active`, `--hx-accent-text`, `--hx-accent-soft`, `--hx-accent-border`.

## Token chính (`Styles/HorcruxTokens.uss`)

| Nhóm | Biến |
|---|---|
| Bề mặt | `--hx-bg-canvas`, `--hx-bg-card`, `--hx-bg-surface`, `--hx-bg-hover`, `--hx-bg-active`, `--hx-bg-inset` |
| Viền | `--hx-border-subtle`, `--hx-border-strong` |
| Chữ | `--hx-text-primary`, `--hx-text-secondary`, `--hx-text-muted` |
| Nhấn & ngữ nghĩa | `--hx-accent*`, `--hx-danger`, `--hx-danger-soft`, `--hx-danger-border`, `--hx-success`, `--hx-success-soft`, `--hx-success-border`, `--hx-warning`, `--hx-warning-soft`, `--hx-warning-border`, `--hx-info`, `--hx-info-soft`, `--hx-info-border`, `--hx-violet`, `--hx-violet-soft` |
| Bo góc | `--hx-radius-card` (`12px`), `--hx-radius-md` (`8px`), `--hx-radius-sm` (`6px`), `--hx-radius-pill` (`13px` — khớp nửa chiều cao nút `26px`, tránh méo ellipse trên UI Toolkit) |

## Factory sẵn có (`HorcruxControls`)

| Hàm | Tạo gì |
|---|---|
| `CreatePillButton` | Nút pill phụ, chính (`primary: true` dùng `--hx-accent`), hoặc nguy hiểm (`danger: true` chỉ đổi đỏ khi hover), hỗ trợ icon |
| `CreateDropdownPill` | Nút pill có mũi tên `▾`, trả `(Button, Label)` để cập nhật nhãn tại chỗ |
| `CreateIconButton` | Nút icon tròn `26×26px` (icon `16×16`), `danger: true` chỉ đổi đỏ khi hover |
| `CreateBadge` | Pill nhỏ gọn (`.hx-badge`), hỗ trợ modifier màu `.hx-badge--accent/info/success/warning/violet/danger` |
| `CreateEmptyHint` | Khung gợi ý trạng thái rỗng (`.hx-empty-hint`) |
| `CreateTextField` / `CreateDelayedTextField` | `TextField` bo tròn (`.hx-field`), bản delayed chỉ phát callback khi Enter hoặc blur |
| `CreateMultilineField` | `TextField` nhiều dòng bo tròn (`.hx-textarea`) cho lý do, ghi chú, danh sách nhiều dòng |
| `CreateSearchField` | Thanh tìm kiếm dạng pill (`.hx-search`) có icon kính lúp, placeholder và nút xoá tự ẩn/hiện, trả `(VisualElement, TextField)` |
| `CreateNotice` / `SetNoticeTone` | Khung thông báo bo tròn (`.hx-notice`) theo `HorcruxNoticeTone` (`Neutral`, `Info`, `Warning`, `Error`, `Success`) thay `HelpBox` |
| `CreateSegmentedControl` / `SetSegmentedState` | Nhóm nút chuyển đổi/tab dạng pill lồng trong khay `.hx-segmented`, hỗ trợ trạng thái `--active`, `--success`, `--danger` |
| `CreateFoldoutCard` | Card gập/mở (`.hx-card` + `.hx-foldout__bar`/`__header`/`__body`), nhận tuỳ chọn `trailing` (nhóm nút hành động cuối hàng không kích hoạt gập/mở), trả `(Card, Header, Title, Body, SetExpanded)` |
| `CreateSectionTitle` / `CreateFieldLabel` | Tiêu đề mục (`.hx-section-title`) và nhãn trường (`.hx-field-label`) |
| `CreateStatusBar` | Thanh trạng thái đáy cửa sổ (`.hx-statusbar`), trả `(VisualElement, Label)` |

Ngoài factory, `HorcruxComponents.uss` chuẩn hoá thêm `.hx-list` (scrollbar mảnh đồng bộ `.hx-scroll` cho `ListView`), `.hx-popup` (cho `PopupField<string>` đủ tương phản cả Dark/Light), `.hx-toggle` (cho `Toggle`) và `.hx-checkerboard` (nền caro `512×512` ô `8×8`, 0 cấp phát mỗi repaint).
