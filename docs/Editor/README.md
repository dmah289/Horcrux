# Công cụ Editor — tra theo câu hỏi

Trước một phép đo, đối chứng, chụp, soát hay commit (`reuse-gate` › Có sẵn chưa), tra bảng này theo câu hỏi đang có,
không theo ngôn ngữ hay miền của việc: công cụ trả lời có thể là C# Editor, CLI Python hay script shell. Lệnh, cờ, cách
đọc kết quả ở tài liệu của dòng. Thêm hay đổi tool thì sửa dòng của nó cùng lần.

| Câu hỏi | Tài liệu |
|---|---|
| code vừa sửa còn compile, test EditMode còn xanh không; sau khi nâng Unity CLI hay gói điều khiển Editor, script nào gọi lệnh, cờ đã bỏ | `CompileCheck.md` |
| phép kiểm vừa viết có đỏ khi bỏ từng bước không; mỗi bản sửa của một đợt có ca kiểm đỏ trên code chưa sửa không; chạy đối chứng mà không gọi được dịch vụ ngoài | `MutateCheck.md` |
| bước này của một phép đo, thuật toán còn việc không: bỏ nó thì số nào trên dữ liệu thật đổi | `MutateCheck.md` (`effect`) |
| hai lượt đo của cùng một tập, trước và sau khi sửa: giá trị nào đổi, mất, có lại; có đáp án thì lượt nào gần hơn; đổi format, chỗ chứa mà hai file JSON, hai thư mục kết quả có còn y nguyên không; file dữ liệu trong git giữa hai commit: bản ghi nào đổi, thêm, bớt, bao nhiêu | `RunDiff.md` |
| commit đúng phần của mình khi cây có sửa dở của người khác | `PartialCommit.md` |
| hook của dự án chặn hay cho qua một lời gọi, không chạy lời gọi đó; phiên cũ nào đã viết cùng một script, làm ra một commit | `Agent/Tools~/context_audit.py -h` (`hook-ask`, `grep`, `commit`) |
| sửa vài chục chỗ chữ trên nhiều file một lượt, không dừng giữa chừng khi một chỗ không khớp | `TextEdit.md` |
| merge, pull, dời commit sang nhánh khác mà không mất dòng, không gãy GUID | `MergeAudit.md` |
| một lần đổi tên định danh có chỉ đổi tên không | `RenameAudit.md` |
| lớp code bê từ repo nguồn đã lệch nguồn ở đâu | `ContractDiff.md` |
| file nào còn ai đọc, chữ của hệ đã bỏ còn sót ở đâu, điều nào viết ở hai nơi | `RepoAudit.md` |
| trang `.html` còn khớp bản `.md` không, mục lục có trỏ hụt không | `RepoAudit.md` (`pages`) |
| chuyển dự án sang máy khác, kể cả thứ git không mang | `MachineMove.md` |
| máy cạn RAM mà cộng mọi tiến trình vẫn thiếu; lệnh này có làm Windows rò bộ nhớ nhân không; môi trường Python vừa dựng có dính nguồn rò đã biết không | `MemoryAudit.md` |
| asset này đang được dùng ở đâu, xoá có an toàn không | `UsageFinder.md`, `AssetReferenceIndex.md` |
| xoá GameObject, component này có để null reference trong scene, prefab không | `SceneReferenceFinder.md` |
| `AssetReference` đã gán còn trỏ một entry Addressables không | `AddressableReferenceAudit.md` |
| asset nạp theo tên lấy từ remote config, save có nạp được không | `AssetVariantCheck.md` |
| group, address, label Addressables khai bằng bảng, áp lại vẫn ra một kết quả | `AddressablesLayout.md` |
| chép, xoá cây object, sửa field của prefab không mở Unity | `PrefabYaml.md` |
| sorting layer, order của prefab, scene đúng luật xếp lớp chưa | `SortingAudit.md` |
| gói `.unitypackage` cần tick gì, khác dự án ở đâu, trước khi import | `UnityPackageAudit.md` |
| hạt trên canvas không hiện hay thành ô đen | `ParticleCanvasMaterials.md` |
| skeleton Spine có xương, anim, event gì; atlas straight hay PMA | `SpineJson.md` |
| chữ TMP chuyển sang UniText mà giữ viền, bóng | `TmpToUniText.md` |
| cây, override, wiring prefab (`PrefabDump`, `PrefabAudit`); sửa, tạo variant, chụp ngoài Play, kiểm chữ tràn/đổi khung (`PrefabEdit`, `UICapture`, `TextFit`, `TextFrameDiff`); dò dải màu, tách lớp chữ art, đo lệch với demo | `Probe.md`, `UIReskin.md` (`DemoCompare`) |
| xem nhiều ảnh chụp trong một ảnh lưới có nhãn, cắt cùng một vùng ở mọi ảnh hay mỗi ảnh một vùng; phóng tới từng pixel kèm vạch toạ độ để đọc số bằng mắt; hai bộ ảnh cùng các màn đặt cạnh nhau | `VideoDemo.md` (`images`) |
| video demo thành khung hình, đoạn động, đường vị trí kèm ease, mốc màu xuất hiện; quay bản Unity (`FrameRecorder`) so lệch nhịp | `VideoDemo.md`, `Probe.md` |
| thư mục ảnh thành atlas; soát atlas thiếu, trùng, trang thưa, art cũ trên object tắt (`AtlasAudit`, `HiddenArt`); màn nạp atlas nào, texture nào lẻ | `SpriteAtlasBuilder.md`, `UIReskin.md` |
| trạng thái nội bộ, số đo, khung object trên nhiều cỡ màn / Simulator (`playrun.sh` `SIZES`, `ScreenBox`), ảnh chụp, chữ đang hiện trong Play | `Probe.md` |
| ảnh một cửa sổ Editor, Inspector khi Unity bị che; bấm nút, tìm chữ bị cắt, in khung bố cục của cửa sổ đó từ eval, test | `Probe.md` (`WindowShot`, `WindowProbe`) |
| đo GC (byte, số lần cấp phát) và thời gian mỗi lần repaint của một EditorWindow kèm đối chứng | `Probe.md` (`WindowBench`) |
| chi phí mean/p95 và phần từng marker, số lần cấp phát, bộ nhớ native và GPU của một đoạn code trong Play | `Probe.md` (`CostMeter`) |
| refactor có giữ nguyên chuyển động từng frame không | `FeelTrace.md` |
| FPS, CPU, ảnh màn, phát lại thao tác, logcat, event analytics trên máy Android thật | `DeviceProbe.md` |
| build Android nặng ở đâu; thêm một asset thì nặng bao nhiêu, asset nào bị Player kéo theo | `BuildSize.md` |
| khoá thêm tay trong project Xcode mất sau mỗi lần build iOS | `IosBuild.md` |
| class dữ liệu JSON thiếu khoá có ném không, khoá ghi ra đúng bảng cột không | `JsonWireContract.md` |
| asset remote config lệch template của console ở đâu | `RemoteConfigDiff.md` |
| nhập bản dịch từ CSV gốc trong repo, câu nào lỗi, ô nào sẽ đổi, sinh hằng số key; lấy câu chưa dịch, điền bản dịch vào CSV theo key; ô nào khác giữa hai bản bảng; người không thấy câu gốc hiểu bản dịch thế nào | `LocalizationImport.md` |
| build mang những chữ nào, nhãn nào bị code ghi đè, trước khi gắn key; ô key nào trên prefab, config, scene trống hay trỏ key không có; font trong build vẽ đủ mọi câu, mọi giá không; câu dịch nào nhỏ hay tràn ở khung nào; chữ nào trên màn không từ bảng | `LocalizationAudit.md` |
| camp khớp tập nào, pool kế thừa gì, dữ liệu phân tập hợp lệ chưa | `UserSegmentationSimulator.md` |
| xem, sửa, xoá PlayerPrefs | `PLayerPrefsEditor.md` |
| xem một ảnh ngoài `Assets/` ở cỡ thật, phóng, kèm hộp khoanh, từ một tool Editor khác | `ImageViewer.md` |
| chơi từ scene nạp, nhóm asset và folder hay dùng (ghim thủ công) | `QuickAccess.md` |
| áp dụng hệ giao diện UI Toolkit dùng chung (Dark/Light, accent, card, pill, icon button) cho cửa sổ Editor | `EditorUI.md` |
