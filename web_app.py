#!/usr/bin/env python3
"""
web_app.py
==========
Browser-based front end for Port Status Checker.

Runs a local Flask server and automatically opens the UI in the
system's default browser (e.g. Chrome). Reuses the exact same
validation and scanning engine as the CLI (validator.py, scanner.py,
utils.py) so behavior is identical between `main.py` and the web UI.

Run with:
    python web_app.py

Then open (or let it auto-open):
    http://127.0.0.1:5000
"""

from __future__ import annotations

import threading
import time
import webbrowser

from flask import Flask, jsonify, render_template, request, send_from_directory
from werkzeug.utils import secure_filename

from config import APP_NAME, APP_VERSION, DEFAULT_MAX_THREADS, DEFAULT_TIMEOUT, RESULTS_DIR
from logger import get_logger
from scanner import PortScanner
from utils import save_results_csv, save_results_txt
from validator import (
    ValidationError,
    validate_host,
    validate_port,
    validate_port_range,
    validate_timeout,
)

app = Flask(__name__)
logger = get_logger(name="port_status_checker_web")

HOST = "127.0.0.1"
PORT = 5000

# Safety cap: the web UI blocks on a single HTTP request while scanning,
# so a very large range would leave the browser waiting a long time.
# The CLI (main.py) has no such cap.
MAX_WEB_RANGE_SIZE = 5000


@app.route("/")
def index():
    """Serve the single-page web UI."""
    return render_template("index.html", app_name=APP_NAME, app_version=APP_VERSION)


@app.route("/api/scan", methods=["POST"])
def api_scan():
    """
    Run a port scan based on JSON input from the web UI.

    Expected JSON body:
        {
            "host": "google.com",
            "mode": "single" | "range",
            "port": 443,               # required if mode == "single"
            "start": 1, "end": 100,    # required if mode == "range"
            "timeout": 1.0,
            "threads": 100,
            "save_csv": false,
            "save_txt": false
        }

    Returns:
        JSON with resolved host info, per-port results, a summary,
        scan duration, and (optionally) download links.
    """
    data = request.get_json(silent=True) or {}

    try:
        resolved = validate_host(data.get("host", ""))
        timeout = validate_timeout(data.get("timeout", DEFAULT_TIMEOUT))
        threads = int(data.get("threads", DEFAULT_MAX_THREADS)) or DEFAULT_MAX_THREADS
        mode = data.get("mode", "single")

        if mode == "single":
            port = validate_port(data.get("port"))
            ports_desc = f"port {port}"
        else:
            start, end = validate_port_range(data.get("start"), data.get("end"))
            if (end - start + 1) > MAX_WEB_RANGE_SIZE:
                raise ValidationError(
                    f"Range too large for the web UI ({end - start + 1} ports). "
                    f"Max is {MAX_WEB_RANGE_SIZE}. Use the CLI (main.py) for larger scans."
                )
            ports_desc = f"ports {start}-{end}"
    except ValidationError as exc:
        logger.warning("Web scan validation failed: %s", exc)
        return jsonify({"ok": False, "error": str(exc)}), 400
    except (TypeError, ValueError):
        return jsonify({"ok": False, "error": "Invalid or missing input."}), 400

    scanner = PortScanner(resolved.ip_address, timeout=timeout, max_threads=threads)

    logger.info("Web scan starting | host=%s ip=%s %s", resolved.original, resolved.ip_address, ports_desc)
    start_time = time.perf_counter()

    if mode == "single":
        results = [scanner.check_port(port)]
    else:
        results = scanner.scan_range(start, end)

    duration = time.perf_counter() - start_time

    open_count = sum(1 for r in results if r.is_open)
    closed_count = len(results) - open_count

    response = {
        "ok": True,
        "host": resolved.original,
        "ip_address": resolved.ip_address,
        "duration_seconds": round(duration, 3),
        "summary": {
            "total": len(results),
            "open": open_count,
            "closed": closed_count,
        },
        "results": [
            {
                "port": r.port,
                "service": r.service,
                "is_open": r.is_open,
                "response_time_ms": round(r.response_time_ms, 2),
                "error": r.error,
            }
            for r in results
        ],
        "downloads": {},
    }

    if data.get("save_txt"):
        path = save_results_txt(results, resolved.original, resolved.ip_address, duration)
        response["downloads"]["txt"] = f"/download/{secure_filename(path.split('/')[-1])}"

    if data.get("save_csv"):
        path = save_results_csv(results, resolved.original, resolved.ip_address)
        response["downloads"]["csv"] = f"/download/{secure_filename(path.split('/')[-1])}"

    logger.info(
        "Web scan complete | host=%s total=%d open=%d closed=%d duration=%.2fs",
        resolved.original,
        len(results),
        open_count,
        closed_count,
        duration,
    )

    return jsonify(response)


@app.route("/download/<path:filename>")
def download(filename: str):
    """
    Serve a previously saved report file from the results/ directory.

    Only files inside RESULTS_DIR can be served; filenames are
    sanitized with secure_filename to prevent path traversal.
    """
    safe_name = secure_filename(filename)
    return send_from_directory(RESULTS_DIR, safe_name, as_attachment=True)


@app.errorhandler(404)
def not_found(_error):
    return jsonify({"ok": False, "error": "Not found."}), 404


@app.errorhandler(500)
def server_error(_error):
    return jsonify({"ok": False, "error": "Internal server error."}), 500


def _open_browser() -> None:
    """Open the default web browser to the running app after a short delay."""
    time.sleep(1.0)
    webbrowser.open(f"http://{HOST}:{PORT}")


if __name__ == "__main__":
    print(f"\nStarting {APP_NAME} v{APP_VERSION} web UI...")
    print(f"Open http://{HOST}:{PORT} in your browser if it doesn't open automatically.\n")

    threading.Thread(target=_open_browser, daemon=True).start()
    app.run(host=HOST, port=PORT, debug=False)
