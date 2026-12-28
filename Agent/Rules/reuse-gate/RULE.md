---
name: reuse-gate
description: Trước khi sinh code, công cụ, script tạm hay Plan — có sẵn chưa, có cần không, đặt ở đâu, ai gõ.
---

# reuse-gate — có sẵn chưa → có cần không → đặt ở đâu

## Có sẵn chưa (NT6)

Thứ tự: **hệ đang chạm** → **Horcrux** (`Foundations/`, `Utilities/`, `Composites/`, `docs/`, `Plans/`) → **dự án** → **package** (trùng thì dùng Horcrux, đề xuất gộp bản dự án). Hệ/module mới hay Plan lập bảng *"Đã khảo sát"* (*nguồn · lấy gì · không lấy, vì sao*); sửa nhỏ khảo sát chỗ chạm. Soát quyết định cũ, di sản, grep tên khái niệm cả repo; mở rộng trên code/Plan sẵn có (*phụ thuộc Plan nào*); script một lần chạy `-h` công cụ trước; nhận kiểu từ nguồn (tra cứu › Khảo sát).

## Có cần không (NT2)

Mỗi bậc cấu trúc (`code-design` › Hình dạng), guard (`code-design` › Bất biến) hay tham số (có caller truyền khác mặc định) trả bằng **nhu cầu đang có thật** (*xoá đi hỏng ở đâu?*); không code việc authoring (NT5); tối ưu khó đọc chờ số đo (NT3). Thêm sau **rẻ** → 1 dòng *Mở rộng sau* · sửa sau **đắt** (chữ ký, chiều phụ thuộc, cấu trúc) → làm ngay.

## Đặt ở đâu — dự án hay Horcrux (NT4, NT6, NT7, NT8)

**Đề xuất:** phần chung vs lớp nối · vì sao chung · được–mất · ≥ 2 use case khác game/hệ · caller thứ hai (chưa duyệt → ở dự án, *Mở rộng sau*). **Chỗ đặt:** độc lập → `Foundations/` hoặc `Utilities/` · ghép hệ Horcrux → `Composites/` · SDK → `Vendors/<Vendor>/` · domain → dự án · chung + từ vựng → **tách** (NT8; `code-design` › tra cứu › Module).

**Ai gõ:** Editor (`#if UNITY_EDITOR`, assembly Editor, `Tools~`, test) và tài liệu/luật (`lessons`) → **agent sửa thẳng** Horcrux, developer review diff. **Code runtime C#** → **developer tự gõ**:
- **Không gấp:** **Plan** (`docs` › Plan) vào `Plans/` → developer tự gõ Horcrux → dự án dùng Horcrux.
- **Ưu tiên tiến độ:** ① khi làm và lặp thử, agent **chỉ viết bản tạm** gom một chỗ ở dự án (1 dòng *Mở rộng sau* / Bàn giao), **không** viết/sync `Plans/*.md` theo từng lượt sửa · ② **bản tạm đã kiểm ổn định** (hoặc developer yêu cầu) mới xuất **Plan** vào `Plans/` 1 lần · ③ developer tự gõ Horcrux · ④ chuyển sang Horcrux, xoá bản tạm (grep sạch tên tạm, compile sạch).

## Tra cứu — `reuse-gate/reference.md`

| Chạm | Mục |
|---|---|
| eval/đo asset, tool hỏng, soát trùng, port/di sản, CS0121 | Khảo sát |
| remote config, persistence, dữ liệu có kiểu | Dữ liệu có kiểu |
| chuyển từ bản tạm sang Horcrux | Chuyển bản tạm |
