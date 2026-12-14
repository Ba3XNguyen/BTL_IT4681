# Kế hoạch triển khai

| Mốc | Ngày | Đầu ra và cách nghiệm thu |
|---|---|---|
| M0 · Nền tảng | 1 | Bộ khung, biến môi trường, Compose đã ghim và cấu hình MediaMTX hợp lệ. Có skeleton Flask, nguồn FFmpeg và hướng dẫn để mỗi thành viên tự chạy. Kiểm tra `docker compose config -q`, MediaMTX `--validate-conf` đúng phiên bản và log khởi động khi có daemon. |
| M1 · RTMP/HLS độc lập | 2 | **Hoàn thành.** FFmpeg và OBS lần lượt phát `mystream`. Log và ffprobe xác nhận H.264/AAC. Playlist và segment tải được, sequence tiến, laptop và điện thoại trong LAN phát trực tiếp từ MediaMTX. [Kết quả và hạn chế theo dõi](../streaming/README.md#nghiệm-thu-m1) |
| M2 · Tích hợp web | 3 | TV2 nối hls.js và xử lý trạng thái đang chờ, đang phát, mất luồng, phát lại. DevTools xác nhận tải trực tiếp từ MediaMTX, CORS hợp lệ và phát được hình tiếng từ thiết bị LAN. |
| M3 · Thực nghiệm | 4–5 | Chạy ba kịch bản có số liệu thật. Xem ổn định cùng lúc trên ít nhất hai thiết bị trong 3 phút. Có log, ảnh hoặc bản ghi, thông tin cấu hình và bảng từng lượt. |
| M4 · Báo cáo và tổng duyệt | 6–7 | Thành viên khác chạy lại từ checkout sạch. Hoàn chỉnh báo cáo, slide và demo. Cả ba thành viên có phần trình bày và thảo luận. |

## Thực nghiệm

1. **Phiên HLS.** Theo dõi RTMP trên cổng 1935, GET playlist/segment trên 8888 và những lúc bắt đầu xem, pause, resume, dừng publisher. Ghi sequence và thời lượng theo `#EXTINF`.
2. **Bitrate và chất lượng.** Dùng cùng nguồn, kiểm soát điều kiện mạng và so sánh cấu hình 1.000 với 2.000 kbps. Lặp ít nhất ba lần mỗi cấu hình. Tách bitrate cài đặt, bitrate media tính từ segment, lưu lượng mạng và nhận xét về hình ảnh hoặc gián đoạn.
3. **Độ trễ đầu cuối.** Dùng cùng một đồng hồ nguồn, ghi đồng hồ gốc và đồng hồ trên màn hình phát trong cùng ảnh/video. Lặp ít nhất ba lần, ghi từng giá trị, trung bình và độ phân giải của phép đo.

## Nhịp làm việc hàng ngày

| Ngày | TV1 | TV2 | TV3 |
|---|---|---|---|
| 1 | Môi trường, Compose, hợp đồng URL | Skeleton Flask và điểm tích hợp | Nguồn tổng hợp và bảng ghi |
| 2 | RTMP/HLS và OBS độc lập | Nối player vào URL đã kiểm tra | Đọc playlist và metadata |
| 3 | Tích hợp LAN, CORS | Trạng thái và khôi phục phát | Chạy thử kịch bản |
| 4 | Điều phối phiên nhiều client | Kiểm thử trình duyệt | Bắt gói và đo bitrate |
| 5 | Hỗ trợ đo độ trễ | Kiểm tra thống kê trình phát | Tổng hợp độ trễ và sai số |
| 6 | Kiểm tra tái lập và ghép báo cáo | Hoàn thiện minh chứng web | Đối chiếu dữ liệu và nhận xét |
| 7 | Tổng duyệt pipeline | Trình bày client | Trình bày phương pháp và số liệu |
