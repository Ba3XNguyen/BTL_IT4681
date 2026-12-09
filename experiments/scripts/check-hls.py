#!/usr/bin/env python3
"""Verify live HLS while a publisher is active."""

import argparse
import os
import re
import sys
import time
from decimal import Decimal, ROUND_HALF_UP
from statistics import mean
from urllib.parse import urljoin
from urllib.request import Request, urlopen


CONFIGURED_SEGMENT_DURATION = Decimal("2")  # hlsSegmentDuration in streaming/mediamtx.yml
FFMPEG_TOLERANCE = Decimal("0.1")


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


def media_playlist(url, origin):
    final_url, lines = read_playlist(url, origin)
    sequence = None
    duration = None
    target_duration = None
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
    return sequence if sequence is not None else 0, target_duration, segments


def check_hls(url, origin, strict_ffmpeg=False):
    master_url, lines = read_playlist(url, origin)
    if any(line.startswith(("#EXTINF:", "#EXT-X-TARGETDURATION:", "#EXT-X-MEDIA-SEQUENCE:")) for line in lines):
        raise ValueError(f"Master playlist contains media tags at {master_url}")
    variant = next(
        (uri for tag, uri in zip(lines, lines[1:])
         if tag.startswith("#EXT-X-STREAM-INF:") and not uri.startswith("#")),
        None,
    )
    if variant is None:
        raise ValueError("Master playlist has no variant URI")

    media_url = urljoin(master_url, variant)
    first_sequence, initial_target, _ = media_playlist(media_url, origin)
    deadline = time.monotonic() + 25
    while time.monotonic() < deadline:
        sequence, target_duration, segments = media_playlist(media_url, origin)
        if target_duration != initial_target:
            raise ValueError(f"EXT-X-TARGETDURATION changed from {initial_target} to {target_duration} s")
        if sequence < first_sequence:
            raise ValueError(f"Media sequence went backwards from {first_sequence} to {sequence}")
        if sequence > first_sequence:
            break
        time.sleep(1)
    else:
        raise ValueError(f"Media sequence did not advance from {first_sequence}")

    durations = [duration for _, duration in segments]
    max_deviation = max(abs(duration - CONFIGURED_SEGMENT_DURATION) for duration in durations)
    print(f"Configured hlsSegmentDuration: {CONFIGURED_SEGMENT_DURATION} s")
    print(f"EXT-X-TARGETDURATION: {target_duration} s")
    print(
        f"EXTINF ({len(durations)} segments): min={min(durations):.3f} s, "
        f"max={max(durations):.3f} s, mean={mean(durations):.3f} s"
    )
    if target_duration != CONFIGURED_SEGMENT_DURATION or max_deviation > FFMPEG_TOLERANCE:
        message = (
            f"Configured duration is {CONFIGURED_SEGMENT_DURATION} s, TARGETDURATION is {target_duration} s, "
            f"and the largest EXTINF deviation is {max_deviation:.3f} s (FFmpeg tolerance ±{FFMPEG_TOLERANCE} s)"
        )
        if strict_ffmpeg:
            raise ValueError(f"Controlled FFmpeg profile mismatch: {message}")
        print(f"WARNING: {message}", file=sys.stderr)

    _, content_type, payload = fetch(segments[-1][0], origin)
    packet_size = 188
    if (
        content_type != "video/mp2t"
        or len(payload) < 3 * packet_size
        or len(payload) % packet_size
        or any(byte != 0x47 for byte in payload[::packet_size])
    ):
        raise ValueError("Segment is not valid MPEG-TS")

    print(f"OK: master, media and MPEG-TS with CORS for {origin}")
    print(f"MEDIA-SEQUENCE: {first_sequence} -> {sequence}")
    print(f"Sample MPEG-TS segment: {len(payload)} bytes ({content_type})")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--strict-ffmpeg", action="store_true", help="require the controlled 2 s FFmpeg profile")
    args = parser.parse_args()
    try:
        check_hls(
            os.environ.get("HLS_URL") or "http://127.0.0.1:8888/mystream/index.m3u8",
            os.environ.get("WEB_ORIGIN") or "http://127.0.0.1:5000",
            args.strict_ffmpeg,
        )
    except (OSError, ValueError) as error:
        raise SystemExit(f"HLS smoke test failed: {error}") from None
