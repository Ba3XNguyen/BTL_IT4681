# Web · TV2

TV2 phụ trách `web/` và sản phẩm M2. Web Client được tích hợp từ nhánh `feat/livestream-player`. [Phân công và quy ước nhánh](../docs/task-allocation.md)

## Chạy độc lập

[Cài đặt môi trường](../README.md#cài-đặt-môi-trường) rồi [chạy stack MediaMTX, FFmpeg, Nginx và nguồn FFmpeg trên máy riêng](../README.md#chạy-thử-trên-máy-riêng). TV2 có thể dùng nguồn tổng hợp trong suốt quá trình phát triển. Mở terminal thứ ba tại thư mục gốc và [nạp `.env` theo hệ điều hành](../README.md#lấy-mã-nguồn-và-cấu-hình) trước khi chạy Flask.

**Ubuntu · Bash**

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r web/requirements.txt
.venv/bin/python -m flask --app web.app run --host "$BIND_IP" --port 5000
```

**Windows · PowerShell**

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r web/requirements.txt
.\.venv\Scripts\python.exe -m flask --app web.app run --host "$env:BIND_IP" --port 5000
```

Mở `WEB_ORIGIN` trên máy đang chạy stack. Để xem từ thiết bị khác, dùng [cấu hình LAN](../README.md#chạy-trên-lan). Bấm **Play** nếu trình duyệt chặn tự động phát. Khi nguồn phát đã hoạt động trở lại, bấm **Thử kết nối lại** nếu nút xuất hiện. Dùng [lệnh kiểm tra HLS theo hệ điều hành](../README.md#3-xác-nhận-rtmp-và-hls) để xác nhận web server HLS trước khi gỡ lỗi trình phát. Bỏ cờ `--strict-ffmpeg` khi kiểm tra nguồn OBS.

## Giao tiếp và phần việc

- Route `/` render `templates/index.html`. Sảnh hiển thị các path cố định trong `STREAM_CHANNELS`; mỗi card kiểm tra master playlist mỗi 10 giây và liên kết tới `/?channel=personN`. Player lấy master playlist của kênh chọn (`HLS_BASE_URL/hls/personN/master.m3u8`) bằng `document.querySelector('#live-video').dataset.hlsUrl`. `HLS_BASE_URL` phải truy cập được từ máy chạy trình duyệt. Đặt `HLS_BASE_URL=auto` để dùng cùng host mà người xem đã gõ để mở trang, với cổng `HLS_PORT` (mặc định 8080); container `web` trong Compose ([chạy nhanh](../README.md#chạy-nhanh-bằng-một-lệnh)) luôn dùng chế độ này. Khi trang được mở qua Nginx ở cổng 8080, Nginx gửi kèm header `X-HLS-Same-Origin: 1` và chế độ auto trả link tương đối (`/hls/...`, `/vod/...`, `/api/vod/...`), nên trang và video cùng một địa chỉ, kể cả khi chia sẻ qua Tailscale.
- CSS nằm trong `static/css/style.css` và JavaScript trong `static/js/player.js`. hls.js được nạp cục bộ qua `url_for('static', filename='vendor/hls.min.js')`. Player dùng hls.js khi `Hls.isSupported()` để đọc được các mức chất lượng; HLS native chỉ là phương án dự phòng cho trình duyệt không có MSE.
- Mục **Chất lượng (ABR)** liệt kê các mức trong master playlist. **Tự động** để hls.js chọn theo băng thông đo được; chọn một mức cụ thể đặt `hls.nextLevel`, đổi ở segment kế tiếp. **Số liệu trình phát** hiện `hls.bandwidthEstimate`, `hls.latency` (khoảng cách tới điểm live), buffer phía trước và số lần đổi mức.
- Mục **Xem lại (VOD)** đọc danh sách phiên từ `data-vod-api-url` (`/api/vod/personN/`, JSON do Nginx `autoindex_format json` sinh) mỗi 15 giây và phát `data-vod-base-url` + `<phiên>/master.m3u8`. Tên phiên là giờ bắt đầu theo UTC, trang đổi sang giờ máy xem.
- Player hiển thị các trạng thái khởi tạo, kết nối, sẵn sàng phát, đang phát, đang đệm, mất nguồn, phiên đã kết thúc, đang phát bản ghi và lỗi. Các lượt thử lại do player lên lịch có thời gian chờ lần lượt là 1, 2 và 5 giây. Nút **Thử kết nối lại** bắt đầu một lượt kết nối mới, nút **Quay lại trực tiếp** rời bản ghi.
- Trình duyệt lấy playlist và segment trực tiếp từ Nginx ở cổng 8080. Khi mở trang ở cổng 5000 từ địa chỉ khác loopback, giữ `WEB_ORIGIN` khớp scheme, host và cổng trang Flask; mở trang qua cổng 8080 thì trang và video cùng origin nên không cần CORS. Dùng DevTools để kiểm tra HTTP và CORS.

## Nghiệm thu và bàn giao M2

- Nguồn FFmpeg/OBS phát được hình và tiếng trên trang. DevTools cho thấy thư viện nạp từ Flask và các tài nguyên HLS đến trực tiếp từ Nginx.
- Kiểm tra khi mở trang trước lúc publish, khi nguồn bắt đầu, khi nguồn dừng và khi nguồn phát lại. Ghi hành vi trạng thái, lỗi và thao tác thử lại. Ghi trình duyệt đã kiểm tra và liệu trình duyệt dùng HLS native hay hls.js.
- Bàn giao mã trong `web/`, lệnh tái lập, trình duyệt đã thử và minh chứng ngắn cho các tình huống trên. Ghi riêng bước kiểm thử trên thiết bị LAN nếu vẫn đang chờ.
