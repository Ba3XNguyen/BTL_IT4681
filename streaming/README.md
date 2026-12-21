# Streaming: MediaMTX, FFmpeg và Nginx

Thư mục này chứa phần server của hệ thống. Hai container dùng chung volume `media`: container `mediamtx` nhận luồng và chạy FFmpeg, container `nginx` chỉ đọc volume để phát qua HTTP.

| Tệp | Vai trò |
|---|---|
| `Dockerfile` | Dựng image từ `bluenviron/mediamtx:1.22.1-ffmpeg` (Alpine 3.24, FFmpeg 8.1.4 có libx264 và AAC) và chép `transcode.sh` vào `/transcode.sh`. |
| `mediamtx.yml` | Ingest. MediaMTX chỉ nhận RTMP ở cổng 1935, năm path `person1` đến `person5`, mỗi path giữ publisher đầu tiên (`overridePublisher: false`). HLS có sẵn của MediaMTX đã tắt (`hls: false`). Khi một path có người phát, `runOnOnline` chạy `/transcode.sh`. |
| `transcode.sh` | Encode và Stream Segmenter. FFmpeg kéo lại luồng qua `rtmp://127.0.0.1:1935/<kênh>`, chuyển mã ra 720p 2.800 kbps, 480p 1.400 kbps, 360p 800 kbps cùng AAC 128 kbps, ép keyframe mỗi `HLS_SEGMENT_SECONDS` giây, cắt segment MPEG-TS và ghi `master.m3u8` cùng ba media playlist vào `/var/www/hls/<kênh>/`. Hết phiên ở chế độ `event`, script chờ `HLS_VOD_GRACE_SECONDS` giây (mặc định 10) rồi chuyển cả phiên sang `/var/www/vod/<kênh>/<giờ UTC>/` và đổi `EVENT` thành `VOD`. |
| `nginx/default.conf.template` | Distribution. Image `nginx:1.30.9-alpine`, cổng 8080 trên máy chủ: `/hls/` không cache, `/vod/` cache một ngày, `/api/vod/<kênh>/` trả danh sách bản ghi dạng JSON. Header CORS chỉ trả cho `WEB_ORIGIN` và loopback cổng 5000. Khi container `web` chạy (profile `web`, `demo`), `/` chuyển tới trang Flask để trang và video chung một địa chỉ. |

Lệnh khởi động và kiểm tra đầy đủ nằm trong [README gốc](../README.md#chạy-thử-trên-máy-riêng). Các phần dưới giải thích vòng đời một phiên, cách đọc kết quả, cấu hình OBS, kiểm thử LAN và xử lý lỗi. Mục [Nghiệm thu M1](#nghiệm-thu-m1) là biên bản của bản đầu tiên, khi HLS do MediaMTX tạo ở cổng 8888, giữ lại để đối chiếu.

## Vòng đời một phiên phát

1. Publisher vào `personN`. Log MediaMTX có `is publishing to path 'personN', 2 tracks (H264, MPEG-4 Audio)`, `runOnOnline command started` và `[transcode personN] start: ...`.
2. FFmpeg mở kết nối RTMP thứ hai từ `127.0.0.1` để đọc luồng, log có `is reading from path 'personN'`. Segment đầu tiên của ba mức xuất hiện sau khoảng 5–6 giây tính từ lúc publisher kết nối; trước đó `master.m3u8` trả HTTP 404.
3. Trong lúc phát, cứ mỗi `HLS_SEGMENT_SECONDS` giây mỗi mức có thêm một segment. Ở chế độ `event`, media playlist có `#EXT-X-PLAYLIST-TYPE:EVENT` và giữ mọi segment, nên người xem tua lại được từ đầu phiên. Ở chế độ `live`, playlist chỉ giữ `HLS_LIST_SIZE` segment mới nhất.
4. Publisher dừng. MediaMTX gửi SIGINT cho nhóm tiến trình của script và đóng kết nối RTMP; FFmpeg ghi nốt segment cuối và `#EXT-X-ENDLIST` rồi thoát, log có `ffmpeg stopped (exit 0)`. Script không gửi thêm tín hiệu nào cho FFmpeg, vì từ tín hiệu thứ hai FFmpeg hủy thao tác ghi file và để lại playlist rỗng.
5. Sau 10 giây, ở chế độ `event`, log có `saved VOD: /var/www/vod/personN/<giờ UTC>`. URL live trả HTTP 404 và phiên xuất hiện ở `/vod/personN/` cùng `/api/vod/personN/`. Ở chế độ `live`, thư mục phiên bị xóa.

Nếu publisher kết nối lại trong 10 giây chờ, script của phiên mới chờ FFmpeg cũ thoát, đóng phiên cũ thành VOD rồi mới mở phiên mới. Lần đo ngày 20/12/2026 ghi được: FFmpeg thoát 1,1 giây sau khi dừng phát và phiên có mặt trong `vod/` sau 10,1 giây. [Kết quả thực nghiệm](../experiments/results/README.md)

## Kiểm tra pipeline bằng FFmpeg

1. Khởi động stack và nạp `.env` theo [README gốc](../README.md). Các lệnh chạy từ thư mục gốc. Dùng `docker compose logs -f mediamtx` để theo dõi ingest và FFmpeg.
2. Khi nguồn đang tắt, kiểm tra master playlist bằng lệnh theo hệ điều hành bên dưới. Kết quả dự kiến là HTTP 404.
3. Mở terminal riêng, nạp `.env` rồi [phát nguồn FFmpeg bằng Bash hoặc PowerShell](../README.md#2-phát-nguồn-ffmpeg). Smoke test mặc định phát vào `person1`; log cần có các dòng ở bước 1 và 2 của vòng đời phiên.
4. Khi nguồn đang phát, [chạy ffprobe và smoke test](../README.md#3-xác-nhận-rtmp-và-hls). Smoke test đọc master playlist và yêu cầu ít nhất ba mức. Nó đợi segment mới nhất của mức đầu tiên tiến lên (playlist `EVENT` dài thêm, playlist `live` tăng media sequence) với thời hạn 25 giây, rồi kiểm tra từng mức: cấu trúc playlist, MPEG-TS, CORS theo `WEB_ORIGIN` và segment thẳng hàng với mức đầu tiên. Cờ `--strict-ffmpeg` yêu cầu target bằng `HLS_SEGMENT_SECONDS` và `EXTINF` lệch không quá 0,1 giây.
5. Nhấn Ctrl+C trong terminal FFmpeg. Khoảng 10 giây sau, chạy lại lệnh kiểm tra để xác nhận HTTP 404 ở URL live và mở `http://127.0.0.1:8080/vod/person1/` để thấy phiên vừa lưu. Phát lại và kiểm tra HTTP 200. Nhấn Ctrl+C lần nữa khi xong.

**Ubuntu · Bash**

```bash
curl -sS -o /dev/null -w '%{http_code}\n' "$HLS_URL"
```

**Windows · PowerShell**

```powershell
curl.exe -sS -o NUL -w '%{http_code}\n' "$env:HLS_URL"
```

## Cách đọc thời lượng segment

| Giá trị | Ý nghĩa |
|---|---|
| `HLS_SEGMENT_SECONDS=2` | Truyền cho FFmpeg thành `-hls_time 2` và `-force_key_frames "expr:gte(t,n_forced*2)"`. FFmpeg chỉ cắt segment ở keyframe, và keyframe được ép đúng mỗi 2 giây ở cả ba mức (`-sc_threshold 0` tắt keyframe theo cảnh), nên segment dài đúng 2 giây và ranh giới của ba mức trùng nhau, không phụ thuộc GOP của nguồn. |
| `#EXT-X-TARGETDURATION` | Ngưỡng nguyên, tính bằng giây, cho toàn media playlist. Theo RFC 8216, mỗi `EXTINF` làm tròn đến giây gần nhất phải nhỏ hơn hoặc bằng ngưỡng này, và giá trị phải giữ ổn định giữa các lần tải cùng playlist. Với cấu hình mặc định, FFmpeg ghi `2`. |
| `#EXTINF` | Thời lượng của từng segment. Khi đang phát là `2.000000`; segment cuối của phiên có thể ngắn hơn vì kết thúc ở thời điểm dừng phát. |

Chế độ mặc định của smoke test in min/max/mean của `EXTINF` cho từng mức và cảnh báo khi target khác `HLS_SEGMENT_SECONDS` hoặc một segment lệch hơn 0,1 giây. Kiểm tra vẫn thất bại nếu master có ít hơn ba mức, có lỗi cấu trúc playlist, `EXTINF` vượt target sau khi làm tròn, target thay đổi trong lượt thử, media sequence lùi hoặc segment không tiến, các mức không thẳng hàng, CORS sai hay segment không đạt kiểm tra MPEG-TS.

[RFC 8216 §4.3.3.1](https://www.rfc-editor.org/rfc/rfc8216.html#section-4.3.3.1) · [RFC 8216 §6.2.1](https://www.rfc-editor.org/rfc/rfc8216.html#section-6.2.1) · [FFmpeg HLS muxer](https://ffmpeg.org/ffmpeg-formats.html#hls-2) · [Cấu hình MediaMTX v1.22.1](https://github.com/bluenviron/mediamtx/blob/v1.22.1/mediamtx.yml)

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

1. Khởi động stack. Chọn một path chưa có publisher (`person1` đến `person5`) rồi dừng FFmpeg nếu nó đang phát vào path đó. Mở OBS, đóng **Auto-Configuration Wizard** nếu hiện và cấu hình bằng các bước dưới đây.
2. Ở khung **Scenes**, dùng nút **+** để tạo một cảnh. Trong **Sources**, dùng **+ → Video Capture Device** để thêm webcam. Trên Ubuntu, nguồn có thể hiện là **Video Capture Device (V4L2)**. Chọn đúng thiết bị và kiểm tra ảnh trong Preview.
3. Quan sát **Audio Mixer** khi nói vào microphone. Nếu `Mic/Aux` đã nhận đúng thiết bị, dùng nguồn đó. Nếu chưa có, thêm **Audio Input Capture** trong **Sources**, chọn microphone và kiểm tra đồng hồ mức âm thanh đang nhảy. Trên Ubuntu, nguồn có thể hiện là **Audio Input Capture (PulseAudio)**.
4. Mở **Settings** và áp dụng các thông số trong bảng. Tên trường của OBS có thể khác một chút theo phiên bản.

| Vị trí trong OBS | Thiết lập |
|---|---|
| **Stream** | **Service → Custom**. **Server** là `RTMP_BASE_URL` (ví dụ `rtmp://IP_LAN:1935`) và **Stream Key** là path được phân riêng: `person1`, `person2`, `person3`, `person4` hoặc `person5`. Khi cả OBS và MediaMTX cùng máy, Server là `rtmp://127.0.0.1:1935`. |
| **Video** | **Base (Canvas) Resolution** và **Output (Scaled) Resolution** đều **1280×720**. Chọn **Common FPS Values → 25** (hoặc 30). FFmpeg trong server chuyển mã lại nên các mức 720p/480p/360p không phụ thuộc thiết lập này, nhưng nguồn 720p là mức cao nhất mà thang ba mức cần. |
| **Audio → General** | **Sample Rate → 48 kHz**, **Channels → Stereo**. |
| **Output → Advanced → Streaming** | **Video Encoder → x264 (H.264)**, **Rate Control → CBR**, **Bitrate → 2000 Kbps**, **Keyframe Interval → 2 s**, **CPU Usage Preset → veryfast**. Chọn **Audio Track 1** và **AAC** nếu có bộ chọn **Audio Encoder**. |
| **Output → Advanced → Audio** | Đặt bitrate của **Track 1** là **160 Kbps**. Nếu đồng hồ mức âm thanh có tín hiệu nhưng stream không có tiếng, kiểm tra microphone được gán vào **Track 1** trong **Advanced Audio Properties** của Audio Mixer. |

[Hướng dẫn RTMP của MediaMTX cho OBS](https://mediamtx.org/docs/publish/obs-studio) · [Thiết lập âm thanh trong OBS](https://obsproject.com/kb/surround-sound-guide)

### Xác nhận đã phát

1. Nhấn **Apply → OK → Start Streaming**. Trong terminal, dùng `docker compose logs -f mediamtx` và xác nhận publisher vào path Person đã chọn cùng hai track H264 và MPEG-4 Audio, sau đó là dòng `[transcode personN] start`.
2. Chờ khoảng 6 giây rồi mở trang Flask (`WEB_ORIGIN`) và chọn kênh, hoặc mở `http://127.0.0.1:8080/hls/personN/master.m3u8` bằng VLC hay `ffplay`, thay `N` bằng số path trong OBS. Kiểm tra hình webcam và tiếng microphone. Khi stack bind theo LAN, dùng IPv4 của máy chủ thay cho `127.0.0.1`.
3. Kiểm tra codec bằng ffprobe và chạy smoke test trên luồng OBS. Dùng `python3 experiments/scripts/check-hls.py` trên Ubuntu hoặc `py -3.12 experiments/scripts/check-hls.py` trên Windows, sau khi nạp `.env` và đặt `HLS_URL` tới kênh đang phát. Chọn **Stop Streaming** trong OBS để kết thúc; ở chế độ `event`, khoảng 10 giây sau phiên xuất hiện trong mục **Xem lại** của trang Flask.

## Nghiệm thu M1

**Trạng thái: Hoàn thành.** Các phép thử localhost và phát trên thiết bị thứ hai qua LAN đã đạt. Biên bản này thuộc bản đầu tiên: HLS do MediaMTX tạo (một mức, giữ trong RAM) ở cổng 8888, path `/personN/index.m3u8`. Bản hiện tại tắt HLS của MediaMTX, nên URL cổng 8888 của bản này không còn dùng được.

- **FFmpeg trên localhost.** Compose, ingest H.264/AAC, HLS MPEG-TS, CORS và vòng đời phát/dừng/phát lại đã được xác nhận. Cửa sổ đo nguồn FFmpeg có bảy segment dài 2,000 giây.
- **OBS trên localhost.** TV1 xác nhận Chrome hiển thị webcam. Log MediaMTX nhận hai track và ffprobe trên HLS xác nhận H.264 High 1280×720/25 fps và AAC-LC 48 kHz stereo. Trong lượt kiểm thử lại mới nhất của TV1, cả bảy segment có `EXTINF = 2,000` giây, `EXT-X-TARGETDURATION = 4` giây, media sequence tiến từ 8 lên 9, MPEG-TS và CORS đều đạt.
- **Phát qua LAN.** TV1 xác nhận laptop chạy MediaMTX và OBS (`172.22.45.4`) phát được livestream. Điện thoại (`172.22.44.125`) phát được hình và tiếng. Log MediaMTX xác nhận có phiên HLS từ cả hai địa chỉ. Các địa chỉ trên ghi lại điều kiện của lượt thử.

### Hạn chế đã ghi nhận ở M1

Cửa sổ OBS mới nhất công bố target 4 giây với cả bảy segment đều dài 2,000 giây. Target ổn định trong lượt smoke test và các segment đều nằm trong giới hạn của playlist. Ở lần kiểm tra trước, log MediaMTX đã cảnh báo target đổi từ 2 lên 3 giây trong một luồng. Lần đó, bốn cửa sổ thử sau cảnh báo có target ổn định ở 3 giây và `EXTINF` từ 2,000 đến 2,400 giây. Tiếp tục theo dõi target khi luồng chạy lâu, đặc biệt với trình phát HLS native. Nếu quan sát thấy target đổi giữa các lần tải cùng playlist, smoke test vẫn báo lỗi. Ở bản hiện tại, FFmpeg ép keyframe mỗi 2 giây nên target cố định bằng 2 và mọi segment đang phát dài 2,000 giây; vẫn giữ kiểm tra này trong smoke test. [RFC 8216 §6.2.1](https://www.rfc-editor.org/rfc/rfc8216.html#section-6.2.1)

## Kiểm thử từ điện thoại hoặc laptop trong LAN

1. Trên máy chủ, lấy IPv4 và cập nhật `.env` theo [cấu hình LAN ở README gốc](../README.md#chạy-trên-lan), rồi chạy `docker compose up -d`. Dùng `docker compose ps` để xác nhận cổng 1935 và 8080 đã bind IP LAN.
2. Trên máy phát, nạp lại `.env` rồi chạy FFmpeg hoặc cấu hình OBS với RTMP URL của IP LAN. Flask có thể tắt cho toàn bộ phép thử.
3. Kết nối thiết bị xem vào cùng LAN. Trên thiết bị đó, mở `WEB_ORIGIN` để chọn một kênh, hoặc mở `http://IP_LAN:8080/hls/personN/master.m3u8` trong một client HLS như VLC. Xác nhận hình chuyển động và nghe tiếng.
4. Nếu không mở được, thử cùng URL trên máy chủ bằng IP LAN. Sau đó kiểm tra thiết bị xem có cùng mạng, Wi-Fi có bật chế độ cô lập thiết bị và firewall có cho phép client tới TCP 8080 (và TCP 5000 nếu xem qua trang Flask). Dùng LAN tin cậy cho demo.

Để kiểm tra quyền đọc chéo origin dành cho trang Flask, chạy smoke test với `HLS_URL` và `WEB_ORIGIN` LAN đã nạp, kể cả lúc Flask tắt.

## Xử lý lỗi thường gặp

| Triệu chứng | Cách kiểm tra |
|---|---|
| `docker info` không kết nối được daemon | Trên **Windows**, mở Docker Desktop, đợi Engine chạy ở chế độ Linux containers rồi thử lại. Nếu WSL lỗi, kiểm tra `wsl --status`, cập nhật bằng `wsl --update` và mở lại Docker Desktop. Trên **Ubuntu**, chạy `sudo systemctl status docker`. Nếu dịch vụ đang dừng, chạy `sudo systemctl start docker`. Nếu daemon đã chạy nhưng socket báo `permission denied`, trên máy cá nhân có thể cấp quyền bằng `sudo usermod -aG docker "$(id -un)"`, đăng xuất rồi đăng nhập lại. Nhóm `docker` có quyền tương đương root. |
| `docker compose` không được nhận diện | Mở terminal mới sau khi cài. Trên Windows, kiểm tra Docker Desktop đã cài xong. Trên Ubuntu, kiểm tra gói `docker-compose-v2` hoặc `docker-compose-plugin` theo nguồn cài Docker. |
| OBS báo không thể kết nối hoặc server từ chối publish | Dùng `docker compose ps mediamtx` để kiểm tra cổng TCP 1935 và địa chỉ bind. So khớp **Server** với `RTMP_BASE_URL` và **Stream Key** với một path `personN`. Trên Windows có thể dùng `Test-NetConnection 127.0.0.1 -Port 1935` khi thử loopback. Trong LAN, dùng IP thực của máy chủ. Dừng publisher FFmpeg hoặc OBS khác nếu log báo path đang có nguồn phát. |
| Luồng offline hoặc playlist trả HTTP 404 | Dùng `docker compose logs --tail=50 mediamtx` để tìm thông báo publisher vào đúng `personN`, hai track và dòng `[transcode personN] start`. Khởi chạy nguồn nếu chưa có, giữ nguồn đang phát và chờ khoảng 6 giây cho segment đầu tiên. Kiểm tra `http://<máy-chủ>:8080/hls/personN/master.m3u8`. Nếu có hình mà thiếu tiếng, kiểm tra Audio Mixer và track AAC trong OBS. |
| Có publisher nhưng không có dòng `[transcode personN]` hoặc FFmpeg thoát ngay | Xem toàn bộ log `mediamtx`. Nếu báo `/transcode.sh: not found` hoặc lỗi cú pháp, dựng lại image bằng `docker compose up -d --build` (Dockerfile đã bỏ ký tự CR của checkout Windows). Nếu FFmpeg báo lỗi ghi file, kiểm tra volume `media` bằng `docker compose exec mediamtx ls -la /var/www`. |
| Log FFmpeg in `speed=` thấp hơn `1x`, segment ra chậm, trình phát giật ở mọi mức | Máy không chuyển mã kịp thời gian thực. Dùng `docker stats` xem CPU; giảm số kênh phát cùng lúc. Mỗi kênh cần khoảng 0,6 nhân CPU. |
| Dừng phát mà không thấy phiên trong `/vod/personN/` | Chờ đủ 10 giây. Kiểm tra `HLS_PLAYLIST=event` trong `.env` và đã chạy lại `docker compose up -d`. Log cần có `ffmpeg stopped (exit 0)` rồi `saved VOD`. Nếu container bị tắt đột ngột giữa phiên, phiên dở được lưu thành VOD ở lần phát kế tiếp của cùng kênh. |
| Thiết bị LAN không mở được HLS | Thử URL với IP LAN ngay trên máy chủ. Kiểm tra `BIND_IP`, chạy lại `docker compose up -d` và xác nhận port mapping. Hai thiết bị phải cùng mạng có thể kết nối trực tiếp. Kiểm tra Wi-Fi khách/AP isolation và firewall trên máy chủ. Cho phép TCP 8080 cho thiết bị xem trong LAN tin cậy. Chỉ cần TCP 1935 khi publisher chạy từ máy khác và TCP 5000 khi thử Flask qua LAN. |
| VLC hoặc ffplay phát được nhưng trang Flask hoặc smoke test báo CORS | So khớp `WEB_ORIGIN` với scheme, host và cổng Flask thực tế. Chạy lại `docker compose up -d` để Nginx dựng lại cấu hình từ template và nạp lại `.env` trong terminal kiểm thử. Kiểm tra `Access-Control-Allow-Origin` trong phản hồi của Nginx. |
