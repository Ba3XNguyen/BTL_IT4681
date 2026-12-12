# Web · TV2

Nhánh `tv2/web-player`. Phụ trách `web/` và sản phẩm M2. Tạo nhánh từ bản nền TV1 bàn giao theo [quy ước nhánh](../docs/task-allocation.md).

## Chạy độc lập

Chạy MediaMTX và nguồn FFmpeg trong hai terminal theo [README gốc](../README.md). Mở terminal thứ ba tại thư mục gốc để chạy Flask:

```bash
set -a
. ./.env
set +a
python3 -m venv .venv
.venv/bin/python -m pip install -r web/requirements.txt
.venv/bin/python -m flask --app web.app run --host "$BIND_IP" --port 5000
```

Mở `WEB_ORIGIN`. Trang hiện tại có giao diện player responsive, nạp hls.js cục bộ và đọc URL từ thuộc tính `data-hls-url`. Dùng `python3 experiments/scripts/check-hls.py` khi nguồn FFmpeg/OBS đang phát để xác nhận MediaMTX trước khi gỡ lỗi trình phát.

## Giao tiếp và phần việc

- Route `/` render `templates/index.html`. Player lấy URL bằng `document.querySelector('#live-video').dataset.hlsUrl`. Khi URL rỗng, trang hiện cảnh báo cấu hình `HLS_URL`. URL phải truy cập được từ máy chạy trình duyệt.
- CSS nằm trong `static/css/style.css` và JavaScript trong `static/js/player.js`. hls.js được nạp cục bộ qua `url_for('static', filename='vendor/hls.min.js')`. Player ưu tiên HLS native, sau đó dùng `Hls.isSupported()` để chạy hls.js.
- Player hiển thị các trạng thái khởi tạo, kết nối, sẵn sàng phát, đang phát, đang đệm, mất nguồn và lỗi. Lỗi mạng được retry theo cấp độ 1, 2 và 5 giây; người xem có thể dùng nút thử lại.
- Trình duyệt lấy playlist và segment trực tiếp từ MediaMTX. Giữ `WEB_ORIGIN` khớp scheme, host và cổng trang Flask. Dùng DevTools để kiểm tra HTTP và CORS.

## Nghiệm thu và bàn giao M2

- Nguồn FFmpeg/OBS phát được hình và tiếng trên trang. DevTools cho thấy thư viện nạp từ Flask và các tài nguyên HLS đến trực tiếp từ MediaMTX.
- Kiểm tra khi mở trang trước lúc publish, khi nguồn bắt đầu, khi nguồn dừng và khi nguồn phát lại. Ghi hành vi trạng thái, lỗi và thao tác thử lại. Ghi trình duyệt đã kiểm tra và liệu trình duyệt dùng HLS native hay hls.js.
- Bàn giao mã trong `web/`, lệnh tái lập, trình duyệt đã thử và minh chứng ngắn cho các tình huống trên. Ghi riêng bước kiểm thử trên thiết bị LAN nếu vẫn đang chờ.
