# Hướng dẫn làm việc · IT4681 Đề tài 15

## Mục tiêu và phạm vi

Xây dựng và giải thích phiên livestream HLS trên LAN với năm kênh `person1` đến `person5`, ba mức chất lượng cho ABR, lưu phiên thành VOD và 2–3 thiết bị xem. Báo cáo trình bày lý thuyết MPEG-DASH, phân phối từ Cloud và ứng dụng AI. Hồ sơ thực nghiệm lấy số liệu từ phép đo thật, lưu điều kiện đo, minh chứng và giới hạn.

Giữ phạm vi triển khai trong đề bài và các milestone đã duyệt. Thay đổi giao tiếp hoặc phạm vi cần được nhóm thống nhất trước. Database, tài khoản, chat, frontend framework và cloud/CDN nằm ngoài phạm vi nền tảng.

## Kiến trúc và quy ước

- OBS hoặc FFmpeg mã hóa H.264/AAC 720p, 25 fps, video mặc định 2.000 kbps, keyframe mỗi 2 giây (profile smoke test; các phép đo A–E dùng nguồn 30 fps, 3.000 kbps có in đồng hồ). RTMP/TCP ingest dùng cổng 1935.
- MediaMTX chạy bằng Compose, chỉ làm ingest RTMP. Chỉ publisher đầu tiên được giữ mỗi path cho tới khi ngắt kết nối. Khi path có người phát, MediaMTX chạy `streaming/transcode.sh`: FFmpeg chuyển mã 720p/480p/360p (2.800/1.400/800 kbps, AAC 128 kbps), ép keyframe và cắt segment MPEG-TS 2 giây, ghi master playlist vào volume `media` (`hls/personN/`). Chế độ `HLS_PLAYLIST=event` chuyển phiên đã kết thúc sang `vod/personN/<giờ UTC>/`.
- Nginx phục vụ volume `media` qua HTTP cổng 8080: `/hls/` không cache, `/vod/` cache một ngày, `/api/vod/personN/` liệt kê bản ghi dạng JSON. CORS chỉ cho `WEB_ORIGIN` và loopback cổng 5000. Khi container `web` chạy, Nginx chuyển `/` tới trang Flask kèm header `X-HLS-Same-Origin: 1`; trang khi đó dùng link HLS tương đối nên trang và video cùng một origin, không cần CORS.
- Flask phục vụ trang trên cổng 5000 và truyền master playlist qua `data-hls-url`, danh sách bản ghi qua `data-vod-api-url`. Trình duyệt tải HLS từ Nginx. hls.js được phục vụ từ `web/static/vendor/` và chọn mức theo băng thông.
- Profile Compose `web` chạy chính trang Flask đó trong container (cổng 5000, `HLS_BASE_URL=auto` lấy host mà người xem đã gõ); profile `demo` thêm camera giả FFmpeg phát vào `person1`. Hai profile không bật mặc định, khi phát triển TV2 vẫn chạy Flask trực tiếp. Chia sẻ qua Tailscale (Serve hoặc Funnel) trỏ vào cổng 8080, không cần sửa `.env`.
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
