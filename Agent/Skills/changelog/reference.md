# changelog — tra cứu

## Khuôn

**Sổ tay** — khuôn đã dùng:

```
**Changelog <A>..<B>**

[New]
- <MÃ> <Tính năng>: <cái gì khác, nói bằng thứ người chơi thấy> — test: <màn, cách vào, cheat rút đường>
  + <làm gì> → <thấy gì>

[Fix] · [Change] · [Remove] — cùng dạng

:warning: **Cần chú ý**
- <lưu ý setup: việc phải làm hoặc rủi ro, kèm tên key, cheat, SDK>
```

- Không gắn tag ở đầu từng dòng.
- Mỗi dòng khoảng 10–20 chữ.
- **Đủ mà gọn:** đọc code để rà đủ ca (nhánh, tập user, giá trị biên, xen ngang, khi nào không xảy ra), nhưng chỉ ghi ca QA không tự đoán
  ra từ dòng chính, kèm con số. Thường 0–3 gạch con mỗi tính năng; ca cùng kết quả gộp một dòng; ca hiển nhiên (tắt Sound, chữ không
  tràn, "như cũ") bỏ. Không bịa ca cho đủ.
- **Ghi đúng phạm vi:** thay đổi áp cho cả nhóm (mọi booster, mọi popup) thì nêu cả nhóm; chỉ nêu một món làm ví dụ, QA hiểu là chỉ món
  đó đổi và bỏ sót phần còn lại. Con số có sẵn từ trước A, chỉ để đối chiếu, thì ghi là mặc định để QA không tưởng là mới.
- Đưa cả khối trong khối code markdown: chat hiển thị đã render thì copy mất gạch đầu dòng.
