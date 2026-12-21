# Kết quả thực nghiệm

Lưu bảng đã tổng hợp và minh chứng gọn ở đây sau khi có dữ liệu. Mỗi lượt ghi kịch bản, cấu hình, thiết bị, điều kiện mạng, đơn vị đo và mã minh chứng. Giữ dữ liệu thô trong `raw/`.

## Lần đo ngày 20/12/2026

Đây là số liệu dùng trong báo cáo (Chương 4) và slide. Cần đọc cùng điều kiện đo:

- Một máy ảo Ubuntu 24.04, 4 vCPU. Server và người xem cùng máy, qua localhost, nên số liệu phản ánh hành vi của pipeline, chưa phản ánh mạng LAN hay Wi-Fi.
- Pipeline của repo chạy bằng binary, **chưa qua Docker**: MediaMTX 1.22.1 với `streaming/mediamtx.yml` và `streaming/transcode.sh` của repo, FFmpeg 6.1.1 (image dùng 8.1.4), nginx 1.24 với cấu hình dựng từ `streaming/nginx/default.conf.template` (image dùng 1.30.9).
- Người xem: Chrome headless với hls.js 1.7.5 trên một trang đo riêng, điều khiển bằng Puppeteer. Phép đo nhiều người xem ở mục cuối thêm (N − 1) tiến trình FFmpeg kéo mức 720p.
- Nguồn: `scripts/fake-camera-clock.sh` (1280×720, 30 fps, H.264 3.000 kbps, AAC 128 kbps). Giờ trong khung hình đọc bằng OCR.
- `HLS_SEGMENT_SECONDS=2`. Kịch bản A, D, E chạy với `HLS_PLAYLIST=event` (mặc định); kịch bản C, phần playlist cửa sổ trượt ở B và hai phép đo thêm chạy với `HLS_PLAYLIST=live`.

Nên chạy lại trên máy nhóm bằng `docker compose up -d --build` trước khi dùng làm kết quả cuối.

| Kịch bản | Kết quả |
|---|---|
| A · Phiên truyền thông và hai luồng | Phiên RTMP của camera, tính từ gói SYN: handshake xong sau 0,6 ms, `connect` 44 ms, `createStream` 88 ms, `publish("person1")` 132 ms, dữ liệu hình và tiếng từ khoảng 0,19 s. FFmpeg chuyển mã mở kết nối RTMP thứ hai để đọc luồng sau 1,7 s; `master.m3u8` có sau 5,6 s. Luồng vào cổng 1935 trung bình 3,14 Mbit/s, đều và liên tục; FFmpeg kéo lại qua RTMP nội bộ cũng 3,14 Mbit/s. Luồng ra cổng 8080 cho 1 người xem 720p trung bình 2,95 Mbit/s, đi thành từng đợt: mỗi 2 giây 1 request playlist và 1 request segment (10 + 10 request trong 20 giây). |
| B · Các khối của HLS server | Encode: master playlist có ba mức, `BANDWIDTH` 3,22 / 1,68 / 1,02 Mbit/s; ffprobe cho thấy mỗi segment ở cả ba mức có 60 khung, 1 keyframe, khung đầu là khung I cùng một mốc thời gian, dài 2,000 s. Segmenter: segment 720p khoảng 711–746 KB, 480p 381–412 KB, 360p 237–256 KB, mỗi 2 giây mỗi mức thêm một file; chế độ `event` giữ mọi segment từ `seg_00000`, chế độ `live` giữ 6 segment, `MEDIA-SEQUENCE` tăng từ 5 lên 7 sau 4 giây, trên đĩa mỗi mức có 7 file. Distribution: Nginx trả `application/vnd.apple.mpegurl` và `video/mp2t`, `Cache-Control: no-cache`, `Access-Control-Allow-Origin: http://127.0.0.1:5000`. CPU: FFmpeg 57,6% một nhân, MediaMTX 1,5%, Nginx dưới 0,1%. |
| C · ABR | Cùng lịch giới hạn 185 giây (không giới hạn, 2,5 / 1,5 / 0,8 Mbit/s mỗi mức 35 s từ giây 40 đến 145, rồi bỏ giới hạn). Ba mức: 5 lần dừng hình, tổng 7,3 s; hls.js hạ xuống 480p rồi 360p và chỉ dừng hình khi còn 0,8 Mbit/s. Bản một mức `0ea1ca2` (HLS của MediaMTX, khoảng 3,3 Mbit/s): 11 lần, tổng 61,0 s, bắt đầu dừng hình ngay khi giới hạn 2,5 Mbit/s. CPU FFmpeg chuyển mã khoảng 57% một nhân; bản gốc chỉ chuyển tiếp, MediaMTX khoảng 1,6%. |
| D · VOD | Ở chế độ `event` khi đang live, người xem tua về đầu phiên được (cách mép live khoảng 76 s sau khi tua). Phiên 60,73 s, 31 segment mỗi mức, tổng 43,5 MB cho ba mức (720p 23,6 MB, 480p 12,3 MB, 360p 7,6 MB): khoảng 43 MB mỗi phút (5,7 Mbit/s), 2,6 GB mỗi giờ cho một kênh. FFmpeg thoát 1,1 s sau khi dừng phát; phiên có trong `vod/person1/<giờ UTC>/` với playlist `VOD` và `#EXT-X-ENDLIST` sau 10,1 s; phát lại khởi động sau 0,22 s, không dừng hình. |
| E · Độ trễ | Segment 2 giây, cùng phiên với A: đồng hồ trong hình so với giờ máy xem cho 6,69 s (8 lần lấy mẫu trong 21 giây, lệch nhau dưới 0,01 s); hls.js tự báo 6,20 s. Vào xem 6 lần ở các thời điểm khác nhau trong chu kỳ segment: 6,23–7,90 s, trung bình 7,03 s. |

## Số liệu đo thêm, không thuộc năm kịch bản

Hai phép đo dưới đây chạy cùng ngày, cùng môi trường; báo cáo và slide chỉ nhắc kết luận.

- **Độ trễ theo độ dài segment** (6 lần vào xem mỗi độ dài): segment 1 s cho 3,25–4,09 s (trung bình 3,77 s); 2 s cho 6,23–7,90 s (7,03 s); 4 s cho 13,12–15,85 s (14,33 s); 6 s cho 18,64–23,65 s (21,18 s). Trung bình bằng khoảng 3,5 lần độ dài segment: segment ngắn thì trễ thấp hơn.
- **Nhiều người xem** (1 Chrome và N − 1 tiến trình FFmpeg kéo mức 720p, đo 60 s): 1 / 5 / 10 / 20 người xem cần Nginx gửi ra 2,98 / 15,66 / 30,14 / 60,68 Mbit/s (60 / 310 / 596 / 1.199 request mỗi phút). CPU Nginx 0,1–0,2%, MediaMTX 1,3–1,4%, FFmpeg 56–62% một nhân, gần như không đổi. Băng thông ra tăng theo số người xem nên khi đông người cần CDN.
