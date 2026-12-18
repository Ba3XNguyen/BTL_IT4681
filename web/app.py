"""Flask entry point for the fixed-channel LAN livestream lobby."""

import os

from flask import Flask, abort, render_template, request

app = Flask(__name__)


def configured_channels():
    """Return the fixed channel names configured for this LAN deployment."""
    raw_channels = os.environ.get("STREAM_CHANNELS", "person1,person2,person3,person4,person5")
    return tuple(name.strip() for name in raw_channels.split(",") if name.strip())


def hls_url(channel):
    base_url = os.environ.get("HLS_BASE_URL", "http://127.0.0.1:8888").rstrip("/")
    return f"{base_url}/{channel}/index.m3u8"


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
    )
