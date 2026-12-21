# Kiến trúc hệ thống

```mermaid
flowchart LR
    A[Webcam và microphone] --> B[OBS mã hóa H.264/AAC]
    C[Nguồn testsrc2 và sine] --> D[FFmpeg mã hóa H.264/AAC]
    B -->|RTMP TCP 1935| E[MediaMTX ingest]
    D -->|RTMP TCP 1935| E
    E -->|runOnOnline, RTMP nội bộ| F[FFmpeg chuyển mã 720p/480p/360p]
    F --> G[Cắt segment MPEG-TS, master và media playlist]
    G --> S[(Volume media: hls/ đang live, vod/ đã lưu)]
    S --> N[Nginx HTTP 8080]
    H[Flask cổng 5000] -->|Trang, URL master playlist, URL danh sách VOD| I[Trình duyệt]
    I -->|GET playlist và segment cổng 8080| N
    N -->|M3U8 và MPEG-TS| I
    I --> J[hls.js chọn mức theo băng thông và phát trong video]
```

## Hai chặng truyền thông và khối xử lý ở giữa

1. **Ingest.** OBS hoặc FFmpeg thu nhận hoặc sinh tín hiệu, mã hóa H.264/AAC rồi publish theo RTMP vào một path cố định: `person1` đến `person5`. Profile smoke test là 1280×720, 25 fps, 2.000 kbps video và keyframe mỗi 2 giây; các phép đo A–E dùng nguồn 1280×720, 30 fps, 3.000 kbps có in đồng hồ (`experiments/scripts/fake-camera-clock.sh`). Mỗi path chỉ nhận publisher đầu tiên cho tới khi người đó ngắt kết nối.
2. **Xử lý trong HLS server.** Khi một path có người phát, MediaMTX chạy `streaming/transcode.sh`. FFmpeg kéo lại luồng qua RTMP nội bộ, chuyển mã ra ba mức 720p 2.800 kbps, 480p 1.400 kbps và 360p 800 kbps cùng AAC 128 kbps, ép keyframe mỗi 2 giây để ranh giới segment của ba mức thẳng hàng, cắt segment MPEG-TS 2 giây và ghi master playlist cùng ba media playlist vào `/var/www/hls/personN/`. Ở chế độ `event`, playlist giữ mọi segment; khi người phát dừng, FFmpeg ghi `#EXT-X-ENDLIST` và script chuyển cả phiên sang `/var/www/vod/personN/<giờ UTC>/` thành bản ghi VOD.
3. **Phân phối.** Nginx phục vụ các file trong volume `media` qua HTTP: `/hls/` không cache vì playlist đổi mỗi segment, `/vod/` cho cache một ngày vì bản ghi không đổi nữa, `/api/vod/personN/` trả danh sách bản ghi dạng JSON. Flask dựng sảnh năm kênh; trình duyệt kiểm tra master playlist để hiện LIVE/OFFLINE rồi tải playlist và segment của kênh người xem chọn trực tiếp từ Nginx. hls.js đo băng thông qua từng segment để chọn mức, đệm, giải mã và trình diễn.

## Giao tiếp

| Điểm kết nối | Giá trị |
|---|---|
| Publisher Person N | `rtmp://<máy-chủ>:1935/personN` |
| Master playlist Person N | `http://<máy-chủ>:8080/hls/personN/master.m3u8` (ba mức `720p/`, `480p/`, `360p/`) |
| Bản ghi VOD | `http://<máy-chủ>:8080/vod/personN/<YYYYMMDDTHHMMSSZ>/master.m3u8` |
| Danh sách bản ghi | `http://<máy-chủ>:8080/api/vod/personN/` (JSON) |
| Trang Flask | `WEB_ORIGIN=http://<máy-chủ>:5000` |
| Trang qua Nginx (profile `web`, `demo`) | `http://<máy-chủ>:8080/`: Nginx chuyển tới container `web`, link HLS tương đối; dùng khi chia sẻ qua Tailscale |
| HTML | `<video id="live-video" data-hls-url="…">`, `<section id="vod-section" data-vod-api-url="…" data-vod-base-url="…">` |
| CORS | Nginx chỉ trả `Access-Control-Allow-Origin` cho `WEB_ORIGIN` và loopback cổng 5000. Cổng khác nhau tạo ra origin khác nhau. Trang mở qua cổng 8080 cùng origin với HLS nên không cần CORS. |

HLS thường phát hành segment hoàn chỉnh. LL-HLS phân phối thêm partial segment và có khả năng chờ cập nhật playlist. Demo dùng HLS thường với segment 2 giây do FFmpeg cắt đúng tại keyframe ép mỗi 2 giây. Kiểm tra thời lượng thực tế qua `#EXTINF` và độ thẳng hàng giữa các mức bằng `experiments/scripts/check-hls.py`. So sánh MPEG-DASH, mô hình phân phối từ Cloud và hướng ứng dụng AI nằm trong phần lý thuyết.

Tham khảo [MediaMTX v1.22.1](https://github.com/bluenviron/mediamtx/blob/v1.22.1/mediamtx.yml), [FFmpeg HLS muxer](https://ffmpeg.org/ffmpeg-formats.html#hls-2), [Nginx autoindex](https://nginx.org/en/docs/http/ngx_http_autoindex_module.html), [RFC 8216](https://www.rfc-editor.org/rfc/rfc8216.html) và [LL-HLS](https://developer.apple.com/documentation/http-live-streaming/enabling-low-latency-http-live-streaming-hls).
