# Web · TV2

Nhánh `tv2/web-player`. Phụ trách `web/` và sản phẩm M2. Tạo nhánh từ bản nền TV1 bàn giao theo [quy ước nhánh](../docs/task-allocation.md).

## Chạy độc lập

Chạy MediaMTX và nguồn FFmpeg trên máy riêng theo [README gốc](../README.md#chạy-thử-trên-máy-riêng). TV2 có thể dùng nguồn tổng hợp trong suốt quá trình phát triển. Mở terminal thứ ba tại thư mục gốc và [nạp `.env` theo hệ điều hành](../README.md#lấy-mã-nguồn-và-cấu-hình) trước khi chạy Flask.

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

Mở `WEB_ORIGIN`. Bản nền hiển thị trang và thẻ video có `data-hls-url`. Khi nguồn FFmpeg đang phát, dùng [smoke test theo hệ điều hành](../README.md#3-xác-nhận-rtmp-và-hls) để xác nhận MediaMTX trước khi gỡ lỗi trình phát.

## Giao tiếp và phần việc

- Route `/` render `templates/index.html`. Lấy URL bằng `document.querySelector('#live-video').dataset.hlsUrl`. Khi URL rỗng, trang hiện hướng dẫn cấu hình `HLS_URL`. URL phải truy cập được từ máy chạy trình duyệt.
- Đặt CSS trong `static/css/` và JavaScript trong `static/js/`. Nạp hls.js cục bộ qua `url_for('static', filename='vendor/hls.min.js')`. Dùng `Hls.isSupported()` và lựa chọn HLS native khi trình duyệt hỗ trợ.
- Trình duyệt lấy playlist và segment trực tiếp từ MediaMTX. Giữ `WEB_ORIGIN` khớp scheme, host và cổng trang Flask. Dùng DevTools để kiểm tra HTTP và CORS.

## Nghiệm thu và bàn giao M2

- Nguồn FFmpeg phát được hình và tiếng trên trang. DevTools cho thấy thư viện nạp từ Flask và các tài nguyên HLS đến trực tiếp từ MediaMTX.
- Kiểm tra khi mở trang trước lúc publish, khi nguồn bắt đầu, khi nguồn dừng và khi nguồn phát lại. Ghi hành vi trạng thái, lỗi và thao tác thử lại. Ghi trình duyệt đã kiểm tra nếu có dùng HLS native.
- Bàn giao mã trong `web/`, lệnh tái lập, trình duyệt đã thử và minh chứng ngắn cho các tình huống trên. Ghi riêng bước kiểm thử trên thiết bị LAN nếu vẫn đang chờ.
