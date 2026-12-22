# Player Prefs Editor

Code: `Editor/PlayerPrefsEditor/`.

Tool xem, sửa, xoá `PlayerPrefs` trực tiếp từ Windows Registry, dựng trên hệ UI Toolkit dùng chung (`Editor/UI/`, preset `HorcruxAccent.Sky`, Dark/Light theo skin Editor).

Mở: **Horcrux → Player Prefs Editor**

---

## Kiến trúc

```
Editor/PlayerPrefsEditor/
├── IPlayerPrefsProvider.cs       — Contract đọc/ghi/xoá PlayerPrefs + dirty flag (cho phép mock trong test)
├── WindowsPlayerPrefsProvider.cs — Đọc/ghi Windows Registry, xử lý int, float (DWORD & QWORD), string (UTF-8)
├── PlayerPrefsPair.cs            — Struct Key/Value + PlayerPrefsValueType + FormatValue (InvariantCulture)
├── PlayerPrefsModel.cs           — Cache entry, lọc search, dirty tracking, parse & persist thuần C#
├── PlayerPrefsEditor.cs          — EditorWindow UI Toolkit (ListView ảo hoá DynamicHeight + chế độ gọn)
├── JsonEditWindow.cs             — Popup UI Toolkit xem/sửa JSON indented + validate 0-alloc
└── PlayerPrefsEditor.uss         — Style riêng của cửa sổ và popup trên token HorcruxTokens.uss
```

### Luồng dữ liệu

```
OnEnable / OnFocus / PlayModeChange / Refresh / Save / Delete
        │
        ▼
PlayerPrefsModel.Reload(markDirty: true)
        │  đọc Registry 1 lần khi isDirty
        ▼
WindowsPlayerPrefsProvider  ──►  _entries (PlayerPrefsEntry: ValueType, ValueText, IsJson)
                                 _keyToIndex (O(1) lookup)
                                 PurgeStaleDirtyEntries()
                                 RebuildFilter() ──► _filteredIndices (List<int> tái dùng)
        │
        ▼
ListView (DynamicHeight, makeItem/bindItem/unbindItem)
  ├── Gõ Value / Revert ──► cập nhật trực tiếp RowView đang bind + toolbar + status bar (0 rebuild cây)
  ├── Gõ Search         ──► RebuildFilter() + ListView.RefreshItems() (tái dùng row trong viewport)
  └── Trạng thái tĩnh   ──► retained mode, 0 code C# chạy
```

### Bố cục & thích ứng chiều rộng

- **Rộng (`>= 600px`):** bảng 4 cột (`Key | Type | Value | Actions`), nút JSON nằm cạnh ô Value để 3 nút `Save / Revert / Delete` thẳng hàng.
- **Hẹp (`< 600px`, class `.ppe-compact`):** ẩn tiêu đề cột, gập nhãn nút `Refresh` thành icon, mỗi dòng xếp 2 hàng (`[Key | Type]` trên, `[Value | JSON | Actions]` dưới), `minSize = 360×300`.

---

## Chỉnh sửa

Nhập trực tiếp vào ô Value. Khi giá trị khác bản gốc:

- Dòng bật viền trái cảnh báo (`.ppe-row--dirty`), nút `Save` sáng accent, `Revert` và `Save All / Revert All` được bật.
- **Save** — parse theo kiểu gốc (`CultureInfo.InvariantCulture`) rồi ghi qua `IPlayerPrefsProvider`. Parse sai thì giữ dirty, không ghi, in `Debug.LogWarning`.
- **Revert** — trả ô Value về giá trị gốc tại chỗ, không rebuild danh sách.
- **String dài** — `TextField` bật `multiline`, word-wrap, giới hạn chiều cao `126px` (~7 dòng) và tự bật thanh cuộn dọc bên trong ô.

---

## JSON Editor

Dòng `string` có giá trị JSON hợp lệ (`JsonEditWindow.IsJsonLike` — kiểm 0 cấp phát ngoặc `{} / []` khớp cặp, chuỗi/escape đóng đủ, không có ký tự thừa sau ngoặc đóng) hiện nút **Edit JSON** cạnh ô Value.

Nhấn mở popup `JsonEditWindow` (chỉ 1 popup cùng lúc):

- Hiển thị JSON dạng indented (4 spaces, font monospace), badge `Valid JSON` / `Invalid JSON` cập nhật tức thì khi gõ (không gọi `MinifyJson` mỗi phím).
- JSON hỏng → hiện banner cảnh báo + disable nút `Save`.
- **Save** — nén compact (`MinifyJson`) và điền lại vào dòng chính ở trạng thái dirty (chưa ghi Registry).
- **Cancel** — đóng popup, không đổi gì.

---

## Xoá & Tìm kiếm

- **Delete** trên từng dòng — xoá ngay không hỏi xác nhận.
- **Delete All** — có hộp thoại xác nhận; khi đang lọc search, cảnh báo rõ sẽ xoá **toàn bộ** entry.
- **Search** — thanh tìm kiếm pill lọc tức thì theo `Key`, `Value`, `Type` (không phân biệt hoa thường); nút `✕` chỉ hiện khi có nội dung.
- **Status bar** — đáy cửa sổ hiển thị `N entries` (hoặc `M / N entries`) và badge `K modified` khi có thay đổi chưa lưu; chỉ tạo chuỗi mới khi số thay đổi.

---

## Kiểm thử & Lưu ý

- Test EditMode (`Tests/EditMode/PlayerPrefsEditorTests.cs`) dùng mock `IPlayerPrefsProvider` trong bộ nhớ, không đọc/ghi Registry thật của máy.
- `WindowsPlayerPrefsProvider` xử lý cả float lưu dạng `REG_DWORD` (`int`) lẫn `REG_QWORD` (`long`) trong Registry Unity 6 và cắt byte `\0` trước `Encoding.UTF8.GetString` để tránh cấp phát chuỗi phụ.
- **Không tạo key mới**, **không Undo** sau khi Save/Delete, **chỉ hỗ trợ Windows** (nền tảng khác hiện banner cảnh báo).
