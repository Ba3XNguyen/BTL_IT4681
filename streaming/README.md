# MediaMTX

Stack dùng `bluenviron/mediamtx:1.22.1` và [tệp cấu hình upstream cùng phiên bản](https://github.com/bluenviron/mediamtx/blob/v1.22.1/mediamtx.yml). Docker Compose mount `mediamtx.yml` chỉ đọc. HLS sử dụng MPEG-TS, cửa sổ tối đa 7 segment, mục tiêu tối thiểu 2 giây mỗi segment và bắt đầu đóng gói khi publisher sẵn sàng. MediaMTX giữ các segment HLS trong bộ nhớ. Thời lượng đo được phụ thuộc khoảng cách IDR.

## Kiểm tra pipeline bằng FFmpeg

1. Khởi động MediaMTX và nạp `.env` theo [README gốc](../README.md). Các lệnh trong mục này chạy từ thư mục gốc. Trong một terminal, dùng `docker compose logs -f mediamtx` để theo dõi ingest.
2. Khi nguồn đang tắt, chạy `curl -sS -L -o /dev/null -w '%{http_code}\n' "$HLS_URL"`. Kết quả dự kiến là HTTP 404 sau khi theo redirect nếu có.
3. Mở terminal riêng, nạp `.env` rồi chạy `bash experiments/scripts/publish-test.sh`. Log MediaMTX cần có `is publishing to path 'mystream'` và `2 tracks (H264, MPEG-4 Audio)`.
4. Khi nguồn đang phát, chạy các lệnh bên dưới. Smoke test đợi media sequence tiến sau lần đọc media playlist đầu tiên, với thời hạn 25 giây cho vòng lặp. Nó dùng `WEB_ORIGIN` để kiểm tra CORS trên master playlist, media playlist và segment. Cờ `--strict-ffmpeg` yêu cầu target 2 giây và `EXTINF` trong khoảng 1,9–2,1 giây cho nguồn FFmpeg có GOP cố định.
5. Nhấn Ctrl+C trong terminal FFmpeg. Chạy lại curl ở bước 2 để xác nhận HTTP 404. Khởi động lại script và xác nhận playlist trả HTTP 200. Nhấn Ctrl+C lần nữa khi kiểm tra xong.

```bash
timeout 15s ffprobe -v error -show_streams -of json "$RTMP_URL"
timeout 15s ffprobe -v error -show_streams -of json "$HLS_URL"
python3 experiments/scripts/check-hls.py --strict-ffmpeg
```

## Cách đọc thời lượng segment

| Giá trị | Ý nghĩa |
|---|---|
| `hlsSegmentDuration: 2s` | Thời lượng tối thiểu cấu hình trong MediaMTX. Vị trí khung IDR và timestamp của nguồn ảnh hưởng đến vị trí cắt thực tế. |
| `#EXT-X-TARGETDURATION` | Ngưỡng nguyên, tính bằng giây, cho toàn media playlist. Theo RFC 8216, mỗi `EXTINF` làm tròn đến giây gần nhất phải nhỏ hơn hoặc bằng ngưỡng này. Giá trị phải giữ ổn định giữa các lần tải cùng playlist. |
| `#EXTINF` | Thời lượng MediaMTX công bố cho từng segment, có thể có phần thập phân. Ví dụ 2,40 giây làm tròn thành 2 giây và hợp lệ khi target là 2. |

Chế độ mặc định in min/max/mean của `EXTINF`. Nó cảnh báo khi target khác mức cấu hình 2 giây hoặc khi một segment lệch hơn 0,1 giây. Kiểm tra vẫn thất bại nếu có lỗi cấu trúc playlist, `EXTINF` vượt target sau khi làm tròn, target thay đổi trong lượt thử, media sequence lùi hoặc ngừng tiến, CORS sai hay segment không đạt kiểm tra MPEG-TS.

[RFC 8216 §4.3.3.1](https://www.rfc-editor.org/rfc/rfc8216.html#section-4.3.3.1) · [RFC 8216 §6.2.1](https://www.rfc-editor.org/rfc/rfc8216.html#section-6.2.1) · [Cấu hình MediaMTX v1.22.1](https://github.com/bluenviron/mediamtx/blob/v1.22.1/mediamtx.yml)

## Kiểm thử OBS Studio

1. Dừng FFmpeg để giải phóng `mystream`. Mở OBS, thêm **Video Capture Device** và chọn webcam. Thêm **Audio Input Capture** nếu microphone chưa xuất hiện trong Audio Mixer. Nói thử để kiểm tra đồng hồ mức âm thanh.
2. Vào **Settings → Stream**. Chọn **Service → Custom**. Nhập `rtmp://127.0.0.1:1935/mystream` vào **Server** nếu OBS và MediaMTX cùng máy ở chế độ loopback. Khi MediaMTX bind địa chỉ LAN, dùng `rtmp://IP_LAN:1935/mystream` với IP thực của máy chủ. Để trống **Stream Key**.
3. Vào **Settings → Video**. Chọn **Output (Scaled) Resolution** là **1280×720** và **Common FPS Values** là **25**.
4. Vào **Settings → Output**, chọn **Output Mode → Advanced**, rồi mở tab **Streaming**. Chọn encoder **x264 (H.264)**, **Rate Control → CBR**, **Bitrate → 2000 Kbps**, **Keyframe Interval → 2 s** và **CPU Usage Preset → veryfast**. Chọn **Audio Track 1** và encoder **AAC** nếu có bộ chọn audio encoder. Có thể đặt bitrate của Track 1 là **160 Kbps** ở tab **Audio**.
5. Nhấn **Apply → OK → Start Streaming**. Kiểm tra log MediaMTX có thông báo publish vào `mystream` và cả H264 lẫn MPEG-4 Audio. Mở trang MediaMTX để xem webcam và nghe microphone. Chạy `python3 experiments/scripts/check-hls.py` và các lệnh ffprobe ở trên để kiểm tra HTTP, CORS và codec. Chọn **Stop Streaming** khi xong.

[Hướng dẫn RTMP của MediaMTX cho OBS](https://mediamtx.org/docs/publish/obs-studio)

## Kết quả M1 trên localhost

- **FFmpeg:** Compose, ingest, H.264/AAC, HLS MPEG-TS, CORS và vòng đời phát/dừng/phát lại đã được xác nhận. Cửa sổ đo nguồn FFmpeg có bảy segment dài 2,000 giây.
- **OBS:** TV1 xác nhận Chrome hiển thị webcam. Log MediaMTX nhận hai track và ffprobe trên HLS xác nhận H.264 High 1280×720/25 fps và AAC-LC 48 kHz stereo. Bốn lượt smoke test đọc luồng OBS đều đạt. Mỗi cửa sổ có bảy segment với target 3 giây. Trên bốn cửa sổ, thời lượng nhỏ nhất là 2,000 giây, lớn nhất là 2,400 giây và trung bình từng cửa sổ từ 2,189 đến 2,343 giây. Media sequence tiến trong cả bốn lượt. Chế độ nghiêm dành cho FFmpeg báo lệch profile khi thử trên OBS.
- **Điểm cần theo dõi:** Log MediaMTX ghi một cảnh báo target đổi từ 2 lên 3 giây trước các lượt trên. Trong từng lượt đọc lại, target ổn định ở 3 giây. Còn chờ kiểm tra phát trên thiết bị thứ hai trong LAN.

## Kiểm thử từ điện thoại hoặc laptop trong LAN

1. Trên máy chủ, chạy `ip -brief -4 address`, lấy IPv4 của giao diện LAN đang dùng. Cập nhật bốn giá trị trong `.env` theo [cấu hình LAN ở README gốc](../README.md), rồi chạy `docker compose up -d mediamtx`. Dùng `docker compose ps mediamtx` để xác nhận hai cổng đã bind IP LAN.
2. Trên máy phát, nạp lại `.env` rồi chạy FFmpeg hoặc cấu hình OBS với RTMP URL của IP LAN. Flask có thể tắt cho toàn bộ phép thử.
3. Kết nối thiết bị xem vào cùng LAN. Trên thiết bị đó, mở `http://IP_LAN:8888/mystream/` và bấm Play. Xác nhận hình chuyển động và nghe tiếng. Có thể dùng URL `http://IP_LAN:8888/mystream/index.m3u8` trực tiếp trong client HLS như VLC.
4. Nếu trang không mở được, thử cùng URL trên máy chủ bằng IP LAN. Sau đó kiểm tra thiết bị xem có cùng mạng, Wi-Fi có bật chế độ cô lập thiết bị và firewall có cho phép client tới TCP 8888. Dùng LAN tin cậy cho demo.

Trang MediaMTX kiểm tra đường phân phối HTTP trực tiếp. Để kiểm tra quyền đọc chéo origin dành cho Flask sau này, chạy smoke test với `HLS_URL` và `WEB_ORIGIN` LAN đã nạp, kể cả lúc Flask tắt.
