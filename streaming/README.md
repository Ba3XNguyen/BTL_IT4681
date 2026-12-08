# MediaMTX

Stack dùng `bluenviron/mediamtx:1.22.1` và [tệp cấu hình upstream cùng phiên bản](https://github.com/bluenviron/mediamtx/blob/v1.22.1/mediamtx.yml). Docker Compose mount `mediamtx.yml` chỉ đọc. HLS sử dụng MPEG-TS, cửa sổ tối đa 7 segment, mục tiêu tối thiểu 2 giây mỗi segment và bắt đầu đóng gói khi publisher sẵn sàng. MediaMTX giữ các segment HLS trong bộ nhớ. Thời lượng đo được phụ thuộc khoảng cách IDR.

## Kiểm tra pipeline bằng FFmpeg

1. Khởi động MediaMTX và nạp `.env` theo [README gốc](../README.md). Các lệnh trong mục này chạy từ thư mục gốc. Trong một terminal, dùng `docker compose logs -f mediamtx` để theo dõi ingest.
2. Khi nguồn đang tắt, chạy `curl -sS -L -o /dev/null -w '%{http_code}\n' "$HLS_URL"`. Kết quả dự kiến là HTTP 404 sau khi theo redirect nếu có.
3. Mở terminal riêng, nạp `.env` rồi chạy `bash experiments/scripts/publish-test.sh`. Log MediaMTX cần có `is publishing to path 'mystream'` và `2 tracks (H264, MPEG-4 Audio)`.
4. Khi nguồn đang phát, chạy các lệnh bên dưới. Smoke test chờ tối đa khoảng 25 giây để quan sát cửa sổ playlist trượt sau khi đọc được media playlist. Nó dùng `WEB_ORIGIN` để kiểm tra header CORS trên master playlist, media playlist và segment. Phép thử nguồn mặc định chấp nhận `EXTINF` từ 1,9 đến 2,1 giây quanh mục tiêu 2 giây.
5. Nhấn Ctrl+C trong terminal FFmpeg. Chạy lại curl ở bước 2 để xác nhận HTTP 404. Khởi động lại script và xác nhận playlist trả HTTP 200. Nhấn Ctrl+C lần nữa khi kiểm tra xong.

```bash
timeout 15s ffprobe -v error -show_streams -of json "$RTMP_URL"
timeout 15s ffprobe -v error -show_streams -of json "$HLS_URL"
python3 experiments/scripts/check-hls.py
```

## Kiểm thử OBS Studio

1. Dừng FFmpeg để giải phóng `mystream`. Mở OBS, thêm **Video Capture Device** và chọn webcam. Thêm **Audio Input Capture** nếu microphone chưa xuất hiện trong Audio Mixer. Nói thử để kiểm tra đồng hồ mức âm thanh.
2. Vào **Settings → Stream**. Chọn **Service → Custom**. Nhập `rtmp://127.0.0.1:1935/mystream` vào **Server** nếu OBS và MediaMTX cùng máy ở chế độ loopback. Khi MediaMTX bind địa chỉ LAN, dùng `rtmp://IP_LAN:1935/mystream` với IP thực của máy chủ. Để trống **Stream Key**.
3. Vào **Settings → Video**. Chọn **Output (Scaled) Resolution** là **1280×720** và **Common FPS Values** là **25**.
4. Vào **Settings → Output**, chọn **Output Mode → Advanced**, rồi mở tab **Streaming**. Chọn encoder **x264 (H.264)**, **Rate Control → CBR**, **Bitrate → 2000 Kbps**, **Keyframe Interval → 2 s** và **CPU Usage Preset → veryfast**. Chọn **Audio Track 1** và encoder **AAC** nếu có bộ chọn audio encoder. Có thể đặt bitrate của Track 1 là **160 Kbps** ở tab **Audio**.
5. Nhấn **Apply → OK → Start Streaming**. Kiểm tra log MediaMTX có thông báo publish vào `mystream` và cả H264 lẫn MPEG-4 Audio. Mở trang MediaMTX để xem webcam và nghe microphone. Dùng smoke test và ffprobe ở trên để kiểm tra HTTP, CORS và codec. Chọn **Stop Streaming** khi xong.

[Hướng dẫn RTMP của MediaMTX cho OBS](https://mediamtx.org/docs/publish/obs-studio)

## Kiểm thử từ điện thoại hoặc laptop trong LAN

1. Trên máy chủ, chạy `ip -brief -4 address`, lấy IPv4 của giao diện LAN đang dùng. Cập nhật bốn giá trị trong `.env` theo [cấu hình LAN ở README gốc](../README.md), rồi chạy `docker compose up -d mediamtx`. Dùng `docker compose ps mediamtx` để xác nhận hai cổng đã bind IP LAN.
2. Trên máy phát, nạp lại `.env` rồi chạy FFmpeg hoặc cấu hình OBS với RTMP URL của IP LAN. Flask có thể tắt cho toàn bộ phép thử.
3. Kết nối thiết bị xem vào cùng LAN. Trên thiết bị đó, mở `http://IP_LAN:8888/mystream/` và bấm Play. Xác nhận hình chuyển động và nghe tiếng. Có thể dùng URL `http://IP_LAN:8888/mystream/index.m3u8` trực tiếp trong client HLS như VLC.
4. Nếu trang không mở được, thử cùng URL trên máy chủ bằng IP LAN. Sau đó kiểm tra thiết bị xem có cùng mạng, Wi-Fi có bật chế độ cô lập thiết bị và firewall có cho phép client tới TCP 8888. Dùng LAN tin cậy cho demo.

Trang MediaMTX kiểm tra đường phân phối HTTP trực tiếp. Để kiểm tra quyền đọc chéo origin dành cho Flask sau này, chạy smoke test với `HLS_URL` và `WEB_ORIGIN` LAN đã nạp, kể cả lúc Flask tắt.
