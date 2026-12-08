"""Flask entry point for the livestream page."""

import os

from flask import Flask, render_template

app = Flask(__name__)


@app.get("/")
def index():
    return render_template("index.html", hls_url=os.environ.get("HLS_URL", ""))
