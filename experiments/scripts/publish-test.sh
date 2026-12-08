#!/usr/bin/env bash
set -eu

rtmp_url="${RTMP_URL:-rtmp://127.0.0.1:1935/mystream}"

case "$rtmp_url" in
    rtmp://?*) ;;
    *)
        printf 'RTMP_URL must be an rtmp:// URL.\n' >&2
        exit 2
        ;;
esac

# Replace the shell so FFmpeg receives Ctrl+C directly.
exec ffmpeg -hide_banner -nostdin \
    -re -f lavfi -i 'testsrc2=size=1280x720:rate=25' \
    -re -f lavfi -i 'sine=frequency=1000:sample_rate=48000' \
    -map 0:v:0 -map 1:a:0 \
    -c:v libx264 -preset veryfast -tune zerolatency -pix_fmt yuv420p \
    -b:v 2000k -maxrate 2000k -bufsize 4000k -x264-params nal-hrd=cbr \
    -g 50 -keyint_min 50 -sc_threshold 0 \
    -c:a aac -profile:a aac_low -b:a 160k -ac 2 \
    -flvflags no_duration_filesize -f flv "$rtmp_url"
