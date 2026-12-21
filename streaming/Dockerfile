# Ingest (MediaMTX) + Encode/Segmenter (FFmpeg) trong cùng một container.
# Bản -ffmpeg của MediaMTX dựng trên Alpine 3.24, có sẵn FFmpeg với libx264 và AAC.
FROM bluenviron/mediamtx:1.22.1-ffmpeg

COPY transcode.sh /transcode.sh
# Bỏ ký tự CR phòng khi file bị checkout kiểu Windows (CRLF) làm /bin/sh báo lỗi.
RUN sed -i 's/\r$//' /transcode.sh \
    && chmod 755 /transcode.sh \
    && mkdir -p /var/www/hls /var/www/vod
