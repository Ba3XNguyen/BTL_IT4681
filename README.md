# IT4681 · Đề tài 15 · HLS Live Video Streaming

Bài tập lớn môn Truyền thông đa phương tiện, Đại học Bách khoa Hà Nội. OBS hoặc FFmpeg mã hóa H.264/AAC và gửi RTMP đến MediaMTX. MediaMTX phân phối HLS MPEG-TS qua HTTP. Flask phục vụ trang xem và cấu hình địa chỉ HLS cho trình duyệt.

## Yêu cầu

- Ubuntu, Git, Docker Engine đang chạy và plugin Docker Compose (`docker compose version`).
- Bash, curl, Python 3.12 và FFmpeg có `libx264`, AAC, RTMP cùng ffprobe để chạy kiểm thử trên máy riêng.
- TV2 cần Python `venv` và trình duyệt có DevTools. TV3 dùng Wireshark để phân tích giao thức. OBS dùng cho thử nghiệm webcam/microphone.

## Lấy mã nguồn và cấu hình

Thay giá trị `repo_url` bằng URL Git nội bộ do TV1 cung cấp. Từ checkout mới, tạo nhánh theo [phân công](docs/task-allocation.md). Chạy các lệnh còn lại trong README từ thư mục gốc của checkout.

```bash
repo_url='URL_GIT_NOI_BO'
git clone "$repo_url" IT4681_BTL
cd IT4681_BTL
test -f .env || cp .env.example .env
```

Mặc định, các dịch vụ chỉ mở trên máy đang chạy. Cấu hình nằm trong `.env`.

| Biến | Giá trị mặc định | Bên sử dụng |
|---|---|---|
| `BIND_IP` | `127.0.0.1` | Compose publish RTMP/HLS. Flask dùng khi truyền `--host`. |
| `WEB_ORIGIN` | `http://127.0.0.1:5000` | Compose cấu hình origin được phép ở MediaMTX. `http://localhost:5000` cũng được cho phép. |
| `HLS_URL` | `http://127.0.0.1:8888/mystream/index.m3u8` | Flask truyền vào trang để client sử dụng. |
| `RTMP_URL` | `rtmp://127.0.0.1:1935/mystream` | Publisher FFmpeg và kiểm thử. Dùng cùng URL khi cấu hình OBS. |

Compose tự đọc `.env` ở thư mục gốc. Trong mỗi terminal chạy Flask, publisher hoặc các lệnh kiểm thử, nạp lại các biến sau khi cập nhật `.env`.

```bash
set -a
. ./.env
set +a
```

## Chạy thử trên máy riêng

Mỗi thành viên chạy stack riêng với `.env` mặc định trên loopback. Quy trình dùng nguồn tổng hợp FFmpeg, vì vậy có thể thực hiện vào thời gian riêng mà không cần OBS, webcam, Flask hay máy của TV1.

### 1. Khởi động MediaMTX

```bash
docker compose version
docker info --format '{{.ServerVersion}}'
docker compose config -q
docker compose pull mediamtx
docker compose run --rm --no-deps mediamtx --validate-conf=/mediamtx.yml
docker compose up -d mediamtx
docker compose ps mediamtx
docker compose logs --tail=50 mediamtx
```

Dừng stack bằng `docker compose down`. Khi thay địa chỉ bind hoặc origin trong `.env`, chạy lại `docker compose up -d mediamtx` để Compose áp dụng cấu hình mới.

### 2. Phát nguồn FFmpeg

Mở một terminal ở thư mục gốc, nạp `.env` theo hướng dẫn trên rồi chạy:

```bash
bash experiments/scripts/publish-test.sh
```

Giữ terminal mở trong lúc kiểm tra. Script phát hình thử và âm 1 kHz cho tới khi nhấn **Ctrl+C**. Mỗi thời điểm chỉ sử dụng một publisher cho `mystream`.

### 3. Xác nhận RTMP và HLS

Trong terminal khác đã nạp `.env`, xác nhận log có publisher tại `mystream` và hai track. Chờ có segment đầu tiên, sau đó kiểm tra trong lúc nguồn vẫn phát.

```bash
docker compose logs --tail=50 mediamtx
timeout 15s ffprobe -v error -show_streams -of json "$RTMP_URL"
curl --location --include --header "Origin: $WEB_ORIGIN" "$HLS_URL"
timeout 15s ffprobe -v error -show_streams -of json "$HLS_URL"
python3 experiments/scripts/check-hls.py --strict-ffmpeg
```

MediaMTX có thể redirect trước khi trả master playlist. Smoke test kiểm tra playlist, MPEG-TS, CORS và media sequence, rồi báo min/max/mean của `EXTINF`. Cờ `--strict-ffmpeg` kiểm tra thêm profile 2 giây của nguồn tổng hợp. Với OBS, chạy `python3 experiments/scripts/check-hls.py` để kiểm tra theo RFC 8216 và nhận cảnh báo khi thời lượng lệch cấu hình. Nhấn **Ctrl+C** trong terminal publisher FFmpeg, rồi dùng `docker compose down` nếu đã xong. [Quy trình và kết quả nghiệm thu M1](streaming/README.md)

## Phát triển web trên máy riêng

TV2 chạy Flask từ thư mục gốc, trong terminal đã nạp `.env`.

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r web/requirements.txt
.venv/bin/python -m flask --app web.app run --host "$BIND_IP" --port 5000
```

Mở địa chỉ trong `WEB_ORIGIN`. Trang M0 cung cấp thẻ video và thuộc tính `data-hls-url` để TV2 nối trình phát trong phần công việc của mình. [Hướng dẫn phần web](web/README.md)

## Chạy trên LAN

Lấy IPv4 của máy chủ bằng `ip -brief -4 address`. Trên máy chủ, thay `IP_LAN` trong cả bốn giá trị dưới đây bằng IP thực.

```dotenv
BIND_IP=IP_LAN
WEB_ORIGIN=http://IP_LAN:5000
HLS_URL=http://IP_LAN:8888/mystream/index.m3u8
RTMP_URL=rtmp://IP_LAN:1935/mystream
```

Nạp lại `.env` và chạy `docker compose up -d mediamtx`. Từ thiết bị cùng LAN, mở `http://IP_LAN:8888/mystream/`. Khi publisher chạy trên máy khác, đặt `RTMP_URL` trỏ đến IP máy chủ. Khi thử tích hợp web, khởi động lại Flask với `BIND_IP` mới và mở đúng địa chỉ ghi trong `WEB_ORIGIN`. Dùng LAN tin cậy và kiểm tra AP isolation hoặc firewall nếu thiết bị khác không kết nối được.

## Tài liệu nhóm

- [Kiến trúc và giao tiếp](docs/architecture.md)
- [Milestone và tiêu chí nghiệm thu](docs/implementation-plan.md)
- [Phân công và bàn giao](docs/task-allocation.md)
- [Hướng dẫn phát triển web](web/README.md)
- [Hướng dẫn thực nghiệm](experiments/README.md)

## Trước khi commit

Giữ tài liệu môn học trong `references/` trên máy cá nhân hoặc nơi được phép lưu trữ. Đưa video nguồn và dữ liệu thô vào `experiments/data/` hoặc `experiments/results/raw/`, và lưu packet capture trong `experiments/captures/`. Chỉ commit cấu hình mẫu, tài liệu nhóm, mã nguồn và minh chứng gọn đã rà soát.

Sau khi chọn tệp để stage, kiểm tra danh sách, kích thước thay đổi và các tệp đã được theo dõi dù khớp quy tắc ignore:

```bash
git diff --cached --name-only
git diff --cached --stat
git ls-files -ci --exclude-standard
git ls-files -- references
```

Nếu thấy tài liệu môn học, secret, media hoặc capture ngoài phạm vi chia sẻ, xử lý trước khi bàn giao. Quy tắc ignore chỉ có tác dụng với tệp chưa được theo dõi. Với checkout có lịch sử, TV1 cần kiểm tra các tệp nhạy cảm đã lỡ được commit trước khi chia sẻ.
