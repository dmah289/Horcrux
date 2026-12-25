---
name: build-size
description: Dùng khi developer hỏi vì sao build nặng, muốn giảm size, hoặc so build trước–sau. Đo bằng công cụ dựng sẵn trong Horcrux trên gói build và báo cáo Unity sinh sẵn, không đoán từ cỡ thư mục Assets.
---

# build-size — tìm byte nằm ở đâu trước khi gỡ

Công cụ: `apk_report.py` — lệnh, mục theo câu hỏi,
cách đọc ở `docs/Editor/BuildSize.md`. Công cụ hiện mổ APK Android; platform khác thì mở rộng nó trước khi đo (NT6).
Chưa build mà cần biết một asset nặng bao nhiêu, có bị Player kéo theo không: `AssetBuildSize`, cùng tài liệu.

## Tư tưởng

- **Số của build là số trong gói build.** Không kết luận từ cỡ thư mục `Assets/` hay số file: asset không tham chiếu không
  vào build, asset tham chiếu hai đường vào hai lần.
- **Quy nguồn trước, gỡ sau.** Mỗi nhóm byte chỉ ra cơ chế kéo nó vào (Resources, scene trong build, tham chiếu thẳng,
  addressable, implicit theo addressable, dependency native) rồi mới bàn cách gỡ.
- **Cách gỡ bày thành phương án** (`workflow` › Thiết kế), mỗi phương án kèm MB ước tính và rủi ro. Thứ đổi hành vi hay thuộc sản phẩm (minify,
  stripping, nội dung tải từ xa, gỡ SDK, ngôn ngữ, mạng quảng cáo) là quyết định của developer hoặc team khác.
- **Báo cáo bảng** *nhóm · MB · % · cơ chế kéo vào*; **nghiệm thu bằng hai bảng trước–sau** trên hai bản build.
