# IT4681 · Đề tài 15 · HLS Live Video Streaming

Bài tập lớn môn Truyền thông đa phương tiện, Đại học Bách khoa Hà Nội. OBS hoặc FFmpeg mã hóa H.264/AAC và gửi RTMP đến MediaMTX. Khi một kênh có người phát, MediaMTX chạy FFmpeg để chuyển mã ra ba mức 720p, 480p và 360p, cắt segment HLS MPEG-TS và ghi playlist vào một thư mục chung. Nginx phát thư mục đó qua HTTP ở cổng 8080. Khi người phát dừng, cả phiên được giữ lại thành bản ghi xem lại (VOD). Flask phục vụ trang xem: chọn kênh, chọn mức chất lượng hoặc để trình phát tự đổi mức (ABR), và xem lại các phiên đã lưu.

```text
OBS/FFmpeg --RTMP 1935--> MediaMTX (ingest) --> FFmpeg: encode 3 mức + cắt segment
                                                     |
                                             /var/www/hls/<kênh>/   (đang live)
                                             /var/www/vod/<kênh>/   (phiên đã lưu)
                                                     |
Trình duyệt (Flask :5000 + hls.js) <--HTTP 8080-- Nginx (web server)
```

| Khối | Thành phần | Tệp |
|---|---|---|
| Ingest | MediaMTX nhận RTMP, mỗi kênh một path `person1` đến `person5` | `streaming/mediamtx.yml` |
| Encode + Segmenter | FFmpeg chuyển mã 720p 2.800 kbps, 480p 1.400 kbps, 360p 800 kbps, AAC 128 kbps, segment 2 giây, master playlist | `streaming/transcode.sh`, `streaming/Dockerfile` |
| Lưu trữ | Volume Docker `media`: phiên đang live ở `hls/`, phiên đã kết thúc ở `vod/` | `compose.yaml` |
| Web server | Nginx phát `/hls/` (không cache), `/vod/` (cache 1 ngày) và danh sách bản ghi `/api/vod/<kênh>/` | `streaming/nginx/default.conf.template` |
| Client | Flask, hls.js: mức đang phát, chọn mức, băng thông ước tính, khoảng cách tới điểm live, danh sách VOD | `web/` |

**M1 đã hoàn thành** với HLS có sẵn của MediaMTX ở cổng 8888, trước khi chuyển sang FFmpeg và Nginx. TV1 xác nhận smoke test với OBS trên localhost và phát qua MediaMTX trên laptop lẫn điện thoại trong LAN. Cảnh báo `EXT-X-TARGETDURATION` được ghi nhận để theo dõi. [Kết quả nghiệm thu M1](streaming/README.md#nghiệm-thu-m1)

**Bản hiện tại** (FFmpeg ba mức, Nginx, VOD) đã chạy thử ngày 20/12/2026 trên Ubuntu 24.04 bằng binary: MediaMTX 1.22.1 như image, FFmpeg 6.1.1 và nginx 1.24 thay cho FFmpeg 8.1.4 và nginx 1.30.9 trong image. Phát trực tiếp, chọn mức, ABR tự hạ mức khi giới hạn băng thông và lưu VOD đều đạt. Ngày 21/12/2026 cả hệ thống cũng đã chạy bằng Docker Compose (Docker Engine 29.9.3 trên Linux) theo mục [Chạy nhanh bằng một lệnh](#chạy-nhanh-bằng-một-lệnh); chưa chạy trên Docker Desktop for Windows. [Kết quả đo năm kịch bản A–E](experiments/results/README.md)

## Chạy nhanh bằng một lệnh

Máy chạy chỉ cần Docker (trên Windows là Docker Desktop ở chế độ Linux containers). Mở terminal ở thư mục gốc của repo và chạy:

```text
docker compose --profile demo up -d --build
```

Profile `demo` bật thêm hai dịch vụ bên cạnh MediaMTX, FFmpeg và Nginx: trang xem Flask và một camera giả, tức FFmpeg phát hình thử cùng âm 1 kHz vào kênh `person1`. Lần đầu Docker phải tải image và cài thư viện Python nên mất vài phút. Khoảng 10 giây sau, mở `http://127.0.0.1:8080`, chọn Person 1 và bấm **Play**. Nginx ở cổng 8080 trả cả trang xem lẫn playlist và segment, nên trang và video chung một địa chỉ; cổng 5000 là chính Flask, vẫn mở được. Không cần tạo `.env`.

| Việc | Lệnh |
|---|---|
| Kết thúc phiên phát thử; khoảng 10 giây sau phiên hiện ở mục **Xem lại** | `docker compose stop camera` |
| Bắt đầu một phiên phát thử mới | `docker compose start camera` |
| Chạy để phát bằng OBS, không có camera giả | `docker compose --profile web up -d --build`, rồi trong OBS đặt Server `rtmp://127.0.0.1:1935` và Stream Key `person1` |
| Xem log nhận luồng và chuyển mã | `docker compose logs -f mediamtx` |
| Tắt tất cả; bản ghi VOD vẫn được giữ | `docker compose --profile demo down` |

Ngày 21/12/2026 lệnh trên đã chạy với Docker Engine 29.9.3 trên Linux: camera giả phát, trang mở ở cổng 8080 lẫn 5000 đều phát được qua hls.js, smoke test đạt và phiên được lưu thành VOD. Chưa chạy trên Docker Desktop for Windows. Các mục dưới đây chạy từng phần riêng, dùng khi phát triển và đo đạc. Muốn người ở máy khác cùng xem, đọc [Cho người khác xem qua Tailscale](#cho-người-khác-xem-qua-tailscale).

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
| `BIND_IP` | `127.0.0.1` | Compose publish RTMP 1935 và HTTP 8080. Flask dùng khi truyền `--host`. |
| `WEB_ORIGIN` | `http://127.0.0.1:5000` | Nginx chỉ trả header CORS cho origin này. `http://localhost:5000` cũng được cho phép. Trang mở qua Nginx ở cổng 8080 (profile `web`, `demo`) không cần biến này. |
| `HLS_BASE_URL` | `http://127.0.0.1:8080` | Flask ghép `/hls/<kênh>/master.m3u8`, `/vod/<kênh>/` và `/api/vod/<kênh>/`. `auto` dùng host người xem đã gõ với cổng 8080, hoặc link tương đối khi trang đi qua Nginx; container `web` luôn dùng `auto`. |
| `RTMP_BASE_URL` | `rtmp://127.0.0.1:1935` | Địa chỉ RTMP chung để cấu hình OBS. |
| `STREAM_CHANNELS` | `person1,person2,person3,person4,person5` | Năm kênh cố định hiện trong sảnh xem. |
| `HLS_PLAYLIST` | `event` | `event` giữ cả phiên, đang live vẫn tua lại được và hết live thành VOD. `live` chỉ giữ cửa sổ trượt, không lưu. |
| `HLS_SEGMENT_SECONDS` | `2` | Độ dài segment, cũng là khoảng cách keyframe FFmpeg ép. Smoke test dùng làm giá trị kỳ vọng. |
| `HLS_LIST_SIZE` | `6` | Số segment trong playlist ở chế độ `live`. |
| `HLS_URL` | `http://127.0.0.1:8080/hls/person1/master.m3u8` | Master playlist kênh mặc định cho smoke test. |
| `RTMP_URL` | `rtmp://127.0.0.1:1935/person1` | Kênh mặc định cho FFmpeg và smoke test. |

Compose tự đọc `.env` ở thư mục gốc. Trong **mỗi terminal** chạy Flask, publisher hoặc lệnh kiểm thử, nạp lại các biến sau khi sửa `.env`. Checkout cũ có `.env` trỏ tới cổng 8888 thì sửa theo `.env.example` mới.

**Ubuntu · Bash**

```bash
set -a
. ./.env
set +a
```

**Windows · PowerShell**

```powershell
Get-Content -LiteralPath .env | ForEach-Object {
    if ($_ -match '^\s*(BIND_IP|WEB_ORIGIN|HLS_BASE_URL|RTMP_BASE_URL|STREAM_CHANNELS|HLS_SEGMENT_SECONDS|HLS_URL|RTMP_URL)\s*=\s*(.*?)\s*$') {
        Set-Item -Path "Env:$($Matches[1])" -Value $Matches[2]
    }
}
```

Giữ các giá trị trong `.env` ở dạng `KEY=value` như tệp mẫu, với chú thích trên dòng riêng.

## Chạy thử trên máy riêng

Mỗi thành viên chạy stack riêng với `.env` mặc định trên loopback. Quy trình dùng nguồn tổng hợp FFmpeg, vì vậy có thể thực hiện vào thời gian riêng mà không cần OBS, webcam, Flask hay máy của TV1.

### 1. Khởi động MediaMTX, FFmpeg và Nginx

Chạy các lệnh này trong Bash hoặc PowerShell. Lần đầu, `build` tải image `bluenviron/mediamtx:1.22.1-ffmpeg` (Alpine 3.24, có FFmpeg) và chép `streaming/transcode.sh` vào image.

```text
docker compose config -q
docker compose build mediamtx
docker compose pull nginx
docker compose run --rm --no-deps mediamtx --validate-conf=/mediamtx.yml
docker compose up -d
docker compose ps
docker compose logs --tail=50 mediamtx nginx
```

Dừng stack bằng `docker compose down`. Bản ghi VOD nằm trong volume `media` nên vẫn còn sau lệnh này; `docker compose down -v` xóa cả volume cùng mọi bản ghi. Khi thay địa chỉ bind, origin hoặc các biến `HLS_*` trong `.env`, chạy lại `docker compose up -d` để Compose áp dụng cấu hình mới. Sau khi sửa `streaming/transcode.sh`, chạy `docker compose up -d --build`.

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

Trong terminal khác đã nạp `.env`, dùng `docker compose logs --tail=50 mediamtx` để xác nhận có publisher tại `person1`, hai track, dòng `[transcode person1] start` và một reader từ `127.0.0.1` (FFmpeg kéo luồng về để chuyển mã). Chờ khoảng 5 giây để có segment đầu tiên, sau đó kiểm tra trong lúc nguồn vẫn phát.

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

Mở `http://127.0.0.1:8080/hls/person1/` để thấy master playlist và ba thư mục `720p`, `480p`, `360p`; mỗi 2 giây mỗi thư mục có thêm một segment. Để nghe nhìn, chạy Flask ở mục dưới hoặc `ffplay "$HLS_URL"`. Smoke test kiểm tra master playlist có ít nhất ba mức, từng media playlist, MPEG-TS, CORS, segment mới xuất hiện, thống kê `EXTINF` và các mức có segment thẳng hàng nhau (cùng số thứ tự thì cùng thời lượng). Cờ `--strict-ffmpeg` kiểm tra thêm độ dài `HLS_SEGMENT_SECONDS`. Khi dùng OBS, chạy cùng lệnh Python với chế độ mặc định. [Nghiệm thu M1](streaming/README.md#nghiệm-thu-m1) · [Xử lý lỗi](streaming/README.md#xử-lý-lỗi-thường-gặp)

### 4. Lưu và xem lại (VOD)

Nhấn **Ctrl+C** trong terminal publisher. FFmpeg ghi nốt segment cuối và `#EXT-X-ENDLIST`; khoảng 10 giây sau, cả phiên được chuyển sang `/vod/person1/<giờ UTC>/` với playlist kiểu `VOD`. Mở `http://127.0.0.1:8080/vod/person1/` để thấy các phiên, hoặc dùng mục **Xem lại** trên trang Flask. Đặt `HLS_PLAYLIST=live` nếu không muốn lưu. Xóa bản ghi bằng `docker compose exec mediamtx sh -c 'rm -rf /var/www/vod/*'`. Ở chế độ `event`, bitrate cấu hình của ba mức cộng lại khoảng 5,4 Mbit/s; tính cả phần đầu MPEG-TS, lần đo ngày 20/12 ghi được khoảng 43 MB mỗi phút (5,7 Mbit/s), tức khoảng 2,6 GB cho mỗi giờ phát của một kênh.

### 5. Quan sát từng khối khi trình bày

| Khối | Cách quan sát |
|---|---|
| Ingest (luồng 1, RTMP 1935) | `docker compose logs -f mediamtx`: publisher vào `personN` và reader `127.0.0.1` của FFmpeg. |
| Encode | `docker compose top mediamtx` hoặc `docker stats`: mỗi kênh đang phát có một tiến trình `ffmpeg`. Log in `speed=` mỗi 10 giây, cần giữ quanh `1x` thì máy mới chuyển mã kịp thời gian thực. |
| Segmenter | `http://127.0.0.1:8080/hls/person1/720p/`: segment `.ts` xuất hiện mỗi 2 giây, `index.m3u8` dài thêm. |
| Web server (luồng 2, HTTP 8080) | `docker compose logs -f nginx`: mỗi người xem GET `index.m3u8` và một segment mới khoảng mỗi 2 giây. |
| ABR ở client | Trang Flask: mục **Chất lượng (ABR)** và **Số liệu trình phát**. Giới hạn băng thông trong DevTools (Network → Throttling) để thấy mức tự hạ. |

Chuyển mã tốn CPU hơn nhiều so với chỉ đóng gói lại. Trong lần đo ngày 20/12 (nguồn 720p 30 fps, máy 4 vCPU), FFmpeg của một kênh chiếm 56–62% một nhân, nên năm kênh cùng phát cần khoảng 3 nhân. Số người xem gần như không làm tăng CPU vì mỗi kênh chỉ mã hóa một lần. Máy yếu thì giảm số người phát cùng lúc.

## Phát triển web trên máy riêng

TV2 chạy Flask ở terminal riêng sau khi stack và nguồn FFmpeg đã sẵn sàng. Trang lấy master playlist của kênh qua `data-hls-url` và danh sách bản ghi qua `data-vod-api-url`. [Lệnh Flask cho Bash và PowerShell](web/README.md#chạy-độc-lập)

## Chạy trên LAN

Trên Ubuntu, dùng `ip -brief -4 address`. Trên Windows, dùng `ipconfig`. Lấy IPv4 của card Wi-Fi hoặc Ethernet đang nối với thiết bị xem. Trên máy chủ, thay mọi chỗ `IP_LAN` dưới đây bằng IP thực.

```dotenv
BIND_IP=IP_LAN
WEB_ORIGIN=http://IP_LAN:5000
HLS_BASE_URL=http://IP_LAN:8080
RTMP_BASE_URL=rtmp://IP_LAN:1935
STREAM_CHANNELS=person1,person2,person3,person4,person5
HLS_PLAYLIST=event
HLS_SEGMENT_SECONDS=2
HLS_LIST_SIZE=6
HLS_URL=http://IP_LAN:8080/hls/person1/master.m3u8
RTMP_URL=rtmp://IP_LAN:1935/person1
```

Nạp lại `.env` và chạy `docker compose up -d`. Mỗi streamer chọn **Service → Custom** trong OBS, nhập `RTMP_BASE_URL` làm Server và một Stream Key riêng: `person1`, `person2`, `person3`, `person4` hoặc `person5`. Ví dụ, Person 2 publish tới `rtmp://IP_LAN:1935/person2`. Người xem mở `WEB_ORIGIN`; sảnh web tự kiểm tra năm playlist, hiện kênh LIVE/OFFLINE và phát kênh được chọn. Khi thử tích hợp web, khởi động lại Flask với `BIND_IP` mới và mở đúng địa chỉ ghi trong `WEB_ORIGIN`. Dùng LAN tin cậy và kiểm tra AP isolation hoặc firewall (TCP 1935, 8080 và 5000) nếu thiết bị khác không kết nối được.

## Cho người khác xem qua Tailscale

Tailscale nối các máy thành một mạng riêng, nên người ở nơi khác cũng xem được như khi chung mạng LAN. Khi chạy bằng profile `demo` hoặc `web`, Nginx ở cổng 8080 trả cả trang xem lẫn video trên cùng một địa chỉ và trang dùng link video tương đối, nên người xem chỉ cần một link, không phải tạo hay sửa `.env`. Máy chạy repo giữ `BIND_IP=127.0.0.1`. Tailscale nhận kết nối rồi chuyển vào cổng 8080 trên máy, nên không phải mở cổng trên router hay firewall.

1. Cài Tailscale trên máy chạy repo, đăng nhập rồi chạy hệ thống bằng `docker compose --profile demo up -d --build` (phát bằng OBS thì dùng `--profile web`).
2. Trong trang quản trị Tailscale, mở **Machines** và lấy tên đầy đủ của máy, dạng `ten-may.tailXXXX.ts.net`. Dưới đây gọi là `TEN_MAY`.
3. Trên máy chạy repo, chạy lệnh của một trong hai cách dưới đây. Người xem mở `https://TEN_MAY`.

| | Cách 1: chỉ người trong mạng Tailscale | Cách 2: ai có link cũng xem |
|---|---|---|
| Lệnh | `tailscale serve --bg http://127.0.0.1:8080` | `tailscale funnel --bg http://127.0.0.1:8080` |
| Người xem cần | Cài Tailscale, đăng nhập và được chia sẻ máy: trong **Machines**, mở menu của máy, chọn **Share** rồi gửi link mời. Cũng có thể mời họ vào tailnet | Chỉ cần trình duyệt |
| Tắt | `tailscale serve reset` | `tailscale funnel reset` |

Cờ `--bg` giữ cấu hình cả sau khi khởi động lại máy; `tailscale serve status` liệt kê những gì đang mở. Cả hai cách dùng chứng chỉ HTTPS do Tailscale cấp. Lần đầu, lệnh có thể in ra link để bật HTTPS hoặc Funnel cho tailnet; mở link, bật rồi chạy lại lệnh. HTTPS cũng bật được ở trang **DNS** của trang quản trị, mục **HTTPS Certificates**. Khi bật HTTPS, tên máy và tên tailnet được ghi vào nhật ký chứng chỉ công khai (Certificate Transparency), nên đừng đặt tên máy chứa thông tin riêng. Với cách 2, trên Windows chạy lệnh trong PowerShell mở bằng quyền Administrator; tên miền công khai có thể mất tới 10 phút mới dùng được, và băng thông qua Funnel có giới hạn nên trình phát có thể tự hạ xuống 480p hoặc 360p. Không muốn bật HTTPS thì ở cách 1 dùng `tailscale serve --bg --http=80 http://127.0.0.1:8080` và mở `http://TEN_MAY`; Chrome từ bản 154 có thể hỏi lại trước khi mở trang `http://`.

Trên chính máy chạy repo vẫn mở `http://127.0.0.1:8080`. Để thành viên khác phát OBS từ máy của họ (cách 1), mở thêm cổng RTMP bằng `tailscale serve --bg --tcp=1935 tcp://127.0.0.1:1935`; OBS của họ dùng Server `rtmp://TEN_MAY:1935` và một Stream Key riêng từ `person2` đến `person5`. Mỗi người xem ở mức 720p tải khoảng 3 Mbit/s, nên tốc độ upload của máy chạy repo quyết định bao nhiêu người xem cùng lúc; khi mạng không đủ, trình phát tự hạ mức. [Tailscale Serve](https://tailscale.com/kb/1242/tailscale-serve) · [Tailscale Funnel](https://tailscale.com/kb/1223/funnel) · [Bật HTTPS cho tailnet](https://tailscale.com/kb/1153/enabling-https) · [Chia sẻ máy với người khác](https://tailscale.com/kb/1084/sharing)

## Tài liệu nhóm

- [Kiến trúc và giao tiếp](docs/architecture.md)
- [Milestone và tiêu chí nghiệm thu](docs/implementation-plan.md)
- [Phân công và bàn giao](docs/task-allocation.md)
- [Hướng dẫn phát triển web](web/README.md)
- [Hướng dẫn thực nghiệm](experiments/README.md)
- [Kết quả thực nghiệm](experiments/results/README.md)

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
