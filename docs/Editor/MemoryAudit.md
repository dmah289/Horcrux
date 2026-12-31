Code: `Editor/MemoryAudit/Tools~/memory_audit.py`

# MemoryAudit — RAM của máy đi đâu, lệnh nào làm Windows rò bộ nhớ nhân

RAM cạn mà cộng mọi tiến trình trong Task Manager vẫn thiếu thì phần thiếu nằm ở nhân Windows. Tool chia RAM ra từng phần,
chỉ ra nhãn bộ nhớ nhân đang phình, đo một lệnh có gây rò không, và tìm môi trường Python sẽ rò vì nguồn đã biết.

**Pool** là vùng nhớ nhân và driver xin từng **khối**; loại *non-paged* luôn nằm trong RAM. Mỗi khối mang **nhãn** bốn ký tự
nói nơi nào trong nhân xin nó. Khối xin mà không trả là rò: không tiến trình nào giữ, chỉ khởi động lại máy mới lấy lại được.

## Ngữ cảnh đã chốt

| Mục | Chốt |
|---|---|
| Người dùng | agent khi developer báo máy hết RAM, khi vừa dựng môi trường Python, khi Windows hay app agent lên bản mới |
| Đầu vào | không gì (`report`, `repro`) · một lệnh chạy lặp được (`leak`) · thư mục cần quét (`scan`) |
| Đầu ra | số đo kèm phán quyết; mã thoát 0 sạch, 1 thấy rò hay chỗ sẽ rò, 2 dùng sai, chưa kết luận được, hay lệnh được đo tự nó hỏng |
| Ranh giới | không sửa môi trường, không dừng tiến trình, không giải phóng được phần đã rò; `leak`, `repro` tạo rồi gỡ một thư mục trong `AppData` |
| Chỗ đặt | `Editor/MemoryAudit/Tools~/`; Windows x64, Python 3.10+, chỉ thư viện chuẩn, không cần quyền quản trị; không có C# |

**Quyết định trái trực giác**

| Chỗ | Vì |
|---|---|
| Đếm số khối đang sống của từng nhãn, không đo tổng pool | tổng pool lên xuống vài MB vì việc khác của máy, một lần mở Python rò chỉ 74 KB: đọc tổng từng cho hai kết luận sai ngược nhau |
| `leak` chạy ba vòng với số lần khác nhau (1, 2, 1), kèm lượt đối chứng (máy nghỉ, không chạy lệnh) và lượt chờ cuối | rò do lệnh thì tăng đúng theo số lần chạy và không trả lại; cache đầy dần, việc khác của máy thì không |
| Máy đang tự tăng một nhãn nhiều hơn lệnh thì thoát 2, không báo sạch | bản đầu bỏ im lặng nhãn bị nhiễu: một nguồn rò khác chạy cùng lúc làm lệnh rò 80 khối thành "sạch" |
| `repro` dựng lại nguồn rò đã biết cạnh hai chỗ không rò | chỗ rò chứng tỏ phép đo bắt được, chỗ sạch chứng tỏ nó không báo bừa; hết rò thì biết lúc nào gỡ cách né |
| `repro` sạch ở Terminal vẫn thoát 2 | cùng một lệnh rò khi app mở, sạch khi Terminal mở: đo sai chỗ mà báo "hết rò" là gỡ nhầm cách né |
| `scan` đi hết độ sâu, theo cả thư mục nối trỏ tới thư mục nối, và đọc cả `python.exe` của môi trường | quét vài tầng từng sót một môi trường nằm sâu; `python.exe` uv đặt trong môi trường ghi cứng đường tới Python gốc, sửa tay dòng `home` thì vẫn rò |

## Dùng

```bash
python -X utf8 -I "<horcrux>/Editor/MemoryAudit/Tools~/memory_audit.py" report [--top 8] [--tag <nhãn>]
python -X utf8 -I "<horcrux>/Editor/MemoryAudit/Tools~/memory_audit.py" leak [--runs 10] -- <lệnh> [tham số]
python -X utf8 -I "<horcrux>/Editor/MemoryAudit/Tools~/memory_audit.py" repro
python -X utf8 -I "<horcrux>/Editor/MemoryAudit/Tools~/memory_audit.py" scan [<thư mục> ...]
python -X utf8 -I "<horcrux>/Editor/MemoryAudit/Tools~/memory_audit.py" selftest
```

Chạy `leak`, `repro` từ đúng app đang nghi, lúc máy ít việc. `leak` chạy lệnh `4 × runs + 1` lần: lệnh dài thì `--runs 1`, lệnh
ghi dữ liệu thì không đưa vào. Trong Git Bash, đối số mở đầu bằng `/` bị đổi thành đường dẫn: đặt `MSYS_NO_PATHCONV=1` trước
lệnh, rồi đọc dòng `đo lệnh:` xem đúng lệnh cần đo chưa. `scan` không tham số quét thư mục hiện tại và `AppData`, chừng 5 giây
cho 90.000 thư mục.

## Dò chỗ mất RAM

1. **Chia phần trước, tối ưu sau.** `report`: phần lớn ở tiến trình thì xử lý tiến trình đó; ở pool non-paged thì tối ưu
   tiến trình không lấy lại được gì, đi tiếp bước 2; ở *còn lại* thì là driver hay vùng nhớ dùng chung (GPU, máy ảo), tool
   này không chia nhỏ hơn.
2. **Nhãn thuộc driver nào:** `findstr /m /l <nhãn> C:\Windows\System32\drivers\*.sys` (PowerShell hay cmd). Ra một, hai file thì
   là driver đó. Không ra file nào (nhãn của chính nhân) hay ra hàng chục file thì bỏ bước này: bước 3 không cần tên driver.
3. **Tìm lệnh gây ra:** `leak` trên các lệnh máy chạy nhiều nhất trong ngày (Python của dự án, `git`, một ca test, một lượt gọi
   công cụ). Không lệnh nào rò thì xem lại mình có đang chạy từ đúng app không.
4. **Tách điều kiện:** giữ nguyên lệnh, mỗi lần đổi một thứ: đường thật thay cho đường qua thư mục nối, thư mục khác, app mở
   khác. Một lượt sạch chỉ loại đúng tổ hợp vừa thử: thư mục nối đặt ngoài `AppData` ra 0 không có nghĩa thư mục nối vô can.
5. **Cắt nguồn rồi đo lại hai lần:** `leak` trên lệnh cũ phải sạch, và số khối ở `report --tag <nhãn>` phải đứng yên qua một
   quãng làm việc thật. RAM đã mất chỉ về khi khởi động lại máy.
6. **Ghi lại** phiên bản Windows, app và cách dựng lại; dựng lại được bằng vài dòng thì thêm vào `repro`.

## Nguồn rò đã biết: thư mục nối trong `AppData`, mở từ app đóng gói

App cài dạng MSIX chuyển hướng `AppData` của mọi tiến trình nó mở sang `AppData\Local\Packages\<app>\LocalCache`. Tiến trình
như vậy chạm một file qua thư mục nối (junction) nằm trong `AppData\Roaming` hay `AppData\Local` thì `ntfs.sys` giữ lại khối
nhãn `NtFC`, ~340 byte mỗi khối, tới khi khởi động lại máy. Cơ chế trong nhân chưa rõ; các số dưới là đo.

| Chạm gì (Windows 10.0.26300.10251, Claude desktop 20.3155.2.0, 2026-12) | Khối mỗi lần |
|---|---|
| mở, hỏi file có không, `stat`, kể cả file không tồn tại, qua thư mục nối trong `Roaming`, `Local` | 1–2 |
| mở Python 3.14 của uv qua thư mục nối `cpython-3.14-…` trong `Roaming` | 216–218 (74 KB) |
| nạp `torch` trong một môi trường dựng như vậy | 2.116 |
| cùng các việc đó qua đường thật, hay thư mục nối ở `Local\Temp`, ở thư mục người dùng | 0 |
| thư mục thường trong `Roaming` | 0 |
| cùng lệnh mở từ Terminal, `AppData` không bị chuyển hướng | 0 |

Sau 77 giờ làm việc với agent: 104 triệu khối, 34,9 GB trên máy 64 GB. Symlink chưa đo; `scan` tính như thư mục nối.

**Né:**

- **Dựng môi trường uv bằng đủ số bản vá:** `uv venv --python 3.14.8`, không phải `--python 3.14`. Ghi thiếu số thì uv trỏ môi
  trường vào thư mục nối theo phiên bản nhỏ.
- **Môi trường đã dựng:** `uv venv --allow-existing --python <đủ số> <môi trường>`, giữ nguyên gói đã cài. Sửa tay `pyvenv.cfg`
  không đủ.
- **Dời Python của uv ra ngoài `AppData`:** đặt biến môi trường `UV_PYTHON_INSTALL_DIR`, có hiệu lực với app mở sau đó. Môi
  trường cũ vẫn trỏ chỗ cũ: dựng lại rồi mới xoá.
- **Thư mục nối tạm của script** đặt ở thư mục tạm của máy (`tempfile`), không ở chỗ khác trong `AppData`.
- Xong thì `scan` phải ra 0 chỗ.

Windows hay app lên bản mới thì chạy `repro` từ trong app: hết rò thì bỏ mục này, `repro`, `scan`, và khối bài học ở
`Agent/Memory/workflow.md`; giữ `report`, `leak`.

## Đọc kết quả

| Thấy gì | Nghĩa là | Làm gì |
|---|---|---|
| `report` `RÒ: pool non-paged …` | trên 2 GB; máy đang tốt giữ dưới 1 GB | bước 2 của Dò chỗ mất RAM |
| `report` pool non-paged 1–2 GB | có thể là rò mới bắt đầu, có thể là driver của máy đó | xem lại sau một giờ làm việc: nhãn lớn nhất còn tăng đều thì là rò |
| `report` *còn lại* lớn | driver, GPU, vùng nhớ dùng chung | tắt từng app nặng, xem số giảm |
| `leak` `RÒ` kèm KB mỗi lần chạy | nhãn tăng đều theo số lần chạy, không trả lại | nhân với số lần chạy một ngày để biết có đáng không |
| `leak` `nhỏ` | tăng đều nhưng dưới 256 byte mỗi lần chạy; một lần chạm file qua thư mục nối rò 1–2 khối đã trên mức này | bỏ qua |
| `leak`, `repro` `?`, thoát 2 | máy đang tự tăng cùng nhãn, phần của lệnh không tách ra được; số in ra là mức nhiều nhất | dừng việc khác, tăng `--runs`, đo lại |
| `repro` thoát 2, `chưa kết luận được gì: AppData …` | tiến trình không bị app chuyển hướng `AppData` | chạy lại từ trong app |
| `repro` rò cả ở `Local\Temp` hay thư mục người dùng | phạm vi rò rộng hơn đã ghi | sửa `leak_zones` và bảng trên theo số mới |
| `scan` `SẼ RÒ` | môi trường, mục PATH đi qua thư mục nối đó | né theo mục trên; môi trường không còn ai dùng thì bỏ qua |

## Nghiệm thu

`selftest` 22/22: đọc bảng nhãn (bộ đếm 32 bit quay vòng), phán quyết rò trên chín dạng số dựng sẵn, quét cây có năm thư mục
nối và bảy môi trường nằm sâu chín tầng, số thật của máy. Trên ca rò thật: `repro` ra cùng số ở ba lượt lúc máy nghỉ và ba
lượt khi máy đang quét đĩa; `leak` ra 216 khối ở Python qua thư mục nối, sạch ở Python đường thật, ở môi trường dự án đã dựng
lại và ở `git status`; `scan` thấy đủ năm môi trường mà lượt dò tay đã thấy. Dưới một nguồn rò khác chạy cùng lúc: nhiễu vừa thì
`leak` vẫn ra 80 khối của lệnh, nhiễu to hơn lệnh thì `leak`, `repro` thoát 2 thay vì báo sạch. Cấy 11 lỗi
vào phép phán quyết, phép đọc bảng nhãn và phép quét: `selftest` đỏ 11/11 (2026-12-29).
