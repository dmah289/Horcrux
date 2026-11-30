# demo-compare — tra cứu

## Demo là video

**Đọc nhịp ra số trước khi dựng.** Video cho biết thứ ảnh tĩnh không có: thứ tự các lớp xuất hiện, thời lượng, ease, độ vượt, chu
kỳ idle. Lấy chúng bằng đo, không bằng xem rồi ước: mắt người đoán thời lượng lệch vài chục phần trăm, và đoán sai ease thì cảm
giác khác hẳn dù khung cuối khớp. Số đo là điểm xuất phát cho tham số.

**Video quay màn chưa phải nhịp gốc.** Bản quay có thể lặp frame, chậm hoặc nhanh hơn máy dựng; đọc nhịp thật của bản quay trước khi
tin một thời lượng. Một vật đổi dáng giữa chừng (Spine đổi attachment, chữ đổi viền) là nhiều chặng, mỗi chặng đo với mẫu của nó.

**Video hoạ sĩ quay từ bản preview thì tách preview khỏi thứ game dùng.** Dấu hiệu: chu kỳ lặp của video trùng thời lượng một asset
trong gói. Preview ghép sẵn và để lặp cho dễ xem; game diễn theo mốc của chính nó, nên thứ để lặp chuyển sang phát theo mốc, và độ trễ
trong preview là nhịp so với một khoảnh khắc trong anim. Mốc đo trên video dùng để tìm khoảnh khắc neo đó, không để chép thành delay.

**Cỡ vật world đo theo vật world đứng cạnh, không theo bề ngang màn.** Camera có thể đổi theo bố cục từng màn: tỉ lệ với màn đúng ở
một màn, tỉ lệ với vật kề (ô, hộp) đúng ở mọi màn.

**So bản dựng bằng cùng phép đo, trên bản quay cùng điều kiện.** Quay Game view ở fps cố định, cùng tỉ lệ demo, rồi so nhịp hai
video bằng số (trễ, nhanh chậm, sự kiện lệch). Hai video đặt cạnh nhau xem bằng mắt chỉ để tìm chỗ cần đo.

## Game view và Simulator

| Chế độ | Trả lời | Không thấy |
|---|---|---|
| **Game view đúng cỡ demo** | bố cục có khớp thiết kế không: so pixel thẳng với demo | vùng an toàn: Game view có safe area bằng cả màn |
| **Device Simulator theo máy** | người chơi trên máy đó thấy gì: tỉ lệ, tai thỏ, thanh home | demo khác cỡ màn máy nên không so pixel thẳng với demo |

**Đúng ở Game view chưa phải đúng trên máy.** Thứ gì đọc vùng an toàn chỉ lệch trên máy có inset, và Game view không bao giờ lộ ra.
Mỗi lần chỉnh bố cục: Game view cỡ demo để khớp thiết kế, rồi Simulator vài máy đại diện (một máy tai thỏ, một máy dài, một tablet)
để chắc không gì vỡ, trước khi build.

**Ảnh máy thật lệch thì tái hiện trước khi sửa, bắt đầu từ Game view đúng cỡ màn máy.** Game view đã trùng ảnh máy thì lệch do tỉ lệ
màn, không do vùng an toàn: sửa luật co giãn (mục Tỉ lệ màn), không cần file máy. Còn lệch, và lệch đều mọi khối cùng một mép, mới là
inset: tái hiện trên Simulator. Máy chưa có trong Simulator thì thêm file máy; thiếu thông số hãng thì
suy từ ảnh chụp, bằng cách so với Game view cùng cỡ màn (các khối neo cùng một mép lệch cùng một số pixel). Simulator ra trùng ảnh máy
theo từng dải màu mới được dùng làm chuẩn để sửa và nghiệm thu; không trùng thì file máy sai, chưa phải lỗi code.

## Đo bằng số

**Đo bằng số, cùng một phép đo cho mọi ảnh.** Demo, ảnh Game view, ảnh Simulator, ảnh máy đo bằng cùng hàm dò dải màu, cùng cột, cùng
tolerance. Khối nằm chỗ khác nhau trên hai ảnh (ảnh chụp riêng một khối, bố cục đã dời) thì so theo khối với gốc riêng mỗi ảnh, không
cắt ghép ảnh ngoài Editor. Khung object chỉ để tìm cột. Đè ảnh mờ lên màn chỉ để nhìn, không để kết luận: hai ảnh khác tỉ lệ thì khối neo theo bề rộng
và khối co theo chiều cao trôi khác nhau. Khớp khung chưa phải khớp hình: chữ art, nút có viền và bóng so theo từng lớp
(`ui-reskin` › Chữ art).

**Trạng thái cao nhất:** phần tử chỉ hiện theo gameplay là chữ nhiều dòng, badge, thứ trượt ra; đo lúc nó ẩn thì khe trông
rộng, dời quá tay. Ép trạng thái trong Play thì tắt thứ đang giữ trạng thái đó trước: code ghi lại hình
theo nhịp riêng (làm mờ nút chưa dùng được, đổi khối hiện), đè lên trạng thái ép và làm sai số đo màu.

**Kịch bản đo** của màn nằm ở dự án, chạy mọi cỡ và mọi máy trong một lần (`editor-first` › Agent thao tác Editor qua
công cụ); số lệch còn lại báo theo từng chế độ.

## Vùng an toàn

Demo thường đã chừa dải trống trên cùng cho thanh trạng thái và lỗ camera. Cộng cả inset của máy lên trên dải đó là đếm hai lần: cả cụm
trên tụt sâu trên máy có tai thỏ, còn ở Game view vẫn đúng. Inset chỉ đẩy phần vượt dải trống thiết kế. HUD và mọi khối world neo cùng
mép đọc **cùng một quy tắc** (`code-design` › tra cứu › Bất biến: hai bản buộc khớp), để khe giữa chúng không đổi theo máy. Dải trống là số đo của thiết kế,
nằm một chỗ cạnh phần tử trên cùng mà nó đo.

**Neo là mép cộng khoảng cách, không là phần của vùng an toàn.** Vùng an toàn ngắn đi vì inset thì điểm đặt bằng tỉ lệ của nó chỉ dời một
phần inset và còn nhích theo inset cạnh đối diện, trong khi HUD trong panel dời đủ. Chọn mép mà khối kề, đo khoảng cách từ mép đó.

## Tỉ lệ màn

Canvas HUD co theo một trục (thường khớp chiều cao). Khối world kề HUD giữ khe với HUD ở mọi tỉ lệ chỉ khi co theo **cùng** luật: camera
giữ trọn khung thiết kế — số lớn hơn giữa cỡ giữ bề rộng và cỡ giữ chiều cao — và khoảng từ mép tới khối đo bằng pixel thiết kế nhân cùng
hệ số canvas, không bằng unit world. Hai luật khác nhau trùng đúng ở tỉ lệ demo nên Game view cỡ demo không bao giờ lộ; lệch lớn dần theo
tỉ số hai aspect, rõ nhất trên tablet. Mỗi lần chỉnh bố cục so thêm ở Game view một màn rộng hơn demo (16:9, tablet) và một màn cao hơn.
