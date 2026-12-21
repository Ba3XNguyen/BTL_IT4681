#!/usr/bin/env bash
# Nguồn thử có in đồng hồ của máy phát (đến mili giây) vào hình, dùng cho các
# kịch bản đo A–E, đặc biệt là đo độ trễ đầu cuối (kịch bản E): so giờ in trong
# khung hình đang phát với giờ của máy xem tại cùng lúc.
#
#   bash experiments/scripts/fake-camera-clock.sh                  # RTMP_URL hoặc person1 trên máy này
#   bash experiments/scripts/fake-camera-clock.sh rtmp://IP_LAN:1935/person2
#
# FONT: đường dẫn tới một font TrueType có chữ số, ví dụ trên Windows (Git Bash)
#   FONT='C\:/Windows/Fonts/consola.ttf' bash experiments/scripts/fake-camera-clock.sh
# Máy phát và máy xem nên đồng bộ giờ (NTP), hoặc dùng chung một máy.
set -euo pipefail

url="${1:-${RTMP_URL:-rtmp://127.0.0.1:1935/person1}}"
case "$url" in
    rtmp://?*) ;;
    *)
        printf 'Cần một URL rtmp://, ví dụ rtmp://127.0.0.1:1935/person1\n' >&2
        exit 2
        ;;
esac

font="${FONT:-/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf}"
# Số giây tính từ 0 giờ (giờ địa phương) lúc bắt đầu phát; khung hình có pts t
# hiện giờ OFFSET + t.
offset=$(date +"%H %M %S %N" | awk '{printf "%.3f", $1*3600 + $2*60 + $3 + $4/1e9}')
clock="drawtext=fontfile=${font}:text='%{pts\:hms\:${offset}\:24HH}':fontsize=60:fontcolor=white:box=1:boxcolor=black@0.75:boxborderw=12:x=40:y=70"
label="drawtext=fontfile=${font}:text='CAM 01 - 1280x720 30fps':fontsize=28:fontcolor=white:box=1:boxcolor=black@0.5:boxborderw=8:x=40:y=h-80"

# Replace the shell so FFmpeg receives Ctrl+C directly.
exec ffmpeg -hide_banner -nostdin -loglevel warning \
    -re -f lavfi -i 'testsrc2=size=1280x720:rate=30' \
    -re -f lavfi -i 'sine=frequency=440:sample_rate=48000' \
    -map 0:v:0 -map 1:a:0 -vf "${clock},${label}" \
    -c:v libx264 -preset veryfast -tune zerolatency -pix_fmt yuv420p \
    -g 60 -b:v 3000k -maxrate 3000k -bufsize 3000k \
    -c:a aac -b:a 128k -ac 2 \
    -flvflags no_duration_filesize -f flv "$url"
