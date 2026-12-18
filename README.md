# IT4681 · Đề tài 15 · HLS Live Video Streaming

Bài tập lớn môn Truyền thông đa phương tiện, Đại học Bách khoa Hà Nội. OBS hoặc FFmpeg mã hóa H.264/AAC và gửi RTMP đến MediaMTX. MediaMTX phân phối HLS MPEG-TS qua HTTP. Flask phục vụ trang xem và cấu hình địa chỉ HLS cho trình duyệt.

**M1 đã hoàn thành.** TV1 xác nhận smoke test với OBS trên localhost và phát qua MediaMTX trên laptop lẫn điện thoại trong LAN. Cảnh báo `EXT-X-TARGETDURATION` được ghi nhận để theo dõi. [Kết quả nghiệm thu M1](streaming/README.md#nghiệm-thu-m1)

## Cài đặt môi trường

TV2 và TV3 đều cần Git, Docker với Compose, FFmpeg/ffprobe, curl và Python 3.12. TV2 dùng thêm `venv` và DevTools của trình duyệt. TV3 có thể dùng Wireshark khi cần phân tích giao thức. **TV2 và các thực nghiệm dùng FFmpeg của TV3 có thể làm việc hoàn toàn với nguồn tổng hợp.** Chỉ cài OBS khi cần phát webcam hoặc microphone. [Cài và cấu hình OBS](streaming/README.md#kiểm-thử-obs-studio)

### Ubuntu 24.04 LTS

Trên máy mới dùng kho Ubuntu, cài Docker Engine, Compose và các công cụ còn lại.

```bash
sudo apt update
sudo apt install git docker.io docker-compose-v2 ffmpeg python3 python3-venv curl
sudo systemctl start docker
```

Các gói Docker này nằm trong kho `universe`. Nếu máy đã dùng Docker Engine từ kho chính thức của Docker, giữ cách cài đó và dùng gói `docker-compose-plugin` của cùng kho. Khi Docker đã chạy nhưng tài khoản báo thiếu quyền truy cập socket, xem [xử lý lỗi Docker](streaming/README.md#xử-lý-lỗi-thường-gặp). [Hướng dẫn Docker Engine trên Ubuntu](https://docs.docker.com/engine/install/ubuntu/) · [Hướng dẫn plugin Compose](https://docs.docker.com/compose/install/linux/)

### Windows với PowerShell

1. Cài **Docker Desktop for Windows**. Nếu chọn backend WSL 2, làm theo yêu cầu WSL và ảo hóa trong bộ cài. Khi WSL chưa có, mở PowerShell với quyền quản trị và chạy `wsl --install --no-distribution`. Khởi động lại nếu Windows yêu cầu, rồi chạy `wsl --update`. Mở Docker Desktop và đợi Engine sẵn sàng ở chế độ **Linux containers**. Docker Desktop đã có `docker compose`. [Cài Docker Desktop](https://docs.docker.com/desktop/setup/install/windows-install/) · [Lệnh WSL](https://learn.microsoft.com/windows/wsl/basic-commands)
2. Cài Git, FFmpeg/ffprobe và Python 3.12. Nếu thiếu `winget`, cài hoặc cập nhật **App Installer**. Sau bước cài đặt, mở cửa sổ PowerShell mới để nhận PATH và Python Launcher. [WinGet](https://learn.microsoft.com/windows/package-manager/winget/) · [Bản dựng FFmpeg cho Windows](https://ffmpeg.org/download.html#build-windows)

```powershell
winget install --id Git.Git -e --source winget
winget install --id Gyan.FFmpeg -e --source winget
winget install --id Python.Python.3.12 -e --source winget
```

### Kiểm tra sau cài đặt

```text
git --version
docker compose version
docker info --format '{{.ServerVersion}}'
ffmpeg -version
ffprobe -version
```

Kiểm tra Python bằng `python3 --version` trên Ubuntu hoặc `py -3.12 --version` trong PowerShell. Cả hai cần báo Python 3.12. Để kiểm tra bản FFmpeg, chạy `ffmpeg -hide_banner -encoders` và tìm `libx264` cùng `aac`, rồi chạy `ffmpeg -hide_banner -protocols` và tìm `rtmp`.

## Lấy mã nguồn và cấu hình

Thay `URL_GIT_NOI_BO` bằng URL do TV1 cung cấp và đăng nhập bằng tài khoản có quyền đọc repository. Chạy các lệnh còn lại từ thư mục gốc của checkout.

**Ubuntu · Bash**

```bash
repo_url='URL_GIT_NOI_BO'
git clone "$repo_url" IT4681_BTL
cd IT4681_BTL
test -f .env || cp .env.example .env
```

**Windows · PowerShell**

```powershell
$repoUrl = 'URL_GIT_NOI_BO'
git clone $repoUrl IT4681_BTL
Set-Location IT4681_BTL
if (-not (Test-Path -LiteralPath .env)) { Copy-Item .env.example .env }
```

Khi bắt đầu nhiệm vụ, tạo nhánh từ commit nền TV1 bàn giao bằng `git switch -c tv2/web-player` hoặc `git switch -c tv3/experiments` theo vai trò. Lệnh giống nhau trên Bash và PowerShell. Xác nhận nhánh bằng `git branch --show-current`. [Phân công](docs/task-allocation.md)

Mặc định, các dịch vụ chỉ mở trên máy đang chạy. Cấu hình nằm trong `.env`.

| Biến | Giá trị mặc định | Bên sử dụng |
|---|---|---|
| `BIND_IP` | `127.0.0.1` | Compose publish RTMP/HLS. Flask dùng khi truyền `--host`. |
| `WEB_ORIGIN` | `http://127.0.0.1:5000` | Compose cấu hình origin được phép ở MediaMTX. `http://localhost:5000` cũng được cho phép. |
| `HLS_BASE_URL` | `http://127.0.0.1:8888` | Flask ghép playlist HLS cho từng kênh. |
| `RTMP_BASE_URL` | `rtmp://127.0.0.1:1935` | Địa chỉ RTMP chung để cấu hình OBS. |
| `STREAM_CHANNELS` | `person1,person2,person3,person4,person5` | Năm kênh cố định hiện trong sảnh xem. |
| `HLS_URL` | `http://127.0.0.1:8888/person1/index.m3u8` | Playlist kênh mặc định cho smoke test. |
| `RTMP_URL` | `rtmp://127.0.0.1:1935/person1` | Kênh mặc định cho FFmpeg và smoke test. |

Compose tự đọc `.env` ở thư mục gốc. Trong **mỗi terminal** chạy Flask, publisher hoặc lệnh kiểm thử, nạp lại các biến sau khi sửa `.env`.

**Ubuntu · Bash**

```bash
set -a
. ./.env
set +a
```

**Windows · PowerShell**

```powershell
Get-Content -LiteralPath .env | ForEach-Object {
    if ($_ -match '^\s*(BIND_IP|WEB_ORIGIN|HLS_BASE_URL|RTMP_BASE_URL|STREAM_CHANNELS|HLS_URL|RTMP_URL)\s*=\s*(.*?)\s*$') {
        Set-Item -Path "Env:$($Matches[1])" -Value $Matches[2]
    }
}
```

Giữ bốn giá trị trong `.env` ở dạng `KEY=value` như tệp mẫu, với chú thích trên dòng riêng.

## Chạy thử trên máy riêng

Mỗi thành viên chạy stack riêng với `.env` mặc định trên loopback. Quy trình dùng nguồn tổng hợp FFmpeg, vì vậy có thể thực hiện vào thời gian riêng mà không cần OBS, webcam, Flask hay máy của TV1.

### 1. Khởi động MediaMTX

Chạy các lệnh này trong Bash hoặc PowerShell.

```text
docker compose config -q
docker compose pull mediamtx
docker compose run --rm --no-deps mediamtx --validate-conf=/mediamtx.yml
docker compose up -d mediamtx
docker compose ps mediamtx
docker compose logs --tail=50 mediamtx
```

Dừng stack bằng `docker compose down`. Khi thay địa chỉ bind hoặc origin trong `.env`, chạy lại `docker compose up -d mediamtx` để Compose áp dụng cấu hình mới.

### 2. Phát nguồn FFmpeg

Mở terminal thứ hai ở thư mục gốc rồi [nạp `.env`](#lấy-mã-nguồn-và-cấu-hình).

**Ubuntu · Bash**

```bash
bash experiments/scripts/publish-test.sh
```

**Windows · PowerShell**

```powershell
if ($env:RTMP_URL -notmatch '^rtmp://.+') { throw 'Nạp RTMP_URL từ .env trước khi phát.' }
$ffmpegArgs = @(
    '-hide_banner', '-nostdin',
    '-re', '-f', 'lavfi', '-i', 'testsrc2=size=1280x720:rate=25',
    '-re', '-f', 'lavfi', '-i', 'sine=frequency=1000:sample_rate=48000',
    '-map', '0:v:0', '-map', '1:a:0',
    '-c:v', 'libx264', '-preset', 'veryfast', '-tune', 'zerolatency', '-pix_fmt', 'yuv420p',
    '-b:v', '2000k', '-maxrate', '2000k', '-bufsize', '4000k', '-x264-params', 'nal-hrd=cbr',
    '-g', '50', '-keyint_min', '50', '-sc_threshold', '0',
    '-c:a', 'aac', '-profile:a', 'aac_low', '-b:a', '160k', '-ac', '2',
    '-flvflags', 'no_duration_filesize', '-f', 'flv', $env:RTMP_URL
)
ffmpeg @ffmpegArgs
```

Giữ terminal mở trong lúc kiểm tra. Script phát hình thử và âm 1 kHz cho tới khi nhấn **Ctrl+C**. Smoke test mặc định dùng `person1`; mỗi kênh chỉ nhận một publisher tại một thời điểm.

### 3. Xác nhận RTMP và HLS

Trong terminal khác đã nạp `.env`, dùng `docker compose logs --tail=50 mediamtx` để xác nhận có publisher tại `person1` và hai track. Chờ có segment đầu tiên, sau đó kiểm tra trong lúc nguồn vẫn phát.

**Ubuntu · Bash**

```bash
timeout 15s ffprobe -v error -show_streams -of json "$RTMP_URL"
curl --location --include --header "Origin: $WEB_ORIGIN" "$HLS_URL"
timeout 15s ffprobe -v error -show_streams -of json "$HLS_URL"
python3 experiments/scripts/check-hls.py --strict-ffmpeg
```

**Windows · PowerShell**

```powershell
ffprobe -v error -rw_timeout 15000000 -show_streams -of json "$env:RTMP_URL"
curl.exe --location --include --header "Origin: $env:WEB_ORIGIN" "$env:HLS_URL"
ffprobe -v error -rw_timeout 15000000 -show_streams -of json "$env:HLS_URL"
py -3.12 experiments/scripts/check-hls.py --strict-ffmpeg
```

Mở `http://127.0.0.1:8888/person1/` trong trình duyệt trên máy chạy stack, bấm Play và bật tiếng để kiểm tra hình thử và âm 1 kHz. Smoke test kiểm tra playlist, MPEG-TS, CORS, media sequence và thống kê `EXTINF`. Cờ `--strict-ffmpeg` kiểm tra thêm profile 2 giây của nguồn tổng hợp. Khi dùng OBS, chạy cùng lệnh Python với chế độ mặc định. Nhấn **Ctrl+C** trong terminal publisher FFmpeg rồi dùng `docker compose down` để dừng stack khi xong. [Nghiệm thu M1](streaming/README.md#nghiệm-thu-m1) · [Xử lý lỗi](streaming/README.md#xử-lý-lỗi-thường-gặp)

## Phát triển web trên máy riêng

TV2 chạy Flask ở terminal riêng sau khi MediaMTX và FFmpeg đã sẵn sàng. Trang M0 cung cấp thẻ video và thuộc tính `data-hls-url` để TV2 nối trình phát trong phần công việc của mình. [Lệnh Flask cho Bash và PowerShell](web/README.md#chạy-độc-lập)

## Chạy trên LAN

Trên Ubuntu, dùng `ip -brief -4 address`. Trên Windows, dùng `ipconfig`. Lấy IPv4 của card Wi-Fi hoặc Ethernet đang nối với thiết bị xem. Trên máy chủ, thay `IP_LAN` trong cả bốn giá trị dưới đây bằng IP thực.

```dotenv
BIND_IP=IP_LAN
WEB_ORIGIN=http://IP_LAN:5000
HLS_BASE_URL=http://IP_LAN:8888
RTMP_BASE_URL=rtmp://IP_LAN:1935
STREAM_CHANNELS=person1,person2,person3,person4,person5
HLS_URL=http://IP_LAN:8888/person1/index.m3u8
RTMP_URL=rtmp://IP_LAN:1935/person1
```

Nạp lại `.env` và chạy `docker compose up -d mediamtx`. Mỗi streamer chọn **Service → Custom** trong OBS, nhập `RTMP_BASE_URL` làm Server và một Stream Key riêng: `person1`, `person2`, `person3`, `person4` hoặc `person5`. Ví dụ, Person 2 publish tới `rtmp://IP_LAN:1935/person2`. Người xem mở `WEB_ORIGIN`; sảnh web tự kiểm tra năm playlist, hiện kênh LIVE/OFFLINE và phát kênh được chọn. Khi thử tích hợp web, khởi động lại Flask với `BIND_IP` mới và mở đúng địa chỉ ghi trong `WEB_ORIGIN`. Dùng LAN tin cậy và kiểm tra AP isolation hoặc firewall nếu thiết bị khác không kết nối được.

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
