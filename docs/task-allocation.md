# Phân công và bàn giao

| Thành viên và nhánh | Nhiệm vụ | Tiêu chí nghiệm thu | Sản phẩm bàn giao |
|---|---|---|---|
| TV1 · `tv1/streaming` | Giữ Compose, `streaming/` (MediaMTX, FFmpeg chuyển mã ba mức, Nginx), cấu hình chung, Git và tích hợp. Chốt kiểm thử OBS/LAN. | Clone trên máy riêng chạy được Compose và pipeline FFmpeg. OBS publish hai track. Một thiết bị LAN phát được hình và tiếng từ Nginx cổng 8080 khi Flask tắt. Dừng phát thì phiên được lưu thành VOD. | Bản nền dùng chung, hướng dẫn chạy, kết quả smoke test và minh chứng OBS/LAN khi đã thử. |
| TV2 · `tv2/web-player` | Sở hữu `web/`. Nối Flask, HTML/CSS/JS và hls.js, xử lý trạng thái, lỗi và số liệu trình phát. | Phát được một luồng. DevTools xác nhận request HLS trực tiếp tới Nginx. Kiểm tra trạng thái chờ, bắt đầu phát, dừng nguồn, phát lại và CORS. | Mã web, hướng dẫn tái lập và minh chứng trình duyệt. [Hướng dẫn TV2](../web/README.md) |
| TV3 · `tv3/experiments` | Sở hữu `experiments/`. Xây dựng kịch bản FFmpeg/ffprobe, quan sát Wireshark và phân tích dữ liệu. | Tái lập được năm kịch bản A–E trong [kế hoạch](implementation-plan.md#thực-nghiệm), ghi dữ liệu thật theo lượt và nêu điều kiện, đơn vị, sai số. | Script, kịch bản, bảng tổng hợp và minh chứng gọn. [Hướng dẫn TV3](../experiments/README.md) |

## Quy ước nhánh

TV1 cung cấp URL Git nội bộ và commit nền đã duyệt trên nhánh mặc định. Khi bắt đầu nhiệm vụ, mỗi người tự tạo nhánh theo bảng từ commit nền. Ví dụ cho TV2:

```bash
git switch -c tv2/web-player
```

Mỗi người làm việc trong phần sở hữu và gửi TV1 nhánh hoặc commit kèm hướng dẫn tái lập để review vào nhánh nền. Khi cần đổi URL, encoder hoặc giao thức, trao đổi với TV1 để cập nhật cấu hình mẫu, README và sơ đồ cùng lúc.

## Trạng thái lúc bàn giao

- **M0 đã đạt.** Compose và cấu hình MediaMTX đã được xác thực. Skeleton Flask và hls.js cục bộ sẵn sàng.
- **M1 đã hoàn thành** ở bản đầu (HLS có sẵn của MediaMTX, cổng 8888). Pipeline FFmpeg và OBS đạt trên localhost. TV1 xác nhận laptop và điện thoại phát qua MediaMTX trong LAN. Điện thoại phát được hình và tiếng, log xác nhận hai phiên từ hai địa chỉ IP. Cảnh báo `EXT-X-TARGETDURATION` là hạn chế đã ghi nhận. [Biên bản nghiệm thu M1](../streaming/README.md#nghiệm-thu-m1)
- **Bản hiện tại: FFmpeg ba mức, Nginx cổng 8080, VOD.** Đã chạy thử ngày 20/12/2026 trên Ubuntu 24.04 bằng binary (MediaMTX 1.22.1, FFmpeg 6.1.1, nginx 1.24): phát trực tiếp, chọn mức trên trang Flask, ABR tự hạ xuống 360p khi giới hạn băng thông, lưu VOD sau khi dừng phát và lưu phiên dở khi server tắt đột ngột đều đạt. Số liệu năm kịch bản A–E đo trong cùng môi trường. **Chưa xác nhận bằng Docker Compose** (image dùng FFmpeg 8.1.4 và nginx 1.30.9) và chưa thử trên máy nhóm hay thiết bị LAN; cần chạy `docker compose up -d --build`, smoke test và một lượt OBS/LAN. [Kết quả thực nghiệm](../experiments/results/README.md)

TV2 và TV3 có thể bắt đầu bằng Compose trên loopback và publisher FFmpeg trên máy riêng. TV1 phối hợp các buổi cần nhiều thiết bị hoặc trình phát web.
