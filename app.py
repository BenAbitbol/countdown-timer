#!/usr/bin/env python3
"""
Countdown Timer Server - Self-hosted Sendtric alternative
No view limits. Generates countdown timer images for email campaigns.

Can run with:
  - Flask (production): pip install flask && python app.py
  - Stdlib (zero dependencies): python app.py --stdlib
  - Gunicorn: gunicorn app:flask_app -b 0.0.0.0:8080
"""

import os
import sys
import json
import time
import hashlib
import urllib.parse
from datetime import datetime, timezone

from image_generator import (
    generate_countdown_image,
    generate_animated_gif,
    TRANSLATIONS,
    FONT_FAMILIES,
)

# ─── Configuration ───────────────────────────────────────────────────────────
HOST = os.environ.get("HOST", "0.0.0.0")
PORT = int(os.environ.get("PORT", "8080"))
BASE_URL = os.environ.get("BASE_URL", "")  # e.g. https://timer.yourdomain.com
DEBUG = os.environ.get("DEBUG", "false").lower() == "true"


def get_base_url(request_host=None):
    """Get the base URL for generating embed codes."""
    if BASE_URL:
        return BASE_URL.rstrip("/")
    if request_host:
        return f"http://{request_host}"
    return f"http://localhost:{PORT}"


# ─── Timer image response ────────────────────────────────────────────────────

def parse_timer_params(params):
    """Parse and validate timer parameters from query string."""
    try:
        target_ts = int(params.get("d", params.get("to", "0")))
    except (ValueError, TypeError):
        target_ts = 0

    bg = params.get("bg", "ffffff")
    dc = params.get("dc", "000000")
    lc = params.get("lc", "666666")
    lang = params.get("lang", "en")
    show_days = params.get("days", "1") == "1"
    width = min(int(params.get("w", "600")), 1200)
    height = min(int(params.get("h", "130")), 400)
    transparent = params.get("t", "0") == "1"
    animated = params.get("gif", "1") == "1"  # GIF animated by default
    gif_frames = min(int(params.get("frames", "30")), 60)
    font_family = params.get("font", None)

    # Validate font family
    if font_family and font_family not in FONT_FAMILIES:
        font_family = None  # fallback to default

    # Sanitize hex colors
    for color in [bg, dc, lc]:
        color_clean = color.lstrip('#')
        if not all(c in '0123456789abcdefABCDEF' for c in color_clean):
            bg, dc, lc = "ffffff", "000000", "666666"
            break

    return {
        "target_timestamp": target_ts,
        "bg_color": bg.lstrip('#'),
        "digit_color": dc.lstrip('#'),
        "label_color": lc.lstrip('#'),
        "lang": lang if lang in TRANSLATIONS else "en",
        "show_days": show_days,
        "width": width,
        "height": height,
        "transparent": transparent,
        "animated": animated,
        "gif_frames": gif_frames,
        "font_family": font_family,
    }


def generate_timer_response(params):
    """Generate the timer image bytes and headers."""
    timer_params = parse_timer_params(params)

    if timer_params["target_timestamp"] == 0:
        # Return a 1x1 transparent pixel
        return (
            b'\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01'
            b'\x00\x00\x00\x01\x08\x06\x00\x00\x00\x1f\x15\xc4\x89'
            b'\x00\x00\x00\nIDATx\x9cc\x00\x01\x00\x00\x05\x00\x01'
            b'\r\n\xb4\x00\x00\x00\x00IEND\xaeB`\x82',
            "image/png",
        )

    animated = timer_params.pop("animated", True)
    gif_frames = timer_params.pop("gif_frames", 30)
    font_family = timer_params.pop("font_family", None)

    if animated:
        img_bytes = generate_animated_gif(**timer_params, frames=gif_frames, font_family=font_family)
        content_type = "image/gif"
    else:
        img_bytes = generate_countdown_image(**timer_params, font_family=font_family)
        content_type = "image/png"

    return img_bytes, content_type


# ─── HTML Template loading ───────────────────────────────────────────────────

TEMPLATE_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "templates")


def load_template(name):
    with open(os.path.join(TEMPLATE_DIR, name), "r") as f:
        return f.read()


# ══════════════════════════════════════════════════════════════════════════════
# Flask Application
# ══════════════════════════════════════════════════════════════════════════════

def create_flask_app():
    from flask import Flask, request, send_file, jsonify, render_template_string
    app = Flask(__name__, template_folder=TEMPLATE_DIR)

    @app.route("/")
    def index():
        html = load_template("index.html")
        return html

    @app.route("/countdown/timer.gif")
    @app.route("/countdown/timer.png")
    def timer_image():
        img_bytes, content_type = generate_timer_response(request.args)
        ext = "gif" if content_type == "image/gif" else "png"
        response = send_file(
            __import__("io").BytesIO(img_bytes),
            mimetype=content_type,
            download_name=f"timer.{ext}",
        )
        # Anti-cache headers for email clients
        response.headers["Cache-Control"] = "no-cache, no-store, must-revalidate, max-age=0"
        response.headers["Pragma"] = "no-cache"
        response.headers["Expires"] = "0"
        response.headers["Access-Control-Allow-Origin"] = "*"
        return response

    @app.route("/api/generate", methods=["POST"])
    def api_generate():
        data = request.get_json() or {}
        base = get_base_url(request.host)

        # Build timer URL
        params = {
            "d": data.get("target_timestamp", 0),
            "bg": data.get("bg_color", "ffffff"),
            "dc": data.get("digit_color", "000000"),
            "lc": data.get("label_color", "666666"),
            "lang": data.get("lang", "en"),
            "days": "1" if data.get("show_days", True) else "0",
        }

        font = data.get("font_family")
        if font and font in FONT_FAMILIES:
            params["font"] = font

        query = urllib.parse.urlencode(params)
        timer_url = f"{base}/countdown/timer.png?{query}"

        html_code = (
            f'<a href="#" target="_blank">\n'
            f'  <img src="{timer_url}" alt="Countdown Timer" '
            f'style="display: block; max-width: 500px; width: 100%;" />\n'
            f'</a>'
        )

        # Table HTML (email-safe)
        table_code = (
            f'<table align="center" cellpadding="0" cellspacing="0" border="0">\n'
            f'  <tbody>\n'
            f'    <tr>\n'
            f'      <td>\n'
            f'        <img src="{timer_url}" alt="Countdown Timer" '
            f'style="display: block; max-width: 600px; width: 100%;" />\n'
            f'      </td>\n'
            f'    </tr>\n'
            f'  </tbody>\n'
            f'</table>'
        )

        # Dynamic timer URL (with Unix timestamp placeholder)
        dynamic_params = dict(params)
        dynamic_params["d"] = "{{UNIX_TIMESTAMP}}"
        dynamic_query = urllib.parse.urlencode(dynamic_params, quote_via=urllib.parse.quote)
        dynamic_url = f"{base}/countdown/timer.png?{dynamic_query}"
        dynamic_code = (
            f'<img src="{dynamic_url}" alt="Countdown Timer" '
            f'style="display: block; max-width: 500px; width: 100%;" />'
        )

        return jsonify({
            "timer_url": timer_url,
            "html_code": html_code,
            "table_code": table_code,
            "dynamic_url": dynamic_url,
            "dynamic_code": dynamic_code,
        })

    @app.route("/health")
    def health():
        return jsonify({"status": "ok", "timestamp": int(time.time())})

    return app


# ══════════════════════════════════════════════════════════════════════════════
# Stdlib HTTP Server (fallback, zero extra dependencies)
# ══════════════════════════════════════════════════════════════════════════════

def run_stdlib_server():
    from http.server import HTTPServer, BaseHTTPRequestHandler
    import json as json_mod

    class TimerHandler(BaseHTTPRequestHandler):
        def do_GET(self):
            parsed = urllib.parse.urlparse(self.path)
            path = parsed.path
            params = dict(urllib.parse.parse_qsl(parsed.query))

            if path == "/" or path == "/index.html":
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.end_headers()
                html = load_template("index.html")
                self.wfile.write(html.encode("utf-8"))

            elif path in ("/countdown/timer.png", "/countdown/timer.gif"):
                img_bytes, content_type = generate_timer_response(params)
                self.send_response(200)
                self.send_header("Content-Type", content_type)
                self.send_header("Content-Length", str(len(img_bytes)))
                self.send_header("Cache-Control", "no-cache, no-store, must-revalidate, max-age=0")
                self.send_header("Pragma", "no-cache")
                self.send_header("Expires", "0")
                self.send_header("Access-Control-Allow-Origin", "*")
                self.end_headers()
                self.wfile.write(img_bytes)

            elif path == "/health":
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(json_mod.dumps({"status": "ok"}).encode())

            else:
                self.send_response(404)
                self.send_header("Content-Type", "text/plain")
                self.end_headers()
                self.wfile.write(b"Not Found")

        def do_HEAD(self):
            """Support HEAD requests (used by some email clients)."""
            parsed = urllib.parse.urlparse(self.path)
            path = parsed.path
            params = dict(urllib.parse.parse_qsl(parsed.query))

            if path in ("/countdown/timer.png", "/countdown/timer.gif"):
                img_bytes, content_type = generate_timer_response(params)
                self.send_response(200)
                self.send_header("Content-Type", content_type)
                self.send_header("Content-Length", str(len(img_bytes)))
                self.send_header("Cache-Control", "no-cache, no-store, must-revalidate, max-age=0")
                self.send_header("Pragma", "no-cache")
                self.send_header("Expires", "0")
                self.send_header("Access-Control-Allow-Origin", "*")
                self.end_headers()
            else:
                self.send_response(200)
                self.end_headers()

        def do_POST(self):
            parsed = urllib.parse.urlparse(self.path)
            if parsed.path == "/api/generate":
                content_length = int(self.headers.get("Content-Length", 0))
                body = self.rfile.read(content_length)
                data = json_mod.loads(body) if body else {}

                base = get_base_url(self.headers.get("Host"))
                params = {
                    "d": data.get("target_timestamp", 0),
                    "bg": data.get("bg_color", "ffffff"),
                    "dc": data.get("digit_color", "000000"),
                    "lc": data.get("label_color", "666666"),
                    "lang": data.get("lang", "en"),
                    "days": "1" if data.get("show_days", True) else "0",
                }

                font = data.get("font_family")
                if font and font in FONT_FAMILIES:
                    params["font"] = font

                query = urllib.parse.urlencode(params)
                timer_url = f"{base}/countdown/timer.png?{query}"

                html_code = (
                    f'<a href="#" target="_blank">\n'
                    f'  <img src="{timer_url}" alt="Countdown Timer" '
                    f'style="display: block; max-width: 500px; width: 100%;" />\n'
                    f'</a>'
                )

                table_code = (
                    f'<table align="center" cellpadding="0" cellspacing="0" border="0">\n'
                    f'  <tbody>\n'
                    f'    <tr>\n'
                    f'      <td>\n'
                    f'        <img src="{timer_url}" alt="Countdown Timer" '
                    f'style="display: block; max-width: 600px; width: 100%;" />\n'
                    f'      </td>\n'
                    f'    </tr>\n'
                    f'  </tbody>\n'
                    f'</table>'
                )

                dynamic_params = dict(params)
                dynamic_params["d"] = "{{UNIX_TIMESTAMP}}"
                dynamic_query = urllib.parse.urlencode(dynamic_params, quote_via=urllib.parse.quote)
                dynamic_url = f"{base}/countdown/timer.png?{dynamic_query}"
                dynamic_code = (
                    f'<img src="{dynamic_url}" alt="Countdown Timer" '
                    f'style="display: block; max-width: 500px; width: 100%;" />'
                )

                result = json_mod.dumps({
                    "timer_url": timer_url,
                    "html_code": html_code,
                    "table_code": table_code,
                    "dynamic_url": dynamic_url,
                    "dynamic_code": dynamic_code,
                })

                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(result)))
                self.end_headers()
                self.wfile.write(result.encode())
            else:
                self.send_response(404)
                self.end_headers()

        def log_message(self, format, *args):
            if DEBUG:
                super().log_message(format, *args)

    server = HTTPServer((HOST, PORT), TimerHandler)
    print(f"🚀 Countdown Timer Server running at http://{HOST}:{PORT}")
    print(f"   Open http://localhost:{PORT} in your browser to create timers")
    server.serve_forever()


# ══════════════════════════════════════════════════════════════════════════════
# Entry point
# ══════════════════════════════════════════════════════════════════════════════

# Flask app instance for gunicorn
try:
    flask_app = create_flask_app()
except ImportError:
    flask_app = None

if __name__ == "__main__":
    if "--stdlib" in sys.argv or flask_app is None:
        print("Starting with stdlib HTTP server...")
        run_stdlib_server()
    else:
        print(f"Starting Flask server on {HOST}:{PORT}...")
        flask_app.run(host=HOST, port=PORT, debug=DEBUG)
