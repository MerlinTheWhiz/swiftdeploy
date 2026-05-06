from flask import Flask, jsonify, request
from collections import defaultdict
import os
import time
import random

request_count = defaultdict(int)

LATENCY_BUCKETS = [0.1, 0.3, 0.5, 1, 2, 5]
latency_buckets = {b: 0 for b in LATENCY_BUCKETS}
latency_buckets["+Inf"] = 0

request_durations = []

CHAOS_MAP = {
    None: 0,
    "slow": 1,
    "error": 2
}

app = Flask(__name__)

MODE = os.getenv("MODE", "stable")
APP_VERSION = os.getenv("APP_VERSION", "1.0.0")
START_TIME = time.time()

chaos_mode = None
chaos_config = {}


def get_uptime():
    return int(time.time() - START_TIME)

@app.before_request
def start_timer():
    request.start_time = time.time()


@app.before_request
def apply_chaos():
    global chaos_mode, chaos_config

    if MODE != "canary":
        return

    if chaos_mode == "slow":
        duration = chaos_config.get("duration", 1)
        time.sleep(duration)

    elif chaos_mode == "error":
        rate = chaos_config.get("rate", 0.5)
        if random.random() < rate:
            return jsonify({"error": "Injected failure"}), 500
        


@app.after_request
def after_request_handler(response): # tracking metrics and adding headers
    global request_count, latency_buckets, request_durations

    # Add header for canary mode
    if MODE == "canary":
        response.headers["X-Mode"] = "canary"

    # Calculate latency
    duration = time.time() - request.start_time
    request_durations.append(duration)

    # Update histogram
    placed = False
    for b in LATENCY_BUCKETS:
        if duration <= b:
            latency_buckets[b] += 1
            placed = True
            break

    if not placed:
        latency_buckets["+Inf"] += 1

    # Count request
    key = (request.method, request.path, str(response.status_code))
    request_count[key] += 1

    return response


@app.route("/", methods=["GET"])
def home():
    return jsonify({
        "message": "Welcome to SwiftDeploy API",
        "mode": MODE,
        "version": APP_VERSION,
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    })


@app.route("/metrics", methods=["GET"])
def metrics():
    lines = []

    # Request count
    for (method, path, status), count in request_count.items():
        lines.append(
            f'http_requests_total{{method="{method}",path="{path}",status_code="{status}"}} {count}'
        )

    # Latency histogram
    cumulative = 0
    for b in LATENCY_BUCKETS:
        cumulative += latency_buckets[b]
        lines.append(
            f'http_request_duration_seconds_bucket{{le="{b}"}} {cumulative}'
        )

    # +Inf bucket
    cumulative += latency_buckets["+Inf"]
    lines.append(
        f'http_request_duration_seconds_bucket{{le="+Inf"}} {cumulative}'
    )

    # State metrics
    uptime = int(time.time() - START_TIME)
    lines.append(f"app_uptime_seconds {uptime}")
    lines.append(f"app_mode {1 if MODE == 'canary' else 0}")
    lines.append(f"chaos_active {CHAOS_MAP.get(chaos_mode, 0)}")

    return "\n".join(lines), 200, {"Content-Type": "text/plain"}


@app.route("/healthz", methods=["GET"])
def health():
    return jsonify({
        "status": "ok",
        "uptime": get_uptime()
    })


@app.route("/chaos", methods=["POST"])
def chaos():
    global chaos_mode, chaos_config

    if MODE != "canary":
        return jsonify({"error": "Chaos only available in canary mode"}), 403

    data = request.get_json()

    if not data or "mode" not in data:
        return jsonify({"error": "Invalid payload"}), 400

    mode = data["mode"]

    if mode == "slow":
        chaos_mode = "slow"
        chaos_config = {"duration": data.get("duration", 1)}

    elif mode == "error":
        chaos_mode = "error"
        chaos_config = {"rate": data.get("rate", 0.5)}

    elif mode == "recover":
        chaos_mode = None
        chaos_config = {}

    else:
        return jsonify({"error": "Unknown mode"}), 400

    return jsonify({"status": "chaos updated", "mode": chaos_mode})



if __name__ == "__main__":
    port = int(os.getenv("APP_PORT", 3000))
    app.run(host="0.0.0.0", port=port)