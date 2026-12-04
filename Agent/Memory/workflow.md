# workflow — kinh nghiệm

### Cảnh báo "key remote đặt giá trị X thì SDK hỏng" dựa trên giá trị thấy trên console
`2026-12` · vấp 1 · đã đo · đúng với SDK bên thứ ba đọc remote qua cổng provider của chính nó (service locator, adapter)
**Thấy:** đường code hỏng có thật khi key mang giá trị X, giá trị X có trên console, nhưng build hiện tại không chạm được đường đó. **Vì:** SDK chỉ đọc key khi dự án đăng ký provider cho cổng remote của SDK; thiếu thì SDK dùng mặc định, chỉ để lại một dòng log lúc đọc. Giá trị trên console không chứng minh code nào đọc nó.
**Làm:** trước khi lần hậu quả, lần đường đọc: SDK lấy key qua đâu · provider có ai cài và đăng ký không (grep cả `Assets` lẫn package cache) · đọc một lần lúc khởi tạo hay mỗi lần dùng. Kết luận tách hai ý: *đường hỏng có thật* và *bản hiện tại có chạm được không*. Lỗi tiềm ẩn thì đặt `LogError` ở mốc sau khi SDK đã đọc (kiểm lúc dựng service là quá sớm), và ghi vào tài liệu module.
