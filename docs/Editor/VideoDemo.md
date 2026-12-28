Code: `Editor/VideoDemo/Tools~/video_demo.py`

# VideoDemo — đọc video demo thành ảnh và số

Lệnh `images` ghép ảnh có sẵn thành lưới có nhãn, không cần video.

Biến một video demo (mp4 quay màn hay xuất từ tool dựng) thành thứ agent đọc rẻ: ảnh lưới khung hình có nhãn giây, bảng
đoạn động và chu kỳ lặp, đường vị trí, scale, alpha của một vật kèm ease PrimeTween gần nhất, mốc xuất hiện của từng lớp, nhịp của
một thứ nháy màu (giây sáng, tắt của từng nhịp, chu kỳ, thời lượng một lần đổi), mọi lần một thứ có màu riêng hiện trong một bản quay
dài, và độ lệch nhịp giữa demo với bản quay Unity. Dùng
để dựng và chỉnh animation, hiệu ứng theo demo; nghiệm thu cảm giác vẫn là developer chơi thử.

## Ngữ cảnh đã chốt

| Mục | Chốt |
|---|---|
| Người dùng | agent: đọc demo trước khi dựng anim, so bản dựng với demo sau mỗi lần chỉnh. Đầu ra là PNG nhỏ và vài chục dòng số, không HTML |
| Đầu vào | file video OpenCV đọc được (mp4, mov), mọi cỡ, mọi fps; chuỗi PNG đặt tên theo mẫu `f_%04d.png` (coi 30 fps, bỏ kênh alpha), là đầu ra của `FrameRecorder`; bản quay Unity theo mục Quay bản Unity |
| Ranh giới | tool **đọc và đo**; chọn tham số tween, Spine, particle là việc của agent sau đó. So một khung tĩnh với Game view dùng `DemoCompare.Diff`, `SideBySide` (`docs/Editor/UIReskin.md`), tool chỉ xuất khung PNG đúng cỡ |
| Chỗ đặt | Python ở `Editor/VideoDemo/Tools~/`: thư mục đuôi `~` Unity không import, không vào build. Không có C# |
| Phụ thuộc | `opencv-python-headless`, `numpy` (cài một lần, mục Cài đặt) |

**Cố ý KHÔNG làm**

| Không làm | Vì |
|---|---|
| Bám vật xoay | template match chỉ dò vị trí và scale; vật xoay thì điểm khớp tụt, đọc bằng `sheet` |
| Tự chọn vật cần bám | demo nhiều lớp chồng nhau, chọn sai thì số trông hợp lý mà đo nhầm vật; `motion` in `vùng` để chọn `--roi` |
| Đọc video trong Editor bằng C# | `VideoPlayer` cần Play và render; Python đọc thẳng file trong vài giây |
| Trang HTML có thanh trượt thời gian | người đọc là agent; developer xem video gốc |

**Quyết định trái trực giác**

| Chỗ | Vì |
|---|---|
| Chạy bằng `python -X utf8 -P`, không `-I` | `-I` bỏ qua site-packages của user, nơi `pip install --user` đặt OpenCV; `-P` vẫn chặn thư mục script khỏi `sys.path` |
| Đọc tuần tự, không seek | seek mp4 rơi về keyframe gần nhất, khung lấy ra lệch mốc mà không báo |
| Giây lấy từ giờ từng frame ghi trong file, không lấy số frame chia fps | điện thoại quay frame không đều: chia cho fps trung bình thì đúng ở hai đầu file mà lệch tới 2 s ở giữa (đo trên năm bản quay, 2026-12). Dòng đầu mỗi lệnh ghi `frame không đều: giây đọc từ file` |
| Video nhịp đều vẫn tính giây bằng số frame chia fps | giờ trong file làm tròn tới 1 ms, chia thì mốc tròn hơn; đều nghĩa là không frame nào lệch quá 1 ms |
| `compare` canh bằng tương quan cả đường độ động, dò cả nhịp lẫn trễ | canh theo lần động đầu hỏng khi hai bản nhiễu khác nhau; canh một độ trễ cố định trôi dần khi bản Unity chậm vài phần trăm |
| `layers` đo độ phủ theo màu trong vùng, không đo độ động | hạt, ánh sáng nền động suốt đoạn làm độ động không có mốc rõ; một lớp có màu riêng (chữ vàng, viền xanh) thì phần trăm pixel đúng màu đổi từ 0 lên đúng frame lớp hiện |
| Ngưỡng bắt đầu của `layers` là số tuyệt đối (`--rise`), không là phần của đỉnh | lớp phóng to từ cỡ nhỏ vượt ngưỡng tỉ lệ muộn vài frame, lớp to hơn trễ nhiều hơn, hiệu số giữa hai lớp sai theo cỡ |
| `find` so với trung vị ±10 s quanh từng mẫu, không với frame đầu như `layers` | bản quay dài qua nhiều cảnh, cảnh nào cũng có sẵn một phần màu ấy: so với một frame thì cả cảnh sau thành một lần hiện |
| `find` bỏ bớt pixel (một trên bốn ở khung rộng 1080), không thu nhỏ khung | thu nhỏ thì mảnh vài pixel trộn với nền, mất màu và không lọt bộ lọc |
| `pulse` lấy giây sáng, tắt từ độ phủ theo màu, nhưng lấy thời lượng một lần đổi từ độ giống khung sáng | độ phủ có ngưỡng màu nên nhảy hết trong một hai frame dù màu đổi dần cả chục frame |
| `pulse` cắt đoạn ở mốc cắt cảnh dò trên cả khung, không chỉ trong vùng | cảnh đổi làm vùng đổi màu một lần, trông như một nhịp |
| Độ động chia cho phân vị 99 của chính video trước khi so | bản quay Unity và demo khác độ sáng, khác nhiễu nén; so hình dạng đường, không so độ lớn |
| `motion` đo cả khung thì nhịp nhỏ chìm | độ động là trung bình trên vùng; vật nhún 5% trong khung lớn dưới ngưỡng. Đo nhịp nhỏ thì `--roi` quanh vật |

## Luồng dữ liệu

```
video ──► giờ từng frame, đọc ở phần đóng gói, không giải mã (0,4 s cho 20 phút) → giây của mọi lệnh dưới đây
video ──► đọc tuần tự (OpenCV) ──┬─► sheet   : khung ở N mốc → cắt roi → ô có nhãn "giây #frame" → lưới PNG
ảnh, thư mục ảnh ────────────────┼─► images  : cắt roi → ô có nhãn "số tên file" → lưới PNG
                                 ├─► frame   : khung ở mốc → cắt roi → đổi cỡ (--size) → PNG ──► DemoCompare.Diff / SideBySide
                                 ├─► extent  : khung ở mốc − khung nền (--bg) trong roi → pixel lệch > --diff → phân vị cắt mép → khung px
                                 ├─► motion  : ảnh xám rộng 160 px → lệch trung bình giữa hai frame liền e[k] (0–255)
                                 │             → ngưỡng = max(3·nhiễu, nhiễu + 0.5) → đoạn động, cắt cảnh, vùng, frame trùng, chu kỳ lặp
                                 ├─► track   : mẫu = roi ở --ref → khớp mọi frame (vị trí, scale) → alpha theo nền --bg
                                 │             (tới --ref mà không ở roi: bám lại từ --ref ra hai phía)
                                 │             → pha từng kênh → ease PrimeTween gần nhất | dao động (chu kỳ, ease mỗi nửa)
                                 ├─► compare : đường độ động A, B chuẩn hoá → dò tB = k·tA + c → cặp sự kiện, nhịp, lưới A trên B dưới
                                 ├─► layers  : mỗi lớp = vùng + bộ lọc màu → % pixel lọt lọc mỗi frame → tăng so với frame đầu
                                 │             → bắt đầu, đỉnh, tắt; hai video thì hiệu số từng lớp và khoảng cách giữa các lớp
                                 ├─► find    : mẫu thưa cả bản quay → % pixel lọt lọc − trung vị ±around giây → quãng vượt --rise
                                 │             → gộp quãng cách nhau tới --gap → đầu, đỉnh, cuối từng lần, lưới khung lúc đỉnh
                                 └─► pulse   : cắt cảnh chia đoạn → % pixel đúng màu sáng qua nửa mức → sáng, tắt của từng nhịp
                                               → chu kỳ, thời gian sáng, quãng nghỉ; độ giống khung sáng → 10–90% của từng lần đổi
```

## Cài đặt

```bash
python -m pip install opencv-python-headless
python -X utf8 -P "<horcrux>/Editor/VideoDemo/Tools~/video_demo.py" selftest
```

`selftest` dò bảng ease với PrimeTween rồi dựng một video tổng hợp có đáp án sẵn và đo lại (mục Nghiệm thu); xanh hết mới tin số
trên demo thật.

## Lệnh

```bash
T="<horcrux>/Editor/VideoDemo/Tools~/video_demo.py"
python -X utf8 -P "$T" sheet   <video> --out <png> [--from s] [--to s] [--count 12 | --step s] [--cols 6] [--cell 180] [--roi R]
python -X utf8 -P "$T" images  <ảnh[@R] | thư mục> [...] --out <png> [--prefix a,b] [--pair] [--per N] [--cols 6] [--cell 250] [--roi R] [--ruler N]
python -X utf8 -P "$T" frame   <video> --at 1.2,3.4 --out-dir <dir> [--size 1080x2340] [--roi R]
python -X utf8 -P "$T" extent  <video> --at 1.2,3.4 --bg 0.1 [--roi R] [--diff 40] [--trim 1]
python -X utf8 -P "$T" motion  <video> [--from s] [--to s] [--roi R] [--bin 0.1] [--threshold v]
python -X utf8 -P "$T" track   <video> --roi R --ref t [--bg t] [--from s] [--to s] [--csv <file>] [--min-score 0.7]
python -X utf8 -P "$T" compare <a> <b> [--roi R] [--a-from s] [--a-to s] [--b-from s] [--b-to s] [--out <png>] [--count 8] [--max-lag 5] [--tempo 1.25] [--pair-window 0.4]
python -X utf8 -P "$T" layers  <a> [<b>] --layer tên:R:màu [--layer …] [--a-from s] [--a-to s] [--a-zero s] [--b-from s] [--b-to s] [--b-zero s] [--rise 0.1]
python -X utf8 -P "$T" pulse   <video> --roi R --colour màu [--from s] [--to s] [--rise 1]
python -X utf8 -P "$T" find    <video> --layer tên:R:màu [--layer …] [--from s] [--to s] [--step 0.2] [--rise 1] [--around 10] [--gap 1] [--out <png>] [--cell 150] [--cols 8]
```

| Cờ | Nghĩa |
|---|---|
| `--roi x,y,w,h` | vùng gốc trên trái. Số nguyên là pixel video; cả bốn số `<= 1` và có dấu chấm là phần của khung — dùng cho `compare` vì hai video khác cỡ |
| `--from`, `--to` | khoảng giây đọc |
| `sheet --step` | giây giữa hai ô; `--step 0.0334` ở video 30 fps là mọi frame — xem từng frame quanh một mốc. Bản quay frame không đều thì `--step 0.005`: frame trùng tự bỏ, còn đúng mọi frame |
| `images` | xem nhiều ảnh chụp trong một lần đọc. File chỉ định thẳng giữ thứ tự đã gõ: một màn ở nhiều bản (ngôn ngữ, cỡ màn) cùng `--roi`, `--cols 1` thì chỗ lệch nằm thẳng hàng. Chạy được khi Editor bận; đang dựng trong Editor thì `DemoCompare.ContactSheet` |
| `images <ảnh>@x,y,w,h` | vùng riêng của ảnh đó, thay cho `--roi`; một ảnh gõ được nhiều lần với nhiều vùng. Vùng nhỏ hơn `--cell` thì mỗi pixel thành một ô vuông không nhoè: `--cell 528` cho vùng rộng 24 px là phóng 22 lần |
| `images --ruler N` | vạch mỗi N px ở mép trên và mép trái, số là toạ độ của ảnh gốc: đọc hộp, mép, bề rộng nét thẳng từ ảnh rồi khai cho phép đo hay ghi làm đáp án. Vạch cách nhau dưới khoảng 40 px của ô thì số đè lên nhau, tăng N |
| `images --prefix` | chỉ ảnh trong thư mục có tên mở đầu bằng một trong các chữ này |
| `images --pair` | các nguồn là thư mục chụp cùng bộ màn (hai ngôn ngữ, trước–sau, hai cỡ màn): ảnh cùng tên đứng cạnh nhau, tên thiếu ở một bên được in ra. `--cols` chia hết cho số thư mục |
| `images --per` | số ô mỗi ảnh ra, tên ra thêm `_01`, `_02`…: nhiều màn mà mỗi ảnh vẫn đủ lớn để đọc chữ. Đã dùng: `--pair --per 6 --cols 6 --cell 360` cho màn dọc |
| `frame --size` | đổi cỡ khung xuất ra, ví dụ cỡ Game view để `Diff` |
| `extent --bg` | giây khung nền: cùng cảnh, vật đo chưa có. Mọi thứ khác nền trong `--roi` đều tính vào khung, nên vùng chỉ ôm vật đo; vật khác cũng đổi (hạt, vật bị lắc) thì thu vùng hoặc chọn mốc chúng đứng yên |
| `extent --diff`, `--trim` | lệch kênh tối thiểu để tính là khác nền · phần trăm cắt mỗi mép theo phân vị, bỏ chấm hạt, nhiễu nén; `--trim 0` là khung đủ |
| `motion --bin` | giây mỗi ký tự của dải độ động |
| `motion --threshold` | ép ngưỡng động (0–255) khi ngưỡng tự tính bắt nhiễu nén |
| `track --ref` | giây vật hiện **rõ, đúng dáng cuối, nằm trong `--roi`**; vùng ở mốc này là mẫu |
| `track --bg` | giây vùng chưa có vật; có thì đo alpha |
| `track --min-score` | điểm khớp (`TM_CCOEFF_NORMED`) dưới mức này là không thấy. Mẫu thu rất nhỏ khớp nhiễu tới ~0.65 |
| `track --eps-px` | vị trí đổi dưới mức này mỗi frame coi là đứng (mặc định 1 px) |
| `track --csv` | ghi mọi frame: `t,frame,score,dx,dy,scale,alpha` |
| `compare --a-from`, `--a-to`, `--b-from`, `--b-to` | đoạn so của từng video, giây in ra vẫn là giây của cả video. Demo nhiều lượt, bản Unity có thêm màn sau anim thì cắt mỗi bên đúng một lượt |
| `compare --max-lag`, `--tempo` | dò trễ trong ±giây, nhịp B so với A trong `[1/tempo, tempo]` |
| `compare --pair-window` | hai sự kiện cùng loại cách mốc canh tới mức này là một cặp |
| `layers --layer tên:R:màu` | một lớp: tên in ra, vùng `R` như `--roi` (dùng phần khung khi hai video khác cỡ), bộ lọc màu. Lặp cờ cho mỗi lớp; lớp đầu thấy được ở mọi video là mốc tính khoảng cách |
| màu của `--layer` | `#rrggbb[/sai số]` khoảng cách RGB tới màu đó, mặc định 60 · `white[/mức]` cả ba kênh từ mức, mặc định 235 · `sat[/độ đậm]` kênh lớn trừ kênh nhỏ từ mức, mặc định 150 (confetti, hạt màu) · `diff[/mức]` khác frame đầu đoạn từ mức, mặc định 40 (lớp không có màu riêng) |
| `layers --a-zero`, `--b-zero` | giây làm mốc 0 của từng video, mặc định là đầu đoạn đo: đặt vào sự kiện kích hoạt (vật cuối rời đi) để đọc giây tính từ đó |
| `layers --rise` | độ phủ phải tăng thêm bấy nhiêu điểm phần trăm so với frame đầu mới tính là lớp đã hiện; vùng có nền đổi màu thì nâng |
| `pulse --roi`, `--colour` | vùng ôm chỗ đổi màu, và màu **lúc sáng**, viết như màu của `--layer`: đọc từ khung lúc sáng nhất (`frame`) |
| `pulse --rise` | độ phủ giữa lúc tối và lúc sáng chênh dưới bấy nhiêu điểm phần trăm thì coi là không có nhịp |
| `find --layer` | như của `layers`; các lớp **cùng tên** là một thứ nhiều màu hay nhiều vùng: lớp nào tăng cũng tính là thứ ấy hiện. Nhiều tên thì quét chung một lượt đọc |
| `find --out` | lưới khung lúc đỉnh của từng lần, nhãn `<thứ>.<lần> <giây>`: luôn dùng, vì lệnh chỉ biết màu |
| `find --around` | nền là trung vị trong ±giây này; thứ ở lại lâu hơn thế thành nền. Màn tối, bảng, cảnh dài thì `--around 0` (nền 0) và `--rise` là độ phủ thật |
| `find --step`, `--gap` | thứ hiện ngắn hơn một bước có thể sót · hai quãng cách nhau tới mức này là một lần |

Thời gian: `motion`, `sheet`, `frame` vài giây cho video 15 s; `track` ~10 s cho 100 frame cỡ 440×940; `compare` vài giây;
`layers` vài giây cho 75 frame 1080×2400 với bốn lớp; `pulse` 4–6 s cho 11 s video 1080×2400, 60 fps; `find` hai phút rưỡi
cho 9 phút video 1080×2400 với sáu lớp, bảy phút khi máy đang bận: chạy nền. Mọi lệnh đọc tuần tự từ
đầu file, nên đoạn ở phút thứ ba của một bản quay dài mất nửa phút tới cả phút: cắt đoạn bằng ffmpeg trước, giữ nguyên giờ từng
frame và nén không mất dữ liệu (nén thường làm frame lặp khác nhau đi, `trùng` đọc ra thấp):

```bash
ffmpeg -ss <đầu> -to <cuối> -i <video> -an -c:v libx264 -crf 0 -fps_mode passthrough -enc_time_base 1:90000 <đoạn.mp4>
```

Thiếu `-fps_mode` thì ffmpeg bỏ, lặp frame cho thành một nhịp (tới 9 trên 370 frame mất ở một đoạn 6 s); thiếu `-enc_time_base` thì giờ
từng frame bị làm tròn theo fps, lệch tới 6–31 ms. Đủ hai cờ thì lệch 0,00 ms (mười đoạn 6 s của năm bản quay điện thoại, 2026-12).
Đừng cắt bằng `-c copy`: file giữ cả gói không hiện, nên thời lượng ở dòng đầu dài hơn thật (6,30 s thay vì 6,0 s ở một đoạn thử).
Frame hiện lệch giờ gói quá nửa frame thì tool dừng và nói ra.

**Script khác nạp `video_demo.py` làm module:** `Video(path, clock=None)` có `at(k)` giây frame k bắt đầu, `index(t)` frame gần giây t
nhất, `rate(a, b)` số frame mỗi giây giữa hai frame, `duration`. `clock` để trống thì đọc giờ trong file; `False` thì chia đều theo
fps trung bình, cho số cũ phải tính lại ra đúng như cũ; một dãy giây thì dùng dãy đó.

## Quy trình dựng anim theo demo

1. `sheet` cả video (12–18 ô) → biết có mấy lượt chơi, các chặng chính, cỡ khung.
2. `motion` cả video → đoạn động, cắt cảnh, frame trùng (nhịp thật của bản quay). Chọn một lượt chơi.
3. `sheet --step 0.0334 --from … --to …` quanh mỗi mốc bắt đầu → thứ tự xuất hiện của từng lớp, dáng của vật ở mỗi chặng.
4. `track` từng vật, mỗi chặng một mẫu (vật đổi dáng giữa chặng thì mẫu chặng sau không khớp chặng trước) → thời lượng, quãng,
   ease, độ vượt → tham số PrimeTween. `motion --roi` quanh vật đang lặp → chu kỳ idle. Viền, đèn, nút nháy màu tại chỗ → `pulse`.
5. Dựng trong Unity. Quay Game view bằng Unity Recorder (mục Quay bản Unity), cùng tỉ lệ khung với demo.
6. `compare demo.mp4 unity.mp4 --roi <phần khung> --out cmp.png` → nhịp, trễ, sự kiện lệch; mở `cmp.png` xem cùng mốc.
   Ít hơn ba cặp sự kiện (mục Giới hạn đo) thì so nhịp bằng `layers demo.mp4 <unity>/f_%04d.png --layer …`, mỗi lớp một màu
   riêng: khoảng cách giữa các lớp lệch dưới một frame là nhịp đã khớp.
7. Khung tĩnh cuối: `frame --size <cỡ Game view>` rồi `DemoCompare.Diff` với ảnh chụp Game view.
8. Cỡ vật world: `extent` vật trên demo và trên bản quay Unity ở cùng chặng, chia cho cỡ một vật world đứng cạnh đo trên cùng khung
   (ô, hộp; đo bằng `extent` với khung nền chưa có nó, hoặc dải màu của `DemoCompare`). Tỉ số hai bên khớp nhau là cỡ đã đúng ở mọi
   bố cục camera; so pixel thẳng chỉ đúng khi hai bản cùng camera.

## Quay bản Unity

Window › General › Recorder › Recorder Window → Add Recorder › Movie. Source **Game View**, Output Resolution theo Game view, Format
MP4. Playback **Constant**, Target FPS 30 (thiếu thì nhịp trôi theo máy, `compare` báo lệch giả). Game view đặt cùng tỉ lệ demo
(`demo-compare`). Bấm Start Recording rồi vào màn cần quay; Recorder dừng khi thoát Play.

**Sổ tay** — không cần Recorder: script probe `playrun.sh` (`docs/Editor/Probe.md`) gọi
`FrameRecorder.RecordAsync(<thư mục>, <số frame>, () => <lệnh mở anim>, ct)`. Hàm khoá `Time.captureFramerate` ở 30, gọi lệnh,
chụp mỗi frame ra `f_%04d.png` cỡ đủ Game view, rồi trả về đường dẫn mẫu đưa thẳng cho tool. Nhịp tất định dù máy ghi PNG chậm,
vì anim chạy theo `Time.deltaTime`; anim chạy unscaled thì không dùng được cách này. Thư mục đặt ngoài thư mục tạm của
`playrun.sh`, vì runner xoá thư mục tạm khi xong.

## Đọc kết quả

| Thấy gì | Nghĩa là | Làm gì |
|---|---|---|
| `frame không đều: giây đọc từ file` ở dòng đầu | bản quay có quãng giữa các frame khác nhau; `fps` in ra là trung bình | không cần làm gì, giây in ra là giây thật |
| `KHÔNG đọc được giờ từng frame` ở dòng đầu | OpenCV không đọc được gói của file này: giây tính theo fps trung bình | file dài hay quay bằng điện thoại thì đổi sang mp4 bằng lệnh ffmpeg ở mục Lệnh rồi đo lại |
| `trùng 30% → ~21 hình/s` | bản quay lặp frame: mỗi mốc thời gian chỉ chính xác theo nhịp thật | đừng tin thời lượng lệch dưới một nhịp thật |
| `cắt cảnh: t` | khung đổi đột ngột một frame: hết lượt, vật biến mất, chuyển màn | tách lượt theo mốc này |
| `lặp ~1.00s (giống 89%)` | đoạn có chu kỳ: lệch giữa hai frame cách một chu kỳ tụt về gần nhiễu | đó là idle loop; không in khi chỉ là hạt trôi |
| `vùng x,y,w,h` | khung bao chỗ có chuyển động trong đoạn | lấy làm `--roi` cho `track`, `motion` |
| `scale 0.33–0.80s 0.411 → 1.002 dài 0.47s vượt 13%` + `OutBack 0.027, … → Easing.Overshoot(1.18)` | một tween đơn; RMS là lệch tiến độ, dưới ~0.03 là khớp sát | `Tween.Scale(…, 0.47f, Easing.Overshoot(1.18f))`; giá trị đầu là lần **thấy** đầu (mục Giới hạn đo) |
| `dao động 0.948…1.048 chu kỳ 0.98s (5 nửa nhịp, mỗi nửa InOutSine 0.49s)` | nhún lặp: Yoyo, mỗi nửa nhịp là một tween | chu kỳ chính xác hơn (±0.01 s) lấy từ `motion --roi` |
| `dao động … (không ease nào khớp, RMS 0.6)` | pha nhiều chặng hoặc vật đổi dáng | `sheet --step` từng frame; `--csv` xem số |
| `thấy 0/… frame` | mẫu không giống vật ở frame nào | `--ref` lúc vật rõ, `--roi` ôm sát vật, hạ `--min-score` |
| `đường xuôi từ … không nằm ở roi … đã bám lại` | frame đầu khớp một vật khác giống mẫu (ô cùng khuôn), đường xuôi bám theo vật đó | bảng đã là đường bám lại; vẫn đọc dòng `nhảy` |
| `t: nhảy N px so với t'` | mất dấu rồi quét cả khung bắt chỗ khác: vật khác giống mẫu, hoặc vật bay nhanh hơn ô dò | `sheet --step 0.0334` quanh mốc; sang vật khác thì chỉ tin đoạn sau mốc, đổi `--from`, hoặc lấy mẫu ở chặng trước |
| `tương quan độ động 0.3, thấp` | hai video khác nội dung ở vùng so | đặt `--roi` phần khung chỉ chứa anim cần so |
| `nhịp … → B chậm hơn A 8%` | mọi thời lượng bản B dài hơn 8% | chia thời lượng tween cho 1.08, hoặc kiểm `Time.timeScale`, Recorder không Constant |
| `B − A: bắt đầu +0.06s` ở mọi lớp | hai bản lệch mốc 0, nhịp giữa các lớp vẫn có thể khớp | đọc dòng khoảng cách; đặt `--a-zero`, `--b-zero` vào cùng một sự kiện kích hoạt |
| `viền A +0.67s · B +0.63s · lệch -0.04s` | lớp đó hiện sớm hơn demo 0.04 s so với lớp mốc | lệch dưới một frame (0.033 s ở 30 fps) là khớp; trên thì chỉnh delay của lớp đó |
| `độ phủ 12.0 → 12.4%` hay `không thấy` | bộ lọc màu bắt cả nền, hoặc lớp không có màu đó | `frame` lấy khung lúc lớp hiện, đọc màu thật, siết sai số; vùng chỉ ôm lớp |
| `tắt` ngay sau `đỉnh` ở lớp hạt | độ phủ hạt dao động quanh ngưỡng | với hạt chỉ tin `bắt đầu`; `tắt` dùng cho lớp đặc (chữ, logo) |
| `chu kỳ … 0.60s (0.58–0.62, 5 quãng)` | trung vị (nhỏ nhất–lớn nhất, số lần đo) từ lúc sáng tới lúc sáng kế; quãng dài hơn 1.5 lần quãng thường nằm ở dòng `nghỉ sau nhịp n` | hai số trong ngoặc cách xa nhau thì nhịp không đều: đọc bảng từng nhịp |
| `—` ở một ô của bảng nhịp | mốc nằm ngoài đoạn hay ở mép cắt cảnh, hoặc màu không đổi đủ rõ để đọc 10–90% | nới `--from`, `--to`; nhịp thiếu một mốc không tính vào thời gian sáng |
| `nhịp: không có` | màu sáng không có trong vùng, hoặc có suốt đoạn | đọc lại màu bằng `frame`, soát vùng |
| `find` in nhiều lần hơn thứ đang tìm | vật khác cùng màu, hay hai hiệu ứng dùng chung màu | mở lưới `--out`, xem khung của từng lần rồi mới đếm; khoanh vùng hẹp hơn, hay nâng `--rise` |
| `không thấy lần nào (… cao hơn nền nhiều nhất 0.4 …)` | không có, hoặc ngưỡng cao, màu chưa đúng | số trong ngoặc gần `--rise` thì hạ `--rise`; đọc lại màu bằng `frame` ở một lần đã biết |
| `một lần đổi` bằng đúng một frame | màu đổi ngay, hay nhanh hơn thứ video cho thấy | ghi là đổi tức thì, không ghi thành thời lượng tween |

## Toán

**Alpha.** Vật nửa trong suốt trên nền: $F = a\,T + (1-a)\,B$, với $T$ mẫu, $B$ nền ở `--bg`, $F$ vùng đang đo. Bình phương tối
thiểu theo $a$ cho

$$a = \frac{\sum (F-B)(T-B)}{\sum (T-B)^2}$$

Tử và mẫu lấy trên vùng khớp đã đưa mẫu về đúng scale. Mẫu gần trùng nền (chênh trung bình dưới 5 mức xám) thì bỏ, vì mẫu số
quá nhỏ. Lệch khi vật vừa mờ vừa đổi scale, vì vị trí khớp kém chính xác hơn lúc vật đậm.

**Ease.** Mỗi pha chuẩn hoá về tiến độ $p = (v - v_0)/(v_1 - v_0)$. Với từng ease $f$ trong bảng PrimeTween, dò cặp
$(t_0, t_1)$ cho RMS của $p - f\left(\frac{t - t_0}{t_1 - t_0}\right)$ nhỏ nhất:
- $t_0$ trong một frame quanh frame tĩnh cuối;
- $t_1$ từ frame cuối còn đổi tới hết đoạn đứng sau pha (tối đa 0.3 s).

Đuôi ease-out đổi chưa tới ngưỡng mỗi frame, nên $t_1$ phải được dò cả vào đoạn đứng. RMS trên 0.15 thì không phải một tween đơn.

**OutBack.** $f(t) = 1 + u^2\left((s+1)u + s\right)$, $u = t - 1$. Đạo hàm bằng 0 tại $u = -\frac{2s}{3(s+1)}$, nên đỉnh vượt
là $o = \frac{4s^3}{27(s+1)^2}$. Với $s = 1.70158$ (mặc định PrimeTween) ra $o = 0.100$. Tool đảo hàm này bằng chia đôi để có
$s$ từ độ vượt đo được, rồi in $k = s / 1.70158$ cho `Easing.Overshoot(k)`.

**Dao động.** Ba pha ease trở lên liền nhau, đổi chiều luân phiên, biên độ chênh dưới 50% thì gộp làm một. Pha dò được bỏ phần
gần đứng ở đỉnh, nên mỗi nửa nhịp được fit lại từ đỉnh tới đỉnh. Mốc đỉnh là tâm của dải frame nằm trong 10% biên độ quanh cực
trị, vì đỉnh phẳng và giá trị đo theo bước rời rạc làm frame cực trị nhảy ±1 frame. Chu kỳ là $2 \times$ (đỉnh cuối − đỉnh
đầu) / số khoảng.

**Chu kỳ lặp (`motion`).** $d(L)$ là lệch trung bình giữa frame $i$ và frame $i+L$ ở nửa sau đoạn. Lặp thật thì $d$ lên rồi
tụt về gần nhiễu ở $L = $ chu kỳ; hạt trôi thì $d$ tăng đều. Tỉ lệ là $d(L^*)/\max_{L \le L^*} d(L)$, nhận khi dưới 0.35; đáy
được nội suy parabol để có phần lẻ frame.

**Nhịp nháy (`pulse`).** $c_i$ là phần pixel của vùng đúng màu sáng ở frame $i$. Nhịp bật khi $c$ lên quá 75% quãng tối–sáng và tắt khi
xuống dưới 25%, hai mức để nhiễu quanh giữa không đẻ thêm nhịp; giây in ra là lúc $c$ qua mức 50%, nội suy giữa hai frame. Thời lượng
đổi lấy từ tiến độ sáng $p_i$: chiếu khung thu nhỏ của vùng lên đoạn thẳng nối khung tối với khung sáng, rồi đo từ lúc qua 10% tới lúc
qua 90% của chính lần đổi đó. Một đường thẳng dài $T$ cho $0.8\,T$.

**Canh nhịp (`compare`).** Tìm $k, c$ cho tương quan Pearson lớn nhất giữa $A(t)$ và $B(k\,t + c)$. $k$ dò bước 1% trong
$[1/\text{tempo}, \text{tempo}]$, $c$ dò bước $1/60$ s. Sau đó ghép các cặp sự kiện quanh $k\,t_A + c$ rồi fit thẳng
$t_B = k\,t_A + c$ để in nhịp.

## Giới hạn đo

- Scale dò theo bước 1%. Mẫu thu nhỏ dưới khoảng 6 px hay khớp kém hơn `--min-score` thì chưa được tính là thấy. Vì vậy giá trị đầu
  của pha "hiện ra" là lần thấy đầu, không phải giá trị đầu thật: quãng ngắn đi và độ vượt bị đẩy lên. Video tổng hợp scale 0.2→1 với
  `Overshoot(1)` đo ra 0.41→1 và `Overshoot(1.18)`. Thời lượng và tên ease vẫn đúng. Độ vượt thì đọc thêm đỉnh ở `--csv`.
- Mốc thời gian chỉ chính xác tới nửa frame của video, hoặc tới nửa nhịp thật khi bản quay có frame trùng.
- Vật đổi dáng (Spine đổi attachment, chữ đổi viền) thì mẫu chỉ khớp chặng có cùng dáng. Mỗi chặng cần một `--ref` riêng.
- Vật xoay thì không đo được góc. Pha đó đọc bằng `sheet`.
- Nhịp của `compare` chỉ tin được khi có từ ba cặp sự kiện trở lên. Có một cặp thì `k` chỉ là điểm tương quan cao nhất: bản quay có frame
  trùng có thể kéo `k` lệch 10% trong khi mốc từng lớp vẫn khớp. Khi đó so bằng `layers`.
- `layers` chính xác tới một frame: mốc là frame đầu độ phủ vượt ngưỡng. Lớp phóng to từ cỡ rất nhỏ vượt ngưỡng sau frame đầu nó có
  mặt, như nhau ở hai bản nên hiệu số không đổi. Hai lớp cùng màu trong cùng vùng thì không tách được; chia vùng hoặc chọn màu khác.
- `find` trả lời *lúc nào có thêm nhiều màu này*, không trả lời *đó là gì*. Câu có chữ "mỗi", "chỉ", "không bao giờ" về một bản quay cần
  nó, vì vài khung tĩnh chỉ cho biết chỗ đã nhìn; nhưng số lần chỉ tin sau khi xem lưới.
- Thời gian sáng của `pulse` là lúc màu còn trong sai số quanh màu sáng, nên ngắn hơn quãng tính từ nửa đường đổi: lên 0.2 s, giữ
  0.1 s, xuống 0.3 s thì nửa đường tới nửa đường là 0.35 s, với màu cách nhau 168 và sai số 60 đọc ra 0.28 s. So hai bản thì dùng cùng một màu
  và cùng sai số.
- `pulse` đo một thứ đổi màu tại chỗ. Vật bay vào, bay ra khỏi vùng cũng làm độ phủ đổi: xem `sheet` trước, đo vật bay bằng `track`.

## Đã sai một lần

- Chạy tool bằng `-I` theo thói quen: báo thiếu OpenCV dù `pip` vừa cài, vì `-I` bỏ qua site-packages của user.
- Ease-out đo ngắn hơn thật khoảng 30%: pha dừng ở frame cuối đổi quá ngưỡng, trong khi đuôi còn trôi dưới ngưỡng. Cần dò $t_1$ vào cả đoạn đứng sau pha.
- Nhún idle báo thành chuỗi tween rời nhau: các nửa nhịp bị tách ở đỉnh, nơi vật gần đứng. Gộp lại rồi mới đủ, vì fit trên pha
  đã cắt đỉnh thì nhún hình sin ra Linear, và chu kỳ tính từ tâm pha ra 0.87 s thay vì 1 s. Phải fit và đo từ đỉnh tới đỉnh.
- Hạt trôi báo `lặp ~0.23s`: phép đo cũ lấy đáy ở lag ngắn nhất rồi so với lệch trung bình. Tiêu chí đúng là đáy thấp hẳn đỉnh ở các lag ngắn hơn.
- Suy frame trùng từ kết quả `track` trùng nhau: báo khoảng 20 hình/s trên video khoảng 27 hình/s, vì scale dò theo bước 1% nên hai frame khác vẫn ra cùng số. Frame trùng chỉ đọc bằng lệch pixel ở `motion`.
- So cả demo hai lượt với bản Unity một lượt: canh ra nhịp 1.15, không ghép được cặp sự kiện nào, vì đường độ động khớp nhầm lượt.
  Cắt mỗi bên một lượt bằng `--a-from`, `--b-to`.
- Nhìn lưới `sheet` rồi kết luận vật lắc ngang, vì đọc nhầm ô của hai frame cạnh nhau. `track` cho tâm vật đứng yên. Chuyển
  động chỉ kết luận từ số của `track`; lưới chỉ để tìm chỗ cần đo.
- Mẫu nhỏ ở scale 0.09 khớp nhiễu với điểm 0.65 và tạo ra một pha "bay vào" giả. Cách sửa: `--min-score` mặc định 0.7, và mỗi đoạn thấy liền mạch được mô tả riêng.
- Bám một ô bay vào chỗ của nó giữa nhiều ô cùng khuôn: `--from` lúc ô còn đang bay, nên frame đầu khớp một ô đứng yên cách
  107 px với điểm 0.88, và cả bảng là ô đứng yên đó. Cách sửa: tới frame mẫu mà vị trí không ở roi thì bám lại từ mẫu ra hai phía,
  và báo mọi lần nhảy quá một cỡ vật giữa hai frame. Bám lại chỉ khi lệch, vì scale dò theo bước 1% quanh frame trước nên đổi
  đường bám là đổi số đo ở các pha khác.

- Quét màu giấy bắn cả bản quay, đếm hai lần ở sáu màn rồi kết luận câu "mỗi màn một lần" sai: lần thứ hai là ruy băng, một hiệu ứng
  khác cùng bảng màu. Lộ ra khi xem khung lúc đỉnh của từng lần, nên `find` in luôn lưới ấy.

## Nghiệm thu

`selftest` phải xanh hết. `images`: lọc và xếp theo tên, đọc tên file có dấu, chỗ trong suốt thành xám, `--roi` theo phần ảnh, `--pair` ghép đúng cặp và báo tên lẻ, `--per` chia ảnh, `@` cắt đúng vùng riêng và phóng không nhoè, `--ruler` đặt vạch đúng toạ độ ảnh gốc. Mỗi bước của `@` và `--ruler` có một ca bỏ bước trong `Editor/VideoDemo/Tools~/images_cases.json`, 7/7 đỏ: lệnh như của `pulse` dưới đây, thay `pulse_cases.json` bằng `images_cases.json`, `selftest pulse` bằng `selftest images`. Video tổng hợp có các đáp án sau.

**Dựng video:**
- Vật 80×50 hiện ở 0.3 s: scale 0.2→1 bằng OutBack trong 0.5 s, alpha bằng Linear trong 0.2 s.
- Trượt x thêm 60 px bằng OutCubic trong 0.6 s từ 1.2 s.
- Nhún scale 1 ± 5%, chu kỳ 1 s, tới hết 4.8 s.
- Nền có chấm sáng ngẫu nhiên mỗi frame.

**Phải đọc ra:**
- OutBack, dài 0.50 ± 0.05 s, `Overshoot` 1.0 ± 0.2.
- OutCubic nằm trong ba ease gần nhất, quãng 60 ± 2 px, dài 0.60 ± 0.05 s.
- Nhún 0.95…1.05, chu kỳ 1.00 ± 0.08 s, mỗi nửa nhịp InOutSine.
- `motion --roi` ra lặp 1.00 ± 0.05 s.
- Alpha lúc đứng ≈ 1.
- `extent` ở 1.0 s trên nền 0.1 s, vùng quanh vật: khung 80×50 ± 3 px, góc (70, 275) ± 3 px. Đối chứng: cả khung, `--trim 0` thì
  chấm nhiễu kéo khung ra gần cả ảnh.
- `compare` với bản chậm 10%, trễ 0.3 s ra nhịp 1.10 ± 0.02 và trễ 0.30 ± 0.1 s.
- Thêm một bản giống hệt vật, đứng yên ở (220, 120) suốt video; `track` từ 0.3 s (vật chưa hiện) với mẫu ở 1.0 s: các frame
  0.6–1.1 s nằm trên vật thật, lệch ≤ 3 px, và báo đã bám lại. Đối chứng: tắt bước bám lại thì 16/16 frame nằm trên bản sinh đôi.

**`layers`:** A là mp4, B là chuỗi PNG, đều 30 fps. Lớp vàng phóng to từ 0.40 s ở A, từ 0.60 s ở B. Lớp xanh hiện ở 1.00 s ở A,
1.30 s ở B. Phải đọc ra:
- mốc bắt đầu đúng tới một frame;
- khoảng cách giữa hai lớp lệch +0.10 s;
- lớp vàng không tắt.

**`clock`:** video 60 hình/s tới 1.2 s rồi 30 hình/s, trung bình 37.5: chia theo fps trung bình thì mốc 1.2 s đọc ra 1.92 s. Phải đọc
ra giờ từng frame, và ở mọi lệnh số của video nhịp đều cùng nội dung; video nhịp đều vẫn là số frame chia fps; gói nằm theo thứ tự
giải mã vẫn ra giờ tăng dần; frame giải mã lệch giờ gói thì dừng; không đọc được giờ thì dòng đầu nói rõ. Mỗi bước có một ca bỏ bước
trong `Editor/VideoDemo/Tools~/clock_cases.json`, 20/20 đỏ: lệnh như của `pulse` dưới đây, thay `pulse_cases.json` bằng
`clock_cases.json`, `selftest pulse` bằng `selftest clock`. OpenCV in vài dòng `tag … 'MJPG' is not supported` lúc dựng video: vô hại.

**`pulse`:** viền ở một ô nháy theo mốc đã biết, 60 fps, lên 0.2 s, giữ 0.1 s, xuống 0.3 s; đáp án tính tay từ sai số màu. Phải đọc ra
giây sáng, tắt của từng nhịp, chu kỳ, thời gian sáng, 10–90% của lần lên và lần xuống, quãng nghỉ tách khỏi chu kỳ, cắt cảnh chia đoạn,
nhịp bị mép đoạn cắt, frame trùng, đổi tức thì, và không có nhịp nào khi màu không có trong vùng. `selftest pulse` chạy riêng nhóm này
(cũng chạy riêng được `eases`, `video`, `clock`, `layers`, `find`, `extent`, `images`). Mỗi bước của phép đo có một ca bỏ bước trong
`Editor/VideoDemo/Tools~/pulse_cases.json`, 22/22 đỏ:

```bash
python -X utf8 -P "<horcrux>/Editor/MutateCheck/Tools~/mutate_check.py" run --root "<horcrux>/Editor/VideoDemo/Tools~" --cases "<horcrux>/Editor/VideoDemo/Tools~/pulse_cases.json" --workers 4 --show "SAI" -- '{python}' -X utf8 -P '{root}/video_demo.py' selftest pulse
```

**`find`:** video 40 s, 15 s đầu có sẵn một mảng đúng màu, ba lần giấy 5 px bắn ở mốc đã biết: một lần đứt quãng 0.4 s, một lần bằng
màu thứ hai. Phải ra đúng ba lần cùng đầu, đỉnh, cuối, khung lúc đỉnh, và nói rõ màu không có. `find_cases.json` 10/10 đỏ, lệnh như
trên. Trên bản quay thật 9 phút: đủ 20 trên 20 lần bắn và 32 trên 32 quãng màn tối mà script viết tay đã tìm ra; 25 lần khác của màu
giấy là pháo hoa, màn chờ và giao diện cùng màu (2026-12).

**Bảng ease:** khớp mốc biên và các giá trị giữa tính từ `StandardEasing.cs` của PrimeTween. Khi PrimeTween đổi công thức,
sửa `EASES` rồi chạy lại.
