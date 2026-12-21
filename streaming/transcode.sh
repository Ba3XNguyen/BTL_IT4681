#!/bin/sh
# Encode + Stream Segmenter của HLS server, chạy bên trong container MediaMTX.
#
# MediaMTX gọi script này (runOnOnline trong mediamtx.yml) mỗi khi một kênh
# personN bắt đầu có người phát, và gửi SIGINT khi người phát ngắt. Script:
#   1. kéo lại luồng của kênh từ MediaMTX qua RTMP (127.0.0.1:1935),
#   2. chuyển mã ra 3 mức 720p / 480p / 360p (H.264 + AAC) cho ABR,
#   3. cắt segment HLS, ghi playlist và segment vào $HLS_ROOT/<kênh>/,
#      Nginx phát thư mục này qua HTTP,
#   4. hết phiên ở chế độ event: chuyển cả phiên sang $VOD_ROOT/<kênh>/<giờ UTC>/
#      để xem lại (VOD). Chế độ live chỉ giữ cửa sổ trượt nên không lưu.
#
# Biến môi trường (đặt trong compose.yaml / .env):
#   HLS_PLAYLIST=event|live   mặc định event
#   HLS_SEGMENT_SECONDS=2     độ dài segment, cũng là khoảng cách keyframe
#   HLS_LIST_SIZE=6           số segment trong playlist ở chế độ live
#   HLS_VOD_GRACE_SECONDS=10  thời gian giữ playlist cuối cho người đang xem tải nốt
set -u

CH="${MTX_PATH:?MTX_PATH is empty: MediaMTX must start this script}"
SRC="rtmp://127.0.0.1:1935/$CH"
HLS_ROOT="${HLS_ROOT:-/var/www/hls}"
VOD_ROOT="${VOD_ROOT:-/var/www/vod}"
PLAYLIST="${HLS_PLAYLIST:-event}"
SEG="${HLS_SEGMENT_SECONDS:-2}"
LIST="${HLS_LIST_SIZE:-6}"
GRACE="${HLS_VOD_GRACE_SECONDS:-10}"
OUT="$HLS_ROOT/$CH"

log() { echo "[transcode $CH] $*" >&2; }

# Đóng phiên đang nằm trong $OUT. Playlist EVENT được chốt thành VOD
# (#EXT-X-ENDLIST, PLAYLIST-TYPE:VOD) rồi chuyển sang kho VOD; các trường hợp
# còn lại (chế độ live, phiên chưa có segment nào) thì xóa.
close_session() {
  [ -d "$OUT" ] || return 0
  stamp=$(cut -d' ' -f1 "$OUT/.session" 2>/dev/null)
  mode=$(cut -d' ' -f3 "$OUT/.session" 2>/dev/null)
  [ -n "$stamp" ] || stamp=$(date -u +%Y%m%dT%H%M%SZ)
  if ls "$OUT"/*/index.m3u8 >/dev/null 2>&1 && { [ "$mode" = event ] ||
       grep -qs '^#EXT-X-PLAYLIST-TYPE:EVENT' "$OUT"/*/index.m3u8; }; then
    for pl in "$OUT"/*/index.m3u8; do
      grep -q '^#EXT-X-ENDLIST' "$pl" || echo '#EXT-X-ENDLIST' >> "$pl"
      sed -i 's/^#EXT-X-PLAYLIST-TYPE:EVENT$/#EXT-X-PLAYLIST-TYPE:VOD/' "$pl"
    done
    dest="$VOD_ROOT/$CH/$stamp"
    [ -e "$dest" ] && dest="$dest-$$"
    rm -f "$OUT/.session"
    mkdir -p "$VOD_ROOT/$CH" && mv "$OUT" "$dest" && log "saved VOD: $dest"
  else
    rm -rf "$OUT"
  fi
}

# Khi người phát ngắt, MediaMTX gửi SIGINT cho cả nhóm tiến trình và đóng kết
# nối RTMP, nên FFmpeg tự ghi nốt segment cuối và #EXT-X-ENDLIST rồi thoát.
# Script chỉ bỏ qua tín hiệu để còn chạy tiếp phần lưu VOD. Không gửi thêm tín
# hiệu cho FFmpeg: từ tín hiệu thứ hai FFmpeg hủy mọi thao tác ghi file và để
# lại playlist rỗng.
trap ':' INT TERM

mkdir -p "$HLS_ROOT" "$VOD_ROOT"

# Phiên trước của kênh còn sót (người phát vừa kết nối lại, hoặc container bị
# tắt đột ngột): chờ FFmpeg cũ thoát rồi đóng phiên đó trước khi mở phiên mới.
if [ -f "$OUT/.session" ]; then
  old_ff=$(cut -d' ' -f2 "$OUT/.session")
  i=0
  while [ -n "$old_ff" ] && kill -0 "$old_ff" 2>/dev/null && [ "$i" -lt 10 ]; do
    sleep 1
    i=$((i + 1))
  done
fi
close_session
mkdir -p "$OUT"
STAMP=$(date -u +%Y%m%dT%H%M%SZ)

if [ "$PLAYLIST" = event ]; then
  # Giữ mọi segment: đang live vẫn tua lại được, hết live thành VOD.
  set -- -hls_playlist_type event -hls_flags independent_segments
else
  # Cửa sổ trượt LIST segment, segment cũ bị xóa.
  set -- -hls_list_size "$LIST" -hls_flags delete_segments+independent_segments
fi

log "start: $SRC -> $OUT (720p/480p/360p, segment ${SEG}s, playlist $PLAYLIST)"

# Encode: mỗi segment phải mở đầu bằng keyframe, nên ép keyframe đúng mỗi SEG
# giây và tắt keyframe theo cảnh để ranh giới segment của 3 mức thẳng hàng,
# nhờ vậy trình phát đổi mức giữa hai segment mà không bị giật.
ffmpeg -hide_banner -nostdin -loglevel warning -stats -stats_period 10 \
  -i "$SRC" \
  -filter_complex "[0:v]split=3[a][b][c];[a]scale=-2:720[v720];[b]scale=-2:480[v480];[c]scale=-2:360[v360]" \
  -map "[v720]" -map "[v480]" -map "[v360]" -map 0:a:0 -map 0:a:0 -map 0:a:0 \
  -c:v libx264 -preset veryfast -tune zerolatency \
  -force_key_frames "expr:gte(t,n_forced*$SEG)" -sc_threshold 0 \
  -b:v:0 2800k -b:v:1 1400k -b:v:2 800k \
  -c:a aac -b:a 128k -ac 2 \
  -f hls -hls_time "$SEG" "$@" \
  -master_pl_name master.m3u8 \
  -hls_segment_filename "$OUT/%v/seg_%05d.ts" \
  -var_stream_map "v:0,a:0,name:720p v:1,a:1,name:480p v:2,a:2,name:360p" \
  "$OUT/%v/index.m3u8" &
FF=$!
echo "$STAMP $FF $PLAYLIST" > "$OUT/.session"

CODE=0
while :; do
  wait "$FF"
  CODE=$?
  kill -0 "$FF" 2>/dev/null || break
done
trap - INT TERM
[ "$CODE" -eq 255 ] && CODE=0   # FFmpeg trả 255 khi dừng vì tín hiệu
log "ffmpeg stopped (exit $CODE)"

# Giữ playlist cuối thêm một lúc cho người đang xem tải nốt các segment cuối,
# rồi đóng phiên, trừ khi thư mục đã thuộc về một phiên mới của cùng kênh.
sleep "$GRACE"
if [ "$(cat "$OUT/.session" 2>/dev/null)" = "$STAMP $FF $PLAYLIST" ]; then
  close_session
fi
exit "$CODE"
