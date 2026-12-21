# Thực nghiệm · TV3

Nhánh `tv3/experiments`. Phụ trách `experiments/` và sản phẩm M3. Tạo nhánh từ bản nền TV1 bàn giao theo [quy ước nhánh](../docs/task-allocation.md).

## Chạy độc lập

Làm theo [quy trình khởi chạy trên máy riêng](../README.md#chạy-thử-trên-máy-riêng). README gốc có lệnh phát nguồn, ffprobe và smoke test cho Bash và PowerShell. Hai cách phát cùng profile `testsrc2` và `sine`, H.264/AAC 720p/25 fps, video 2.000 kbps và 50 frame/GOP. Có thể đổi đích bằng `RTMP_URL`. Nhấn **Ctrl+C** để kết thúc publisher.

Các lượt thử dùng FFmpeg có thể chạy chỉ với Compose và các terminal trên máy của TV3. Dùng [OBS](../streaming/README.md#kiểm-thử-obs-studio) khi một kịch bản cần hình và âm thanh thực từ webcam và microphone.

Các kịch bản đo A–E dùng nguồn có in đồng hồ `scripts/fake-camera-clock.sh` (1280×720, 30 fps, H.264 3.000 kbps, AAC 128 kbps) thay cho `publish-test.sh`, để đọc được giờ của máy phát trong từng khung hình (kịch bản E). Script nhận URL RTMP làm tham số hoặc dùng `RTMP_URL`; đặt `FONT` tới một font TrueType khi chạy ngoài Ubuntu.

Smoke test kiểm tra master playlist có ít nhất ba mức (`--min-variants`), từng media playlist, MPEG-TS, segment mới xuất hiện, thời lượng segment, độ thẳng hàng giữa các mức và CORS. Script chấp nhận cả playlist `EVENT` (mặc định, segment được nối thêm) lẫn cửa sổ trượt (`HLS_PLAYLIST=live`, media sequence tăng). Dùng chế độ mặc định khi đọc nguồn OBS. Cả hai chế độ in min/max/mean của `EXTINF` của từng mức. Có thể quan sát HTTP (`docker compose logs -f nginx`) và RTMP, chuẩn bị kịch bản trước khi TV2 hoàn thành player, và ghi rõ trình phát dùng cho mỗi lượt. [Vòng đời một phiên và cách đọc log](../streaming/README.md#vòng-đời-một-phiên-phát)

## Năm kịch bản

| Kịch bản | Minh họa | Cách đo |
|---|---|---|
| A · Phiên truyền thông và hai luồng | Luồng từ camera lên server (RTMP 1935) và luồng đến người xem (HTTP 8080) trong cùng một phiên | Bắt gói hai cổng bằng Wireshark/tshark; đặt các bản tin RTMP cạnh request `.m3u8`, `.ts`; vẽ thông lượng theo thời gian |
| B · Các khối của HLS server | Encode ba mức, Segmenter sinh segment và playlist, Nginx phát file | Master playlist, ffprobe segment từng mức, `ls` thư mục segment, playlist `event` và `live`, header HTTP, CPU từng tiến trình |
| C · ABR | Băng thông giảm 2,5 → 1,5 → 0,8 Mbit/s rồi bỏ giới hạn | Giới hạn trong DevTools (Network → Throttling) hoặc Chrome DevTools Protocol; ghi mức, số lần và thời gian dừng hình; so với bản một mức `0ea1ca2` |
| D · VOD | Tua lại khi đang live; phiên được lưu sau khi dừng phát | Thời gian từ lúc dừng tới khi phiên có ở `/vod/personN/`, dung lượng mỗi phút, phát lại và tua |
| E · Độ trễ | Độ trễ đầu cuối với segment 2 giây | Đồng hồ trong hình so với giờ máy xem trên cùng một ảnh chụp |

Chi tiết điều kiện và cách ghi nằm trong [kế hoạch](../docs/implementation-plan.md#thực-nghiệm). Kết quả của lần đo ngày 20/12/2026 ở [results](results/README.md).

## Nghiệm thu và bàn giao M3

- Viết kịch bản, điều kiện kiểm soát, lệnh chạy và phương pháp ghi cho năm kịch bản A–E trong [kế hoạch](../docs/implementation-plan.md#thực-nghiệm). Chuẩn bị trên loopback rồi phối hợp TV1/TV2 để thu các mẫu cần webcam, thiết bị LAN hoặc trang Flask.
- Ghi từng lượt, cấu hình, phiên bản công cụ, thiết bị, điều kiện mạng, đơn vị và mã minh chứng. Tách bitrate cấu hình khỏi giá trị đo, và phân biệt độ trễ đầu cuối với thời gian khởi phát. Ghi sai số và nguyên nhân của các lượt lỗi từ quan sát thực tế.
- Bàn giao script hoặc lệnh tái lập, bảng kết quả thật đã tổng hợp, minh chứng gọn và nhận xét. Kết quả kiểm tra M1 là xác nhận pipeline, còn dữ liệu đánh giá M3 được lấy từ các phiên đo của TV3.

| Thư mục | Mục đích |
|---|---|
| `scripts/` | `publish-test.sh` (nguồn smoke test), `fake-camera-clock.sh` (nguồn có đồng hồ cho phép đo), `check-hls.py` (smoke test HLS). |
| `results/` | Bảng kết quả đã tổng hợp, cấu hình, thông tin phiên thử và minh chứng gọn. |
| `captures/` | Packet capture cục bộ. Capture và dữ liệu thô được bỏ qua trong Git. |

Lưu video và dữ liệu thô ở `experiments/data/` hoặc `experiments/results/raw/`. Khi chia sẻ capture, dùng nơi lưu trữ nội bộ được nhóm thống nhất và dẫn mã tham chiếu trong bảng.
