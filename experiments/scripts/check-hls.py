#!/usr/bin/env python3
"""Verify live HLS while a publisher is active."""

import os
import time
from urllib.parse import urljoin
from urllib.request import Request, urlopen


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
            sequence = int(line.split(":", 1)[1])
        elif line.startswith("#EXT-X-TARGETDURATION:"):
            target_duration = int(line.split(":", 1)[1])
        elif line.startswith("#EXTINF:"):
            duration = float(line.split(":", 1)[1].split(",", 1)[0])
        elif not line.startswith("#") and duration is not None:
            segments.append((urljoin(final_url, line), duration))
            duration = None

    if sequence is None or target_duration is None or not segments or "#EXT-X-ENDLIST" in lines:
        raise ValueError(f"No live media playlist at {final_url}")
    return sequence, target_duration, segments


def check_hls(url, origin):
    master_url, lines = read_playlist(url, origin)
    variant = next(
        (uri for tag, uri in zip(lines, lines[1:])
         if tag.startswith("#EXT-X-STREAM-INF:") and not uri.startswith("#")),
        None,
    )
    if variant is None:
        raise ValueError("Master playlist has no variant URI")

    media_url = urljoin(master_url, variant)
    first_sequence, _, _ = media_playlist(media_url, origin)
    deadline = time.monotonic() + 25
    while time.monotonic() < deadline:
        sequence, target_duration, segments = media_playlist(media_url, origin)
        if sequence > first_sequence:
            break
        time.sleep(1)
    else:
        raise ValueError(f"Media sequence did not advance from {first_sequence}")

    durations = [duration for _, duration in segments]
    if target_duration != 2 or any(not 1.9 <= duration <= 2.1 for duration in durations):
        raise ValueError(f"Expected 2 s segments, got target={target_duration}, EXTINF={durations}")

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
    print(f"TARGETDURATION: {target_duration} s; EXTINF: {durations} s")
    print(f"Sample MPEG-TS segment: {len(payload)} bytes ({content_type})")


if __name__ == "__main__":
    try:
        check_hls(
            os.environ.get("HLS_URL") or "http://127.0.0.1:8888/mystream/index.m3u8",
            os.environ.get("WEB_ORIGIN") or "http://127.0.0.1:5000",
        )
    except (OSError, ValueError) as error:
        raise SystemExit(f"HLS smoke test failed: {error}") from None
