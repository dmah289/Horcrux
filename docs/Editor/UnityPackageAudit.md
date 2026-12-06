Code: `Editor/UnityPackageAudit/Tools~/unitypackage_audit.py`

# UnityPackageAudit — soát .unitypackage trước khi import

Đọc một `.unitypackage` (gói hiệu ứng của hoạ sĩ, asset store, gói xuất từ dự án khác) khi chưa import. Tool in ra hai phần:
- những file prefab, scene gốc cần kéo theo, tức đúng các dòng phải tick;
- phần còn lại so với dự án: giống, khác bản hay mới.

Mục đích là import đúng phần cần, và không để runtime, plugin đóng kèm đè bản dự án đang chạy. Có `--map` thì tool tự ghi phần cần
vào thư mục của dự án, giữ guid, không qua hộp thoại import: cách agent nhập gói khi không tick hộp thoại được.

## Ngữ cảnh đã chốt

| Mục | Chốt |
|---|---|
| Người dùng | agent soát gói rồi viết hướng dẫn import cho developer; developer chạy khi nhận gói mới |
| Đầu vào | file `.unitypackage` và thư mục gốc dự án (chứa `Assets/`) |
| Ranh giới | mặc định chỉ đọc và báo. `--map … --write` ghi đúng các file `mới` của phần gốc cần (asset + `.meta` của gói) vào thư mục dự án đã ánh xạ; không ghi đè, không xoá, không gọi Unity |
| Chỗ đặt | Python ở `Editor/UnityPackageAudit/Tools~/`, Unity không import, không vào build |
| Phụ thuộc | thư viện chuẩn của Python; chạy được bằng `-I` |

**Cố ý KHÔNG làm**

| Không làm | Vì |
|---|---|
| Gọi `AssetDatabase.ImportPackage` | chế độ không hộp thoại nhập cả gói, kể cả runtime đóng kèm; `--map` ghi file thẳng nên chỉ phần cần vào dự án |
| `--map` ghi đè mục `khác bản`, mục gãy | bản dự án có thể là bản đã chỉnh hay đã được Unity lưu lại; ghi đè thuộc quyết định của người dùng (bảng Đọc kết quả) |
| `--map` ghi một phần khi có chỗ vướng | gói là dữ liệu ngoài; ghi nửa chừng để lại dự án lưng chừng khó dọn hơn không ghi gì |
| Đọc tham chiếu của asset nhị phân | asset lưu dạng nhị phân không đọc được bằng chuỗi `guid:`; tool báo `nhị phân` để người dùng biết danh sách có thể thiếu |
| Diff nội dung file khác bản | đủ biết là khác để không import đè; cần diff thì giải nén file đó ra thư mục riêng rồi so |

**Quyết định trái trực giác**

| Chỗ | Vì |
|---|---|
| Đọc tar trong bộ nhớ, không giải nén | gói là dữ liệu ngoài; không ghi gì ra đĩa thì không có đường dẫn lạ nào chạy được |
| So nội dung bỏ khác biệt `\r\n` | cùng file qua hai máy khác kiểu xuống dòng; khác mỗi xuống dòng mà báo khác bản là báo động giả |
| Mục trùng guid so nội dung với file dự án dù dự án đã dời nó đi chỗ khác | Unity import theo guid: asset đã có guid đó nhận nội dung gói tại chỗ của nó trong dự án, không theo đường dẫn trong gói |
| Gốc mặc định là mọi prefab, scene trong gói | gói hiệu ứng, UI thường dùng qua prefab; gói chỉ có material, script thì đặt `--root` |
| Asset YAML `khác bản` được soát thêm fileID: quét file dự án trỏ `{fileID: X, guid: G}` | hoạ sĩ xuất lại prefab có thể đổi hết fileID nội bộ dù giữ guid; override của prefab lồng và ô trỏ object con trỏ theo fileID, import đè thì rơi im lặng. Đo chính chỗ gãy, không đo tỉ lệ fileID trùng: prefab không ai lồng thì đổi fileID vô hại |
| Prefab, scene `mới` mà dự án có file cùng tên được báo | gói xuất từ máy hoạ sĩ có thể cấp guid mới cho prefab dự án đang dùng; import thành bản thứ hai, chỗ dùng vẫn trỏ bản cũ |

## Luồng dữ liệu

```
.unitypackage (tar.gz) ──► mỗi guid: pathname · asset · asset.meta
                           └─► tham chiếu = mọi "guid: …" trong asset YAML và trong .meta (importer trỏ asset khác)
dự án/Assets, Packages, Library/PackageCache ──► mọi .meta → guid → đường dẫn
                           │
gốc (--root hoặc mọi .prefab, .unity) ──► đi theo tham chiếu trong gói → tập cần cho gốc (+ thư mục cha)
                           │             tham chiếu ra ngoài gói → dự án đã có · dựng sẵn của Unity · THIẾU
mỗi mục ──► so guid, đường dẫn, nội dung với dự án → mới · giống · khác bản · trùng đường dẫn khác guid
           khác bản + YAML ──► fileID của bản dự án không còn trong bản gói ∩ fileID mà file YAML dự án trỏ → GÃY
           mới + .prefab, .unity ──► dự án có file cùng tên → bản thứ hai
in: cần cho gốc (từng file) · chỗ gãy · ngoài gói · không cần cho gốc (gom theo hai cấp thư mục) · file dự án bị chạm nếu import cả gói
```

## Lệnh

```bash
T="<horcrux>/Editor/UnityPackageAudit/Tools~/unitypackage_audit.py"
python -X utf8 -I "$T" <gói.unitypackage> --project <gốc dự án> [--root <chuỗi> …] [--list]
python -X utf8 -I "$T" <gói> --project <gốc dự án> --root <chuỗi> … --map "<thư mục trong gói>=<thư mục dự án>" … [--write]
python -X utf8 -I "$T" selftest
```

| Cờ | Nghĩa |
|---|---|
| `--project` | thư mục gốc dự án. Bỏ trống thì chỉ liệt kê gói, mọi mục coi là mới |
| `--root` | chuỗi nằm trong đường dẫn của gốc cần dùng, không phân biệt hoa thường; lặp cờ cho nhiều gốc |
| `--list` | in mọi file không cần cho gốc và mọi file dự án bị chạm, không cắt ở 15 dòng |
| `--map` | `<tiền tố gói>=<tiền tố dự án>`, lặp cờ cho nhiều thư mục; tiền tố dài nhất thắng. In kế hoạch đặt từng file. Mục `giống` bỏ qua (dự án đã có guid đó); mục `khác bản`, gãy, `THIẾU`, mục `mới` không tiền tố nào khớp, đích đã có file hay ra ngoài `Assets/` thì dừng, không ghi file nào |
| `--write` | cùng `--map`: ghi thật. Chạy lại sau khi ghi thì mọi mục thành `giống`, không lỗi |

Vài giây cho gói vài trăm mục và dự án khoảng 8 000 asset.

## Đọc kết quả

| Nhãn | Nghĩa | Khi import |
|---|---|---|
| `mới` | guid và đường dẫn chưa có trong dự án | tick nếu thuộc phần cần |
| `giống` | dự án có cùng guid, cùng nội dung | tick hay bỏ như nhau |
| `khác bản` | dự án có cùng guid, nội dung khác | tick là ghi đè bản dự án; ngoài phần cần thì bỏ tick |
| `trùng đường dẫn khác guid` | dự án có file cùng đường dẫn nhưng guid khác: hai asset khác nhau tranh một chỗ | bỏ tick; cần cả hai thì import rồi soát Project xem bản nào nằm ở đường dẫn đó |
| `→ dự án đặt ở …` | dự án đã dời asset cùng guid sang chỗ khác | import ghi lên file ở chỗ đó |
| `nhị phân, không đọc được tham chiếu` | asset của gốc lưu dạng nhị phân | danh sách cần có thể thiếu; mở prefab sau khi import để soát ô trống |
| `THIẾU guid …, trỏ từ …` | gốc trỏ asset không có trong gói lẫn dự án | xin gói đủ, hoặc gán lại ô đó sau khi import |
| `import cả gói sẽ chạm n file dự án đang có` | file `khác bản` hoặc trùng đường dẫn nằm ngoài phần cần | đây là lý do không import cả gói |
| `fileID trùng k/n` | asset YAML khác bản: k trong n fileID của bản dự án còn trong bản gói | chỉ là thông tin; quyết theo `GÃY` |
| `GÃY n tham chiếu` · khối `import đè làm gãy tham chiếu` | file dự án (prefab lồng, scene) trỏ fileID mà bản gói không còn | bỏ tick; bản mới chỉ đổi giá trị thì chép vào bản đang có bằng `prefab_yaml.py copy` (`docs/Editor/PrefabYaml.md`); đổi cấu trúc thì import rồi gán lại override, ô tham chiếu trong các file được liệt kê |
| `dự án có cùng tên ở …: import thành bản thứ hai` | prefab, scene mới trùng tên một file dự án khác guid | thường là bản mới của file đó: không import, chép phần đổi vào file dự án như trên |

## Quy trình import

1. Chạy tool với `--project`. Đọc dòng `gốc` để chắc đúng prefab, scene cần; sai thì đặt `--root`.
2. Trong hộp thoại Import Unity Package: bấm **None**, rồi tick đúng các file ở mục `cần cho gốc` (và thư mục chứa chúng).
3. `THIẾU` khác 0 thì dừng, hỏi người gửi gói trước khi import. `GÃY` hay `cùng tên` thì bỏ tick dòng đó, xử lý theo bảng trên.
4. Sau khi import: dời phần vừa nhập về thư mục của dự án nếu cần. Guid giữ nguyên nên lần import gói sau tool vẫn nhận ra.

Agent nhập thay developer: bước 1 xong thì chạy `--map` không `--write`, đọc kế hoạch, rồi thêm `--write`; quay lại Editor để
Unity import, soát `git status` chỉ có thư mục vừa đặt. Gói lần sau của hoạ sĩ thường báo prefab `khác bản` vì Unity đã lưu lại
bản đã import: xử theo bảng Đọc kết quả, không ghi đè. Script C# hoạ sĩ kèm để dựng preview (gắn hiệu ứng vào xương theo event)
không thuộc phần cần: đọc nó để lấy *event → hiệu ứng → xương*, rồi dựng theo hệ của dự án.

## Nghiệm thu

`selftest` dựng một gói và một dự án giả. Gói có prefab trỏ material, script của thư viện, một guid dựng sẵn và một asset của package
cài từ registry (chỉ có ở `Library/PackageCache`, được tính là dự án đã có, không báo `THIẾU`). Material trỏ
texture. Thư viện có một file giống, một file khác bản, một file mới, một file trùng đường dẫn khác guid. Dự án giữ texture ở chỗ
khác. Phải đọc ra:
- gốc kéo theo đúng prefab, material, texture, script và thư mục cha;
- script khác mỗi kiểu xuống dòng là `giống`;
- file khác nội dung là `khác bản`, có dòng cảnh báo ngoài gốc;
- file chưa có là `mới`;
- cùng đường dẫn khác guid được báo đúng nhãn;
- guid dựng sẵn không tính là thiếu;
- texture đã dời là `giống` kèm chỗ trong dự án;
- prefab khác bản đổi hết fileID báo `0/2`, gãy đúng override trỏ fileID cũ từ prefab dự án lồng nó; `m_SourcePrefab`
  (fileID 100100000, không là doc) không tính;
- prefab mới trùng tên prefab dự án khác guid được báo, prefab mới không trùng tên thì không;
- `--root` theo chuỗi chỉ lấy material và texture;
- `--map`: gốc kéo theo mục khác bản thì không ghi gì · thiếu `--write` không ghi · mục mới không tiền tố nào khớp thì dừng · đích
  ra ngoài `Assets/` thì dừng · một đích đã có file thì không ghi cả mục khác · ghi đúng mục mới, `.meta` giữ guid gói, mục giống
  bỏ qua · chạy lại không lỗi.

Đối chứng: thay `broken_refs`, `same_name_elsewhere` bằng hàm trả rỗng thì ba phép kiểm mới báo `SAI`; `safe_target` bỏ soát thì
phép kiểm đích ra ngoài báo `SAI`. Chạy thật trên một gói hiệu ứng: ba prefab, bốn material, hai texture vào thư mục dự án, Unity
import đủ ref material; lần chạy lại báo material, texture `giống`.
