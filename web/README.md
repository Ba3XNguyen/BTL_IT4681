# Web · TV2

TV2 phụ trách `web/` và sản phẩm M2. Web Client được tích hợp từ nhánh `feat/livestream-player`. [Phân công và quy ước nhánh](../docs/task-allocation.md)

## Chạy độc lập

[Cài đặt môi trường](../README.md#cài-đặt-môi-trường) rồi [chạy MediaMTX và nguồn FFmpeg trên máy riêng](../README.md#chạy-thử-trên-máy-riêng). TV2 có thể dùng nguồn tổng hợp trong suốt quá trình phát triển. Mở terminal thứ ba tại thư mục gốc và [nạp `.env` theo hệ điều hành](../README.md#lấy-mã-nguồn-và-cấu-hình) trước khi chạy Flask.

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

Mở `WEB_ORIGIN` trên máy đang chạy stack. Để xem từ thiết bị khác, dùng [cấu hình LAN](../README.md#chạy-trên-lan). Bấm **Play** nếu trình duyệt chặn tự động phát. Khi nguồn phát đã hoạt động trở lại, bấm **Thử kết nối lại** nếu nút xuất hiện. Dùng [lệnh kiểm tra HLS theo hệ điều hành](../README.md#3-xác-nhận-rtmp-và-hls) để xác nhận MediaMTX trước khi gỡ lỗi trình phát. Bỏ cờ `--strict-ffmpeg` khi kiểm tra nguồn OBS.

## Giao tiếp và phần việc

- Route `/` render `templates/index.html`. Sảnh hiển thị các path cố định trong `STREAM_CHANNELS`; mỗi card kiểm tra playlist HLS mỗi 10 giây và liên kết tới `/?channel=personN`. Player lấy URL của kênh chọn bằng `document.querySelector('#live-video').dataset.hlsUrl`. `HLS_BASE_URL` phải truy cập được từ máy chạy trình duyệt.
- CSS nằm trong `static/css/style.css` và JavaScript trong `static/js/player.js`. hls.js được nạp cục bộ qua `url_for('static', filename='vendor/hls.min.js')`. Player ưu tiên HLS native, sau đó dùng `Hls.isSupported()` để chạy hls.js.
- Player hiển thị các trạng thái khởi tạo, kết nối, sẵn sàng phát, đang phát, đang đệm, mất nguồn và lỗi. Các lượt thử lại do player lên lịch có thời gian chờ lần lượt là 1, 2 và 5 giây. Nút **Thử kết nối lại** bắt đầu một lượt kết nối mới.
- Trình duyệt lấy playlist và segment trực tiếp từ MediaMTX. Giữ `WEB_ORIGIN` khớp scheme, host và cổng trang Flask. Dùng DevTools để kiểm tra HTTP và CORS.

## Nghiệm thu và bàn giao M2

- Nguồn FFmpeg/OBS phát được hình và tiếng trên trang. DevTools cho thấy thư viện nạp từ Flask và các tài nguyên HLS đến trực tiếp từ MediaMTX.
- Kiểm tra khi mở trang trước lúc publish, khi nguồn bắt đầu, khi nguồn dừng và khi nguồn phát lại. Ghi hành vi trạng thái, lỗi và thao tác thử lại. Ghi trình duyệt đã kiểm tra và liệu trình duyệt dùng HLS native hay hls.js.
- Bàn giao mã trong `web/`, lệnh tái lập, trình duyệt đã thử và minh chứng ngắn cho các tình huống trên. Ghi riêng bước kiểm thử trên thiết bị LAN nếu vẫn đang chờ.
