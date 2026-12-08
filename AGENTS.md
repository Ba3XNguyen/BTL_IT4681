# Hướng dẫn làm việc · IT4681 Đề tài 15

## Mục tiêu và phạm vi

Xây dựng và giải thích phiên livestream HLS trên LAN với một nguồn phát `mystream` và 2–3 thiết bị xem. Báo cáo trình bày lý thuyết MPEG-DASH, phân phối từ Cloud và ứng dụng AI. Hồ sơ thực nghiệm lấy số liệu từ phép đo thật, lưu điều kiện đo, minh chứng và giới hạn.

Giữ phạm vi triển khai trong đề bài và các milestone đã duyệt. Thay đổi giao tiếp hoặc phạm vi cần được nhóm thống nhất trước. Database, tài khoản, chat, frontend framework, cloud/CDN và Live ABR nằm ngoài phạm vi nền tảng.

## Kiến trúc và quy ước

- OBS hoặc FFmpeg mã hóa H.264/AAC 720p, 25 fps, video mặc định 2.000 kbps, keyframe mỗi 2 giây. RTMP/TCP ingest dùng cổng 1935.
- MediaMTX chạy bằng Compose, tái đóng gói thành HLS MPEG-TS và phân phối HTTP ở cổng 8888. Mục tiêu thời lượng segment là 2 giây. Chỉ publisher đầu tiên được giữ `mystream` cho tới khi ngắt kết nối.
- Flask phục vụ trang trên cổng 5000 và truyền `HLS_URL` qua `data-hls-url`. Trình duyệt tải HLS từ MediaMTX. hls.js được phục vụ từ `web/static/vendor/`.
- Dùng cấu hình loopback hoặc LAN qua `.env.example`. CORS dùng `WEB_ORIGIN`. Ghim image và dependency. Kiểm tra RTMP/HLS độc lập trước khi tích hợp player.
- Giữ nguyên `references/` và chỉ chia sẻ tài liệu trong phạm vi được phép. Chỉ đưa cấu hình mẫu lên Git. Giữ bí mật, video lớn, PCAP, môi trường ảo và dữ liệu thô ở ngoài Git. Chỉ push khi được chủ dự án yêu cầu.

## Phân công

| Thành viên | Phạm vi sở hữu và bàn giao |
|---|---|
| TV1 | `compose.yaml`, `.env.example`, `streaming/`, `README.md`, `AGENTS.md`, `docs/architecture.md`. Quản lý kiến trúc, Git, OBS, RTMP/HLS và tích hợp. |
| TV2 | `web/`. Phát triển Flask, HTML/CSS/JS, trình phát, trạng thái, lỗi và thống kê client. |
| TV3 | `experiments/`. Phát triển FFmpeg/ffprobe, quy trình Wireshark, bảng đo và phân tích minh chứng. |
| Cả nhóm | `docs/implementation-plan.md`, `docs/task-allocation.md` và `docs/report/`. Mỗi thành viên phụ trách nội dung báo cáo và slide tương ứng. |

Dùng nhánh `tv1/streaming`, `tv2/web-player` hoặc `tv3/experiments` theo [phân công](docs/task-allocation.md). Dùng script nguồn thử và Compose trên máy cá nhân khi làm việc khác khung giờ. Khi đổi cấu hình chung, cập nhật hướng dẫn và báo cho người dùng giao tiếp đó.
