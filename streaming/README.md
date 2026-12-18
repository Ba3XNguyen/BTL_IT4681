# MediaMTX

Stack dùng `bluenviron/mediamtx:1.22.1` và [tệp cấu hình upstream cùng phiên bản](https://github.com/bluenviron/mediamtx/blob/v1.22.1/mediamtx.yml). Docker Compose mount `mediamtx.yml` chỉ đọc. HLS sử dụng MPEG-TS, cửa sổ tối đa 7 segment, mục tiêu tối thiểu 2 giây mỗi segment và bắt đầu đóng gói khi publisher sẵn sàng. MediaMTX giữ các segment HLS trong bộ nhớ. Thời lượng đo được phụ thuộc khoảng cách IDR.

## Kiểm tra pipeline bằng FFmpeg

1. Khởi động MediaMTX và nạp `.env` theo [README gốc](../README.md). Các lệnh chạy từ thư mục gốc. Dùng `docker compose logs -f mediamtx` để theo dõi ingest.
2. Khi nguồn đang tắt, kiểm tra playlist bằng lệnh theo hệ điều hành bên dưới. Kết quả dự kiến là HTTP 404 sau khi theo redirect nếu có.
3. Mở terminal riêng, nạp `.env` rồi [phát nguồn FFmpeg bằng Bash hoặc PowerShell](../README.md#2-phát-nguồn-ffmpeg). Smoke test mặc định phát vào `person1`; log MediaMTX cần có `is publishing to path 'person1'` và `2 tracks (H264, MPEG-4 Audio)`.
4. Khi nguồn đang phát, [chạy ffprobe và smoke test](../README.md#3-xác-nhận-rtmp-và-hls). Smoke test đợi media sequence tiến sau lần đọc media playlist đầu tiên, với thời hạn 25 giây cho vòng lặp. Nó dùng `WEB_ORIGIN` để kiểm tra CORS trên master playlist, media playlist và segment. Cờ `--strict-ffmpeg` yêu cầu target 2 giây và `EXTINF` trong khoảng 1,9–2,1 giây cho nguồn FFmpeg có GOP cố định.
5. Nhấn Ctrl+C trong terminal FFmpeg, chạy lại lệnh kiểm tra playlist để xác nhận HTTP 404. Phát lại và kiểm tra HTTP 200. Nhấn Ctrl+C lần nữa khi xong.

**Ubuntu · Bash**

```bash
curl -sS -L -o /dev/null -w '%{http_code}\n' "$HLS_URL"
```

**Windows · PowerShell**

```powershell
curl.exe -sS -L -o NUL -w '%{http_code}\n' "$env:HLS_URL"
```

## Cách đọc thời lượng segment

| Giá trị | Ý nghĩa |
|---|---|
| `hlsSegmentDuration: 2s` | Thời lượng tối thiểu cấu hình trong MediaMTX. Vị trí khung IDR và timestamp của nguồn ảnh hưởng đến vị trí cắt thực tế. |
| `#EXT-X-TARGETDURATION` | Ngưỡng nguyên, tính bằng giây, cho toàn media playlist. Theo RFC 8216, mỗi `EXTINF` làm tròn đến giây gần nhất phải nhỏ hơn hoặc bằng ngưỡng này. Giá trị phải giữ ổn định giữa các lần tải cùng playlist. |
| `#EXTINF` | Thời lượng MediaMTX công bố cho từng segment, có thể có phần thập phân. Ví dụ 2,40 giây làm tròn thành 2 giây và hợp lệ khi target là 2. |

Chế độ mặc định in min/max/mean của `EXTINF`. Nó cảnh báo khi target khác mức cấu hình 2 giây hoặc khi một segment lệch hơn 0,1 giây. Kiểm tra vẫn thất bại nếu có lỗi cấu trúc playlist, `EXTINF` vượt target sau khi làm tròn, target thay đổi trong lượt thử, media sequence lùi hoặc ngừng tiến, CORS sai hay segment không đạt kiểm tra MPEG-TS.

[RFC 8216 §4.3.3.1](https://www.rfc-editor.org/rfc/rfc8216.html#section-4.3.3.1) · [RFC 8216 §6.2.1](https://www.rfc-editor.org/rfc/rfc8216.html#section-6.2.1) · [Cấu hình MediaMTX v1.22.1](https://github.com/bluenviron/mediamtx/blob/v1.22.1/mediamtx.yml)

## Kiểm thử OBS Studio

OBS phục vụ lượt thử webcam và microphone. TV2 và các lượt thực nghiệm FFmpeg của TV3 dùng nguồn tổng hợp trên máy riêng.

### Cài OBS Studio

**Windows · PowerShell**

```powershell
winget install --id OBSProject.OBSStudio -e --source winget
```

Bạn cũng có thể tải bộ cài Windows từ trang chính thức. [Cài OBS trên Windows](https://obsproject.com/kb/windows-installation)

**Ubuntu 24.04 LTS · Bash**

```bash
sudo add-apt-repository ppa:obsproject/obs-studio
sudo apt update
sudo apt install obs-studio
```

[Cài OBS trên Ubuntu](https://obsproject.com/download)

### Tạo cảnh và cấu hình phát

1. Khởi động MediaMTX. Chọn một path chưa có publisher (`person1` đến `person5`) rồi dừng FFmpeg nếu nó đang phát vào path đó. Mở OBS, đóng **Auto-Configuration Wizard** nếu hiện và cấu hình bằng các bước dưới đây.
2. Ở khung **Scenes**, dùng nút **+** để tạo một cảnh. Trong **Sources**, dùng **+ → Video Capture Device** để thêm webcam. Trên Ubuntu, nguồn có thể hiện là **Video Capture Device (V4L2)**. Chọn đúng thiết bị và kiểm tra ảnh trong Preview.
3. Quan sát **Audio Mixer** khi nói vào microphone. Nếu `Mic/Aux` đã nhận đúng thiết bị, dùng nguồn đó. Nếu chưa có, thêm **Audio Input Capture** trong **Sources**, chọn microphone và kiểm tra đồng hồ mức âm thanh đang nhảy. Trên Ubuntu, nguồn có thể hiện là **Audio Input Capture (PulseAudio)**.
4. Mở **Settings** và áp dụng các thông số trong bảng. Tên trường của OBS có thể khác một chút theo phiên bản.

| Vị trí trong OBS | Thiết lập |
|---|---|
| **Stream** | **Service → Custom**. **Server** là `RTMP_BASE_URL` (ví dụ `rtmp://IP_LAN:1935`) và **Stream Key** là path được phân riêng: `person1`, `person2`, `person3`, `person4` hoặc `person5`. Khi cả OBS và MediaMTX cùng máy, Server là `rtmp://127.0.0.1:1935`. |
| **Video** | **Base (Canvas) Resolution** và **Output (Scaled) Resolution** đều **1280×720**. Chọn **Common FPS Values → 25**. |
| **Audio → General** | **Sample Rate → 48 kHz**, **Channels → Stereo**. |
| **Output → Advanced → Streaming** | **Video Encoder → x264 (H.264)**, **Rate Control → CBR**, **Bitrate → 2000 Kbps**, **Keyframe Interval → 2 s**, **CPU Usage Preset → veryfast**. Chọn **Audio Track 1** và **AAC** nếu có bộ chọn **Audio Encoder**. |
| **Output → Advanced → Audio** | Đặt bitrate của **Track 1** là **160 Kbps**. Nếu đồng hồ mức âm thanh có tín hiệu nhưng stream không có tiếng, kiểm tra microphone được gán vào **Track 1** trong **Advanced Audio Properties** của Audio Mixer. |

[Hướng dẫn RTMP của MediaMTX cho OBS](https://mediamtx.org/docs/publish/obs-studio) · [Thiết lập âm thanh trong OBS](https://obsproject.com/kb/surround-sound-guide)

### Xác nhận đã phát

1. Nhấn **Apply → OK → Start Streaming**. Trong terminal, dùng `docker compose logs -f mediamtx` và xác nhận publisher vào path Person đã chọn cùng hai track H264 và MPEG-4 Audio.
2. Mở `http://127.0.0.1:8888/personN/` trên máy chủ ở chế độ loopback, thay `N` bằng số path trong OBS. Bấm Play và bật tiếng để kiểm tra hình webcam và tiếng microphone. Khi MediaMTX bind theo LAN, mở cùng đường dẫn với IPv4 của máy chủ.
3. Kiểm tra codec bằng ffprobe và chạy smoke test trên luồng OBS. Dùng `python3 experiments/scripts/check-hls.py` trên Ubuntu hoặc `py -3.12 experiments/scripts/check-hls.py` trên Windows. Nạp `.env` trước khi chạy. Chọn **Stop Streaming** trong OBS để kết thúc.

## Nghiệm thu M1

**Trạng thái: Hoàn thành.** Các phép thử localhost và phát trên thiết bị thứ hai qua LAN đã đạt.

- **FFmpeg trên localhost.** Compose, ingest H.264/AAC, HLS MPEG-TS, CORS và vòng đời phát/dừng/phát lại đã được xác nhận. Cửa sổ đo nguồn FFmpeg có bảy segment dài 2,000 giây.
- **OBS trên localhost.** TV1 xác nhận Chrome hiển thị webcam. Log MediaMTX nhận hai track và ffprobe trên HLS xác nhận H.264 High 1280×720/25 fps và AAC-LC 48 kHz stereo. Trong lượt kiểm thử lại mới nhất của TV1, cả bảy segment có `EXTINF = 2,000` giây, `EXT-X-TARGETDURATION = 4` giây, media sequence tiến từ 8 lên 9, MPEG-TS và CORS đều đạt.
- **Phát qua LAN.** TV1 xác nhận laptop chạy MediaMTX và OBS (`172.22.45.4`) phát được livestream. Điện thoại (`172.22.44.125`) phát được hình và tiếng. Log MediaMTX xác nhận có phiên HLS từ cả hai địa chỉ. Các địa chỉ trên ghi lại điều kiện của lượt thử.

### Hạn chế cần theo dõi

Cửa sổ OBS mới nhất công bố target 4 giây với cả bảy segment đều dài 2,000 giây. Target ổn định trong lượt smoke test và các segment đều nằm trong giới hạn của playlist. Ở lần kiểm tra trước, log MediaMTX đã cảnh báo target đổi từ 2 lên 3 giây trong một luồng. Lần đó, bốn cửa sổ thử sau cảnh báo có target ổn định ở 3 giây và `EXTINF` từ 2,000 đến 2,400 giây. Tiếp tục theo dõi target khi luồng chạy lâu, đặc biệt với trình phát HLS native. Nếu quan sát thấy target đổi giữa các lần tải cùng playlist, smoke test vẫn báo lỗi. [RFC 8216 §6.2.1](https://www.rfc-editor.org/rfc/rfc8216.html#section-6.2.1)

## Kiểm thử từ điện thoại hoặc laptop trong LAN

1. Trên máy chủ, lấy IPv4 và cập nhật bốn giá trị trong `.env` theo [cấu hình LAN ở README gốc](../README.md#chạy-trên-lan), rồi chạy `docker compose up -d mediamtx`. Dùng `docker compose ps mediamtx` để xác nhận hai cổng đã bind IP LAN.
2. Trên máy phát, nạp lại `.env` rồi chạy FFmpeg hoặc cấu hình OBS với RTMP URL của IP LAN. Flask có thể tắt cho toàn bộ phép thử.
3. Kết nối thiết bị xem vào cùng LAN. Trên thiết bị đó, mở `WEB_ORIGIN` để chọn một kênh, hoặc mở `http://IP_LAN:8888/personN/` và bấm Play. Xác nhận hình chuyển động và nghe tiếng. Có thể dùng URL `http://IP_LAN:8888/personN/index.m3u8` trực tiếp trong client HLS như VLC.
4. Nếu trang không mở được, thử cùng URL trên máy chủ bằng IP LAN. Sau đó kiểm tra thiết bị xem có cùng mạng, Wi-Fi có bật chế độ cô lập thiết bị và firewall có cho phép client tới TCP 8888. Dùng LAN tin cậy cho demo.

Trang MediaMTX kiểm tra đường phân phối HTTP trực tiếp. Để kiểm tra quyền đọc chéo origin dành cho Flask sau này, chạy smoke test với `HLS_URL` và `WEB_ORIGIN` LAN đã nạp, kể cả lúc Flask tắt.

## Xử lý lỗi thường gặp

| Triệu chứng | Cách kiểm tra |
|---|---|
| `docker info` không kết nối được daemon | Trên **Windows**, mở Docker Desktop, đợi Engine chạy ở chế độ Linux containers rồi thử lại. Nếu WSL lỗi, kiểm tra `wsl --status`, cập nhật bằng `wsl --update` và mở lại Docker Desktop. Trên **Ubuntu**, chạy `sudo systemctl status docker`. Nếu dịch vụ đang dừng, chạy `sudo systemctl start docker`. Nếu daemon đã chạy nhưng socket báo `permission denied`, trên máy cá nhân có thể cấp quyền bằng `sudo usermod -aG docker "$(id -un)"`, đăng xuất rồi đăng nhập lại. Nhóm `docker` có quyền tương đương root. |
| `docker compose` không được nhận diện | Mở terminal mới sau khi cài. Trên Windows, kiểm tra Docker Desktop đã cài xong. Trên Ubuntu, kiểm tra gói `docker-compose-v2` hoặc `docker-compose-plugin` theo nguồn cài Docker. |
| OBS báo không thể kết nối hoặc server từ chối publish | Dùng `docker compose ps mediamtx` để kiểm tra cổng TCP 1935 và địa chỉ bind. So khớp **Server** với `RTMP_BASE_URL` và **Stream Key** với một path `personN`. Trên Windows có thể dùng `Test-NetConnection 127.0.0.1 -Port 1935` khi thử loopback. Trong LAN, dùng IP thực của máy chủ. Dừng publisher FFmpeg hoặc OBS khác nếu log báo path đang có nguồn phát. |
| Luồng offline hoặc playlist trả HTTP 404 | Dùng `docker compose logs --tail=50 mediamtx` để tìm thông báo publisher vào đúng `personN` và hai track. Khởi chạy nguồn nếu chưa có, giữ nguồn đang phát và chờ segment đầu tiên. Kiểm tra playlist `http://<máy-chủ>:8888/personN/index.m3u8` và theo redirect bằng tùy chọn `-L` của curl. Nếu có hình mà thiếu tiếng, kiểm tra Audio Mixer và track AAC trong OBS. |
| Thiết bị LAN không mở được HLS | Thử URL với IP LAN ngay trên máy chủ. Kiểm tra `BIND_IP`, chạy lại `docker compose up -d mediamtx` và xác nhận port mapping. Hai thiết bị phải cùng mạng có thể kết nối trực tiếp. Kiểm tra Wi-Fi khách/AP isolation và firewall trên máy chủ. Cho phép TCP 8888 cho thiết bị xem trong LAN tin cậy. Chỉ cần TCP 1935 khi publisher chạy từ máy khác và TCP 5000 khi thử Flask qua LAN. |
| Trang MediaMTX phát được nhưng Flask hoặc smoke test báo CORS | So khớp `WEB_ORIGIN` với scheme, host và cổng Flask thực tế. Chạy lại Compose để áp dụng CORS mới và nạp lại `.env` trong terminal kiểm thử. Kiểm tra `Access-Control-Allow-Origin` trong phản hồi HLS. |
