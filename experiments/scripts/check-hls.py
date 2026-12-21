#!/usr/bin/env python3
"""Verify live multi-bitrate HLS from the Nginx web server while a publisher is active."""

import argparse
import os
import re
import sys
import time
from decimal import Decimal, ROUND_HALF_UP
from statistics import mean
from urllib.parse import urljoin
from urllib.request import Request, urlopen


# HLS_SEGMENT_SECONDS in .env / compose.yaml, passed to FFmpeg as -hls_time.
CONFIGURED_SEGMENT_DURATION = Decimal(os.environ.get("HLS_SEGMENT_SECONDS") or "2")
FFMPEG_TOLERANCE = Decimal("0.1")
ALIGNMENT_TOLERANCE = Decimal("0.001")


def fetch(url, origin):
    request = Request(url, headers={"Origin": origin})
    with urlopen(request, timeout=5) as response:
        allowed_origin = response.headers.get("Access-Control-Allow-Origin")
        if allowed_origin != origin:
            raise ValueError(f"CORS at {response.geturl()}: expected {origin}, got {allowed_origin}")
        return response.geturl(), response.headers.get_content_type(), response.read()


def read_playlist(url, origin):
    final_url, _, body = fetch(url, origin)
    lines = [line for line in body.decode().splitlines() if line]
    if not lines or lines[0] != "#EXTM3U":
        raise ValueError(f"Invalid HLS playlist at {final_url}")
    return final_url, lines


def master_variants(url, origin):
    """Return [(uri, attributes)] for every #EXT-X-STREAM-INF in the master playlist."""
    master_url, lines = read_playlist(url, origin)
    if any(line.startswith(("#EXTINF:", "#EXT-X-TARGETDURATION:", "#EXT-X-MEDIA-SEQUENCE:")) for line in lines):
        raise ValueError(f"Master playlist contains media tags at {master_url}")
    variants = []
    for tag, uri in zip(lines, lines[1:]):
        if tag.startswith("#EXT-X-STREAM-INF:") and not uri.startswith("#"):
            attributes = dict(re.findall(r'([A-Z0-9-]+)=("[^"]*"|[^,]*)', tag.split(":", 1)[1]))
            if not re.fullmatch(r"[0-9]+", attributes.get("BANDWIDTH", "")):
                raise ValueError(f"Variant without a valid BANDWIDTH at {master_url}: {tag}")
            variants.append((urljoin(master_url, uri), attributes))
    if not variants:
        raise ValueError("Master playlist has no variant URI")
    return variants


def media_playlist(url, origin):
    """Parse a live media playlist (sliding window or EVENT) without #EXT-X-ENDLIST."""
    final_url, lines = read_playlist(url, origin)
    sequence = None
    duration = None
    target_duration = None
    playlist_type = None
    segments = []
    for line in lines:
        if line.startswith("#EXT-X-MEDIA-SEQUENCE:"):
            value = line.split(":", 1)[1]
            if sequence is not None or segments or not re.fullmatch(r"[0-9]{1,20}", value):
                raise ValueError(f"Invalid EXT-X-MEDIA-SEQUENCE at {final_url}")
            sequence = int(value)
        elif line.startswith("#EXT-X-TARGETDURATION:"):
            value = line.split(":", 1)[1]
            if target_duration is not None or not re.fullmatch(r"[0-9]{1,20}", value) or int(value) == 0:
                raise ValueError(f"Invalid EXT-X-TARGETDURATION at {final_url}")
            target_duration = int(value)
        elif line.startswith("#EXT-X-PLAYLIST-TYPE:"):
            playlist_type = line.split(":", 1)[1]
            if playlist_type != "EVENT":
                raise ValueError(f"Expected a live or EVENT playlist, got {playlist_type} at {final_url}")
        elif line.startswith("#EXTINF:"):
            value, comma, _ = line.split(":", 1)[1].partition(",")
            if duration is not None or not comma or not re.fullmatch(r"[0-9]+(?:\.[0-9]*)?|\.[0-9]+", value):
                raise ValueError(f"Invalid EXTINF at {final_url}: {line}")
            duration = Decimal(value)
            if duration <= 0:
                raise ValueError(f"EXTINF must be positive at {final_url}: {value}")
        elif line == "#EXT-X-ENDLIST" or line.startswith("#EXT-X-STREAM-INF:"):
            raise ValueError(f"Expected a live media playlist at {final_url}")
        elif not line.startswith("#"):
            if duration is None:
                raise ValueError(f"Segment URI without EXTINF at {final_url}: {line}")
            segments.append((urljoin(final_url, line), duration))
            duration = None

    if target_duration is None or not segments or duration is not None:
        raise ValueError(f"Incomplete live media playlist at {final_url}")

    # RFC 8216 §4.3.3.1 compares each EXTINF rounded to the nearest second.
    for _, duration in segments:
        if duration.to_integral_value(rounding=ROUND_HALF_UP) > target_duration:
            raise ValueError(f"EXTINF {duration} s rounds above EXT-X-TARGETDURATION {target_duration} s at {final_url}")
    return sequence if sequence is not None else 0, target_duration, playlist_type, segments


def check_mpegts(url, origin):
    _, content_type, payload = fetch(url, origin)
    packet_size = 188
    if (
        content_type != "video/mp2t"
        or len(payload) < 3 * packet_size
        or len(payload) % packet_size
        or any(byte != 0x47 for byte in payload[::packet_size])
    ):
        raise ValueError(f"Segment is not valid MPEG-TS: {url}")
    return content_type, len(payload)


def check_hls(url, origin, strict_ffmpeg=False, min_variants=3):
    variants = master_variants(url, origin)
    if len(variants) < min_variants:
        raise ValueError(f"Master playlist lists {len(variants)} variant(s), expected at least {min_variants} for ABR")

    # Live progress on the first variant: the index of the newest segment must grow.
    # A sliding window advances EXT-X-MEDIA-SEQUENCE; an EVENT playlist appends segments.
    media_url = variants[0][0]
    first_sequence, initial_target, playlist_type, first_segments = media_playlist(media_url, origin)
    first_last = first_sequence + len(first_segments) - 1
    deadline = time.monotonic() + 25
    while time.monotonic() < deadline:
        sequence, target_duration, playlist_type, segments = media_playlist(media_url, origin)
        if target_duration != initial_target:
            raise ValueError(f"EXT-X-TARGETDURATION changed from {initial_target} to {target_duration} s")
        if sequence < first_sequence:
            raise ValueError(f"Media sequence went backwards from {first_sequence} to {sequence}")
        last = sequence + len(segments) - 1
        if last > first_last:
            progress = (sequence, last)
            break
        time.sleep(1)
    else:
        raise ValueError(f"Newest segment did not advance from index {first_last}")

    print(f"Playlist type: {playlist_type or 'live sliding window'}")
    print(f"Configured segment duration: {CONFIGURED_SEGMENT_DURATION} s")
    print(f"Variants in master playlist: {len(variants)}")

    # Every rendition: valid live playlist, EXTINF statistics, MPEG-TS segment,
    # and segments aligned with the first rendition (same index -> same duration).
    reference = None
    for variant_url, attributes in variants:
        sequence, target_duration, _, segments = media_playlist(variant_url, origin)
        durations = [duration for _, duration in segments]
        by_index = {sequence + i: duration for i, duration in enumerate(durations)}
        if reference is None:
            reference = by_index
        else:
            common = sorted(set(reference) & set(by_index))
            if not common:
                raise ValueError(f"No common segment index with the first variant: {variant_url}")
            misaligned = [i for i in common if abs(reference[i] - by_index[i]) > ALIGNMENT_TOLERANCE]
            if misaligned:
                raise ValueError(f"Segments {misaligned[:5]} are not aligned with the first variant: {variant_url}")

        content_type, size = check_mpegts(segments[-1][0], origin)
        max_deviation = max(abs(duration - CONFIGURED_SEGMENT_DURATION) for duration in durations)
        print(
            f"- {attributes.get('RESOLUTION', '?'):>9}  BANDWIDTH={int(attributes['BANDWIDTH']) / 1e6:.2f} Mbit/s  "
            f"TARGETDURATION={target_duration} s  EXTINF ({len(durations)}): min={min(durations):.3f} "
            f"max={max(durations):.3f} mean={mean(durations):.3f} s  last segment {size} bytes ({content_type})"
        )
        if target_duration != CONFIGURED_SEGMENT_DURATION or max_deviation > FFMPEG_TOLERANCE:
            message = (
                f"{variant_url}: configured duration is {CONFIGURED_SEGMENT_DURATION} s, TARGETDURATION is "
                f"{target_duration} s, and the largest EXTINF deviation is {max_deviation:.3f} s "
                f"(FFmpeg tolerance ±{FFMPEG_TOLERANCE} s)"
            )
            if strict_ffmpeg:
                raise ValueError(f"Controlled FFmpeg profile mismatch: {message}")
            print(f"WARNING: {message}", file=sys.stderr)

    print(f"OK: master, {len(variants)} aligned media playlists and MPEG-TS with CORS for {origin}")
    print(f"MEDIA-SEQUENCE: {first_sequence} -> {progress[0]}, newest segment index: {first_last} -> {progress[1]}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--strict-ffmpeg", action="store_true", help="require the controlled segment duration")
    parser.add_argument("--min-variants", type=int, default=3, help="minimum number of ABR renditions (default 3)")
    args = parser.parse_args()
    try:
        check_hls(
            os.environ.get("HLS_URL") or "http://127.0.0.1:8080/hls/person1/master.m3u8",
            os.environ.get("WEB_ORIGIN") or "http://127.0.0.1:5000",
            args.strict_ffmpeg,
            args.min_variants,
        )
    except (OSError, ValueError) as error:
        raise SystemExit(f"HLS smoke test failed: {error}") from None
