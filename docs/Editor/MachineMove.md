Code: `Editor/MachineMove/Tools~/machine_move.py`

# MachineMove — chuyển dự án sang máy khác, kể cả thứ git không mang

Git mang code, tài liệu, luật; máy mới vẫn thiếu thứ git bỏ qua hay chưa track (mô hình đã tải, dữ liệu sinh ra, ảnh chụp,
cache dựng lâu) và memory máy của agent. `scan` liệt kê cả hai, `pack` gói thứ cần mang thành zip kèm sha256, `unpack` ở
máy kia kiểm từng zip rồi bung mà không ghi đè file nào khác nội dung.

## Ngữ cảnh đã chốt

| Mục | Chốt |
|---|---|
| Người dùng | agent dọn dự án trước khi developer đổi máy, và dựng máy mới theo ghi chú bàn giao (`Agent/SETUP.md` › Chuyển sang máy khác) |
| Đầu vào | gốc dự án (thư mục cha gần nhất có `ProjectSettings/`, `Assets/`) · `move.json` của dự án kê gói nào lấy glob nào · thư mục zip đã tải về |
| Đầu ra | `<tên gói>.zip` + `manifest.json` (sha256, số file, số byte, nguồn, vì sao cần); máy mới: file bung đúng chỗ, mỗi gói một dòng `ok n/n` |
| Ranh giới | không tải lên đâu, không tự chọn thứ cần mang; chỉ bung file chưa có hay có mà giống hệt |
| Chỗ đặt | `Editor/MachineMove/Tools~/`; cần Python 3, `git` cho `scan`; không có C# |

**Cố ý KHÔNG làm**

| Không làm | Vì |
|---|---|
| Gói `Library/`, `obj/`, worktree tạm | Unity, IDE, git dựng lại được; gói vào tốn cả GB và lệch bản Unity |
| Tự chép memory máy | memory máy đúng cho máy cũ; luật, bài học trong đó phải vào repo, sự thật của máy thì máy mới tự ghi (`lessons`) |
| Ghi đè file khác nội dung | máy mới có thể đã có bản mới hơn; đỏ để người dựng máy chọn |

## Lệnh

```bash
python -X utf8 -I "<horcrux>/Editor/MachineMove/Tools~/machine_move.py" scan   [--min-mb 1]
python -X utf8 -I "<horcrux>/Editor/MachineMove/Tools~/machine_move.py" pack   --config <move.json> --out <thư mục>
python -X utf8 -I "<horcrux>/Editor/MachineMove/Tools~/machine_move.py" verify --from <thư mục>
python -X utf8 -I "<horcrux>/Editor/MachineMove/Tools~/machine_move.py" unpack --from <thư mục>
python -X utf8 -I "<horcrux>/Editor/MachineMove/Tools~/machine_move.py" selftest
```

`--root <dự án>` thay gốc tự tìm (`scan`, `pack`, `unpack`). Mã thoát: 0 sạch · 1 zip sai sha256, file khác nội dung, thiếu
file · 2 dùng sai.

```json
{"items": [
  {"name": "models", "paths": ["Tools~/models"], "why": "mô hình đã kiểm sha256; khỏi tải lại"},
  {"name": "captures", "paths": ["Captures/*/raw~"], "why": "ảnh chụp, trang đã tải"}
]}
```

`paths` là glob tính từ gốc dự án; thư mục khớp thì lấy mọi file bên dưới, bỏ `.git`, `__pycache__`. Ảnh, video, mô hình,
zip ghi không nén. Gói không khớp file nào thì bỏ qua và in ra.

## Đọc kết quả

| Thấy gì | Nghĩa là | Làm gì |
|---|---|---|
| `scan` dòng `bỏ qua`, `chưa track` lớn | thứ git không mang | đưa vào `move.json` nếu máy mới cần và không dựng lại được |
| `scan` memory máy có file ngoài sự thật của máy | luật, bài học nằm ở nơi máy khác không đọc | dời vào repo theo `lessons` trước khi chuyển |
| `scan` cấu hình máy Antigravity (`~/.gemini/`) | rule máy, tên server MCP (không in bí mật) và tên plugin cục bộ | luật dự án dời vào repo; cài lại MCP/plugin trên máy mới theo `Agent/SETUP.md` |
| `verify` `sai sha256 X` | zip hỏng khi tải lên, tải về | tải lại riêng zip đó |
| `unpack` `ĐỎ … khác nội dung` | máy này đã có file cùng đường dẫn khác nội dung (so CRC, không chỉ cỡ); gói đó không bung | so hai bản, xoá bản thừa rồi chạy lại |
| `unpack` `đường dẫn ra ngoài gốc` | zip có tên `..` hay tuyệt đối | không bung; zip không phải do `pack` tạo |

## Nghiệm thu

`selftest` 17/17: gói, bỏ mục không có, bung, chạy lại không đổi, file cùng cỡ khác nội dung đỏ và không bị ghi đè, zip
hỏng đỏ ở `verify` và `unpack`, tên `..` không thoát gốc, config tên sai bị từ chối, quét cấu hình máy Antigravity (chỉ in tên server MCP, không lộ bí mật). Dự án thật: 6 gói 1,07 GB tạo bằng bản
tiền thân của tool `verify` khớp sha256; `unpack` trên chính máy cũ ra `ok` năm gói và đỏ đúng gói đồ thị đã dựng lại sau
khi gói (11 file khác nội dung).
