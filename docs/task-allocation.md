# Phân công và bàn giao

| Thành viên và nhánh | Nhiệm vụ | Tiêu chí nghiệm thu | Sản phẩm bàn giao |
|---|---|---|---|
| TV1 · `tv1/streaming` | Giữ Compose, `streaming/`, cấu hình chung, Git và tích hợp. Chốt kiểm thử OBS/LAN. | Clone trên máy riêng chạy được Compose và pipeline FFmpeg. OBS publish hai track. Một thiết bị LAN phát được hình và tiếng từ MediaMTX khi Flask tắt. | Bản nền dùng chung, hướng dẫn chạy, kết quả smoke test và minh chứng OBS/LAN khi đã thử. |
| TV2 · `tv2/web-player` | Sở hữu `web/`. Nối Flask, HTML/CSS/JS và hls.js, xử lý trạng thái, lỗi và số liệu trình phát. | Phát được một luồng. DevTools xác nhận request HLS trực tiếp tới MediaMTX. Kiểm tra trạng thái chờ, bắt đầu phát, dừng nguồn, phát lại và CORS. | Mã web, hướng dẫn tái lập và minh chứng trình duyệt. [Hướng dẫn TV2](../web/README.md) |
| TV3 · `tv3/experiments` | Sở hữu `experiments/`. Xây dựng kịch bản FFmpeg/ffprobe, quan sát Wireshark và phân tích dữ liệu. | Tái lập được ba kịch bản đã duyệt, ghi dữ liệu thật theo lượt và nêu điều kiện, đơn vị, sai số. | Script, kịch bản, bảng tổng hợp và minh chứng gọn. [Hướng dẫn TV3](../experiments/README.md) |

## Quy ước nhánh

TV1 cung cấp URL Git nội bộ và commit nền đã duyệt trên nhánh mặc định. Từ checkout ở commit đó, mỗi người tạo đúng một nhánh theo bảng. Ví dụ cho TV2:

```bash
git switch -c tv2/web-player
```

Nếu TV1 đã tạo nhánh trên remote, dùng `git switch --track origin/tv2/web-player` từ clone mới, thay tên nhánh theo vai trò. Mỗi người làm việc trong phần sở hữu và gửi TV1 nhánh hoặc commit kèm hướng dẫn tái lập để review vào nhánh nền. Khi cần đổi URL, encoder hoặc giao thức, trao đổi với TV1 để cập nhật cấu hình mẫu, README và sơ đồ cùng lúc.

## Trạng thái lúc bàn giao

- **M0 đã đạt.** Compose và cấu hình MediaMTX đã được xác thực. Skeleton Flask và hls.js cục bộ sẵn sàng.
- **M1 tự động đã đạt trên localhost.** FFmpeg publish H.264/AAC vào `mystream`, ffprobe đọc được RTMP/HLS, master và media playlist hợp lệ, MPEG-TS có `EXTINF` 2 giây, media sequence tăng và CORS hoạt động. Đã thử phát, dừng, phát lại và dọn publisher.
- **M1 OBS trên localhost đã đạt.** TV1 xác nhận Chrome phát hình webcam, MediaMTX nhận H.264/AAC và smoke test đã đọc luồng OBS thực. Xem [kết quả và cảnh báo về target duration](../streaming/README.md#kết-quả-m1-trên-localhost).
- **M1 còn xác nhận thiết bị LAN.** TV1 kiểm tra hình và tiếng từ một thiết bị khác phát trực tiếp qua MediaMTX. [Checklist LAN](../streaming/README.md#kiểm-thử-từ-điện-thoại-hoặc-laptop-trong-lan)

TV2 và TV3 bắt đầu ngay bằng Compose trên loopback và publisher FFmpeg trên máy riêng. TV1 phối hợp buổi kiểm tra LAN riêng và các buổi cần nhiều thiết bị hoặc trình phát web.
