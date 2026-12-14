# Thực nghiệm · TV3

Nhánh `tv3/experiments`. Phụ trách `experiments/` và sản phẩm M3. Tạo nhánh từ bản nền TV1 bàn giao theo [quy ước nhánh](../docs/task-allocation.md).

## Chạy độc lập

Làm theo [quy trình khởi chạy trên máy riêng](../README.md#chạy-thử-trên-máy-riêng). README gốc có lệnh phát nguồn, ffprobe và smoke test cho Bash và PowerShell. Hai cách phát cùng profile `testsrc2` và `sine`, H.264/AAC 720p/25 fps, video 2.000 kbps và 50 frame/GOP. Có thể đổi đích bằng `RTMP_URL`. Nhấn **Ctrl+C** để kết thúc publisher.

Các lượt thử dùng FFmpeg có thể chạy chỉ với Compose và các terminal trên máy của TV3. Dùng [OBS](../streaming/README.md#kiểm-thử-obs-studio) khi một kịch bản cần hình và âm thanh thực từ webcam và microphone.

Smoke test kiểm tra master/media playlist, MPEG-TS, media sequence, thời lượng segment và CORS. Dùng chế độ mặc định khi đọc nguồn OBS. Cả hai chế độ in min/max/mean của `EXTINF` trong cửa sổ đã đọc. Có thể quan sát HTTP/RTMP và chuẩn bị kịch bản trước khi TV2 hoàn thành player. Dùng endpoint `/mystream/` trên MediaMTX để phát trực tiếp khi cần, và ghi rõ trình phát dùng cho mỗi lượt. [Quy trình M1](../streaming/README.md)

## Nghiệm thu và bàn giao M3

- Viết kịch bản, điều kiện kiểm soát, lệnh chạy và phương pháp ghi cho ba thử nghiệm trong [kế hoạch](../docs/implementation-plan.md). Chuẩn bị trên loopback rồi phối hợp TV1/TV2 để thu các mẫu cần webcam, thiết bị LAN hoặc trang Flask.
- Ghi từng lượt, cấu hình, phiên bản công cụ, thiết bị, điều kiện mạng, đơn vị và mã minh chứng. Tách bitrate cấu hình khỏi giá trị đo, và phân biệt độ trễ đầu cuối với thời gian khởi phát. Ghi sai số và nguyên nhân của các lượt lỗi từ quan sát thực tế.
- Bàn giao script hoặc lệnh tái lập, bảng kết quả thật đã tổng hợp, minh chứng gọn và nhận xét. Kết quả kiểm tra M1 là xác nhận pipeline, còn dữ liệu đánh giá M3 được lấy từ các phiên đo của TV3.

| Thư mục | Mục đích |
|---|---|
| `scripts/` | Script phát nguồn, kiểm tra metadata và hỗ trợ phép đo. |
| `results/` | Bảng kết quả đã tổng hợp, cấu hình, thông tin phiên thử và minh chứng gọn. |
| `captures/` | Packet capture cục bộ. Capture và dữ liệu thô được bỏ qua trong Git. |

Lưu video và dữ liệu thô ở `experiments/data/` hoặc `experiments/results/raw/`. Khi chia sẻ capture, dùng nơi lưu trữ nội bộ được nhóm thống nhất và dẫn mã tham chiếu trong bảng.
