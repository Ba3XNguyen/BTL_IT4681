# Phân công và bàn giao

| Thành viên và nhánh | Nhiệm vụ | Tiêu chí nghiệm thu | Sản phẩm bàn giao |
|---|---|---|---|
| TV1 · `tv1/streaming` | Giữ Compose, `streaming/`, cấu hình chung, Git và tích hợp. Chốt kiểm thử OBS/LAN. | Clone trên máy riêng chạy được Compose và pipeline FFmpeg. OBS publish hai track. Một thiết bị LAN phát được hình và tiếng từ MediaMTX khi Flask tắt. | Bản nền dùng chung, hướng dẫn chạy, kết quả smoke test và minh chứng OBS/LAN khi đã thử. |
| TV2 · `tv2/web-player` | Sở hữu `web/`. Nối Flask, HTML/CSS/JS và hls.js, xử lý trạng thái, lỗi và số liệu trình phát. | Phát được một luồng. DevTools xác nhận request HLS trực tiếp tới MediaMTX. Kiểm tra trạng thái chờ, bắt đầu phát, dừng nguồn, phát lại và CORS. | Mã web, hướng dẫn tái lập và minh chứng trình duyệt. [Hướng dẫn TV2](../web/README.md) |
| TV3 · `tv3/experiments` | Sở hữu `experiments/`. Xây dựng kịch bản FFmpeg/ffprobe, quan sát Wireshark và phân tích dữ liệu. | Tái lập được ba kịch bản đã duyệt, ghi dữ liệu thật theo lượt và nêu điều kiện, đơn vị, sai số. | Script, kịch bản, bảng tổng hợp và minh chứng gọn. [Hướng dẫn TV3](../experiments/README.md) |

## Quy ước nhánh

TV1 cung cấp URL Git nội bộ và commit nền đã duyệt trên nhánh mặc định. Khi bắt đầu nhiệm vụ, mỗi người tự tạo nhánh theo bảng từ commit nền. Ví dụ cho TV2:

```bash
git switch -c tv2/web-player
```

Mỗi người làm việc trong phần sở hữu và gửi TV1 nhánh hoặc commit kèm hướng dẫn tái lập để review vào nhánh nền. Khi cần đổi URL, encoder hoặc giao thức, trao đổi với TV1 để cập nhật cấu hình mẫu, README và sơ đồ cùng lúc.

## Trạng thái lúc bàn giao

- **M0 đã đạt.** Compose và cấu hình MediaMTX đã được xác thực. Skeleton Flask và hls.js cục bộ sẵn sàng.
- **M1 đã hoàn thành.** Pipeline FFmpeg và OBS đạt trên localhost. TV1 xác nhận laptop và điện thoại phát qua MediaMTX trong LAN. Điện thoại phát được hình và tiếng, log xác nhận hai phiên từ hai địa chỉ IP. Cảnh báo `EXT-X-TARGETDURATION` là hạn chế cần theo dõi. [Biên bản nghiệm thu M1](../streaming/README.md#nghiệm-thu-m1)

TV2 và TV3 có thể bắt đầu bằng Compose trên loopback và publisher FFmpeg trên máy riêng. TV1 phối hợp các buổi cần nhiều thiết bị hoặc trình phát web.
