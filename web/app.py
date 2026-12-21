"""Flask entry point for the fixed-channel LAN livestream lobby."""

import os
from urllib.parse import urlsplit

from flask import Flask, abort, render_template, request

app = Flask(__name__)


def configured_channels():
    """Return the fixed channel names configured for this LAN deployment."""
    raw_channels = os.environ.get("STREAM_CHANNELS", "person1,person2,person3,person4,person5")
    return tuple(name.strip() for name in raw_channels.split(",") if name.strip())


def hls_base_url():
    """Base URL of the Nginx web server that serves the HLS files.

    HLS_BASE_URL=auto uses the host the viewer typed to open this page, with
    Nginx's port (HLS_PORT, default 8080). One setting then works on loopback,
    LAN and Tailscale, as long as Nginx runs on the same machine as Flask.
    When Nginx itself serves the page (header X-HLS-Same-Origin), the links are
    relative: page and playlists then share whatever address the viewer used.
    """
    base = os.environ.get("HLS_BASE_URL", "http://127.0.0.1:8080").strip()
    if base.lower() != "auto":
        return base.rstrip("/")
    if request.headers.get("X-HLS-Same-Origin") == "1":
        return ""
    host = urlsplit(request.host_url).hostname or "127.0.0.1"
    if ":" in host:  # IPv6 literal
        host = f"[{host}]"
    return f"{request.scheme}://{host}:{os.environ.get('HLS_PORT', '8080')}"


def hls_url(channel):
    """Master playlist of the live session (three renditions) for a channel."""
    return f"{hls_base_url()}/hls/{channel}/master.m3u8"


def vod_api_url(channel):
    """JSON directory listing of the recorded sessions of a channel."""
    return f"{hls_base_url()}/api/vod/{channel}/"


def vod_base_url(channel):
    """Prefix of recorded sessions: <prefix><session>/master.m3u8."""
    return f"{hls_base_url()}/vod/{channel}/"


@app.get("/")
def index():
    channels = configured_channels()
    selected_channel = request.args.get("channel", channels[0] if channels else "")
    if selected_channel not in channels:
        abort(404)

    stream_channels = tuple(
        {
            "id": channel,
            "name": channel.replace("person", "Person ", 1).capitalize(),
            "hls_url": hls_url(channel),
        }
        for channel in channels
    )
    selected_stream = next(channel for channel in stream_channels if channel["id"] == selected_channel)
    return render_template(
        "index.html",
        channels=stream_channels,
        selected_channel=selected_channel,
        selected_stream=selected_stream,
        hls_url=hls_url(selected_channel) if selected_channel else "",
        vod_api_url=vod_api_url(selected_channel) if selected_channel else "",
        vod_base_url=vod_base_url(selected_channel) if selected_channel else "",
    )
