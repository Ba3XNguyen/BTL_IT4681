# Kiến trúc hệ thống

```mermaid
flowchart LR
    A[Webcam và microphone] --> B[OBS mã hóa H.264/AAC]
    C[Nguồn testsrc2 và sine] --> D[FFmpeg mã hóa H.264/AAC]
    B -->|RTMP TCP 1935| E[MediaMTX ingest]
    D -->|RTMP TCP 1935| E
    E --> F[MediaMTX tạo segment MPEG-TS và playlist]
    F --> G[MediaMTX HTTP distribution]
    H[Flask cổng 5000] -->|Trang và địa chỉ HLS| I[Trình duyệt]
    I -->|GET playlist và segment cổng 8888| G
    G -->|M3U8 và MPEG-TS| I
    I --> J[hls.js hoặc HLS native phát trong video]
```

## Hai chặng truyền thông

1. **Ingest.** OBS hoặc FFmpeg thu nhận hoặc sinh tín hiệu, mã hóa H.264/AAC rồi publish theo RTMP vào một path cố định: `person1` đến `person5`. Cấu hình thử là 1280×720, 25 fps, 2.000 kbps video và keyframe mỗi 2 giây. Mỗi path chỉ nhận publisher đầu tiên cho tới khi người đó ngắt kết nối.
2. **Phân phối.** MediaMTX tiếp nhận đồng thời các path đang có nguồn, tái đóng gói mỗi path thành HLS MPEG-TS, tạo playlist trượt và phục vụ các yêu cầu HTTP. Flask dựng sảnh năm kênh, trình duyệt kiểm tra playlist để hiện LIVE/OFFLINE rồi tải playlist và segment của kênh người xem chọn trực tiếp từ MediaMTX. hls.js hoặc trình phát HLS native phối hợp với trình duyệt để đệm, giải mã và trình diễn.

## Giao tiếp

| Điểm kết nối | Giá trị |
|---|---|
| Publisher Person N | `rtmp://<máy-chủ>:1935/personN` |
| Playlist HLS Person N | `http://<máy-chủ>:8888/personN/index.m3u8` |
| Trang Flask | `WEB_ORIGIN=http://<máy-chủ>:5000` |
| HTML | `<video id="live-video" data-hls-url="…">` |
| CORS | MediaMTX cho phép origin Flask theo `.env`. Cổng khác nhau tạo ra origin khác nhau. |

HLS thường phát hành segment hoàn chỉnh. LL-HLS phân phối thêm partial segment và có khả năng chờ cập nhật playlist. Demo dùng HLS thường với mục tiêu tối thiểu 2 giây mỗi segment. Kiểm tra thời lượng thực tế qua `#EXTINF` và dùng hồ sơ encoder để giải thích ảnh hưởng của khung IDR. So sánh MPEG-DASH, mô hình phân phối từ Cloud và hướng ứng dụng AI nằm trong phần lý thuyết.

Tham khảo [MediaMTX v1.22.1](https://github.com/bluenviron/mediamtx/blob/v1.22.1/mediamtx.yml), [RFC 8216](https://www.rfc-editor.org/rfc/rfc8216.html) và [LL-HLS](https://developer.apple.com/documentation/http-live-streaming/enabling-low-latency-http-live-streaming-hls).
