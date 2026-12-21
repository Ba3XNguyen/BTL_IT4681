# Kế hoạch triển khai

| Mốc | Ngày | Đầu ra và cách nghiệm thu |
|---|---|---|
| M0 · Nền tảng | 1 | Bộ khung, biến môi trường, Compose đã ghim và cấu hình MediaMTX hợp lệ. Có skeleton Flask, nguồn FFmpeg và hướng dẫn để mỗi thành viên tự chạy. Kiểm tra `docker compose config -q`, MediaMTX `--validate-conf` đúng phiên bản và log khởi động khi có daemon. |
| M1 · RTMP/HLS độc lập | 2 | **Hoàn thành** ở bản đầu, khi HLS do MediaMTX tạo ở cổng 8888. FFmpeg và OBS lần lượt phát `mystream`. Log và ffprobe xác nhận H.264/AAC. Playlist và segment tải được, sequence tiến, laptop và điện thoại trong LAN phát trực tiếp từ MediaMTX. [Kết quả và hạn chế theo dõi](../streaming/README.md#nghiệm-thu-m1). Sau M1, HLS chuyển sang FFmpeg ba mức, Nginx cổng 8080 và VOD; trạng thái kiểm thử của bản này ở [phân công](task-allocation.md#trạng-thái-lúc-bàn-giao). |
| M2 · Tích hợp web | 3 | TV2 nối hls.js và xử lý trạng thái đang chờ, đang phát, mất luồng, phát lại. DevTools xác nhận tải trực tiếp từ Nginx cổng 8080, CORS hợp lệ và phát được hình tiếng từ thiết bị LAN. Trang hiện mức đang phát, đổi mức khi giới hạn băng thông và phát lại được phiên đã lưu. |
| M3 · Thực nghiệm | 4–5 | Chạy năm kịch bản A–E có số liệu thật. Xem ổn định cùng lúc trên ít nhất hai thiết bị trong 3 phút. Có log, ảnh hoặc bản ghi, thông tin cấu hình và bảng từng lượt. |
| M4 · Báo cáo và tổng duyệt | 6–7 | Thành viên khác chạy lại từ checkout sạch. Hoàn chỉnh báo cáo, slide và demo. Cả ba thành viên có phần trình bày và thảo luận. |

## Thực nghiệm

Mỗi kịch bản minh họa một kỹ thuật của đề tài trên hệ thống đang chạy. Các kịch bản dùng chung nguồn có in đồng hồ (`experiments/scripts/fake-camera-clock.sh`: 1280×720, 30 fps, H.264 3.000 kbps, AAC 128 kbps), segment 2 giây. Cách ghi từng lượt theo [hướng dẫn thực nghiệm](../experiments/README.md); kết quả tổng hợp ở [experiments/results](../experiments/results/README.md).

1. **A · Phiên truyền thông và hai luồng.** Bắt gói đồng thời cổng 1935 (RTMP, luồng từ camera lên server) và 8080 (HTTP, luồng đến người xem) trong một phiên có một người xem. Ghi các mốc của phiên RTMP (handshake, `connect`, `createStream`, `publish`) và đặt cạnh chuỗi request `.m3u8` và `.ts` của trình duyệt; vẽ thông lượng theo thời gian của từng cổng.
2. **B · Các khối của HLS server.** Trong cùng phiên, ghi bằng chứng của từng khối: master playlist ba mức và ffprobe từng mức (Encode), thư mục segment sinh file mỗi 2 giây và media playlist ở chế độ `event` lẫn `live` cửa sổ trượt (Segmenter), header HTTP của Nginx (Distribution), CPU của MediaMTX, FFmpeg và Nginx.
3. **C · ABR khi giới hạn băng thông.** Cùng một lịch giới hạn băng thông phía trình duyệt (không giới hạn, 2,5, 1,5, 0,8 Mbit/s rồi bỏ giới hạn), so bản hiện tại với bản một mức dùng HLS có sẵn của MediaMTX (commit `0ea1ca2`). Ghi mức đang phát, số lần và tổng thời gian dừng hình.
4. **D · Lưu trữ và VOD.** Ở chế độ `event`, vào xem khi đang live rồi tua về đầu phiên; dừng publisher, đo thời gian tới khi phiên có trong `vod/`, tính dung lượng và phát lại bản ghi.
5. **E · Độ trễ đầu cuối.** Với segment 2 giây, chụp khung hình đang phát và so đồng hồ trong hình với đồng hồ máy xem tại cùng lúc. Ghi giá trị đo, độ trễ do hls.js tự báo và độ phân giải của phép đo.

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
