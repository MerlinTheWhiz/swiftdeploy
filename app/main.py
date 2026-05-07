from collections import defaultdict
import os
import random
import time

from flask import Flask, jsonify, request

app = Flask(__name__)

MODE = os.getenv("MODE", "stable")
APP_VERSION = os.getenv("APP_VERSION", "1.0.0")
START_TIME = time.time()

REQUEST_COUNT = defaultdict(int)
LATENCY_BUCKETS = [0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 10.0]
LATENCY_BUCKET_COUNTS = {bucket: 0 for bucket in LATENCY_BUCKETS}
LATENCY_BUCKET_COUNTS["+Inf"] = 0
LATENCY_SUM_SECONDS = 0.0
LATENCY_COUNT = 0

CHAOS_MAP = {
    None: 0,
    "slow": 1,
    "error": 2,
}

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
        return None

    if chaos_mode == "slow":
        time.sleep(chaos_config.get("duration", 1))
        return None

    if chaos_mode == "error":
        rate = chaos_config.get("rate", 0.5)
        if random.random() < rate:
            return jsonify({"error": "Injected failure"}), 500

    return None


@app.after_request
def after_request_handler(response):
    global LATENCY_SUM_SECONDS, LATENCY_COUNT

    if MODE == "canary":
        response.headers["X-Mode"] = "canary"

    duration = time.time() - request.start_time
    LATENCY_SUM_SECONDS += duration
    LATENCY_COUNT += 1

    placed = False
    for bucket in LATENCY_BUCKETS:
        if duration <= bucket:
            LATENCY_BUCKET_COUNTS[bucket] += 1
            placed = True
            break

    if not placed:
        LATENCY_BUCKET_COUNTS["+Inf"] += 1

    key = (request.method, request.path, str(response.status_code))
    REQUEST_COUNT[key] += 1
    return response


@app.route("/", methods=["GET"])
def home():
    return jsonify(
        {
            "message": "Welcome to SwiftDeploy API",
            "mode": MODE,
            "version": APP_VERSION,
            "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        }
    )


@app.route("/metrics", methods=["GET"])
def metrics():
    lines = [
        "# HELP http_requests_total Total HTTP requests served.",
        "# TYPE http_requests_total counter",
    ]

    for (method, path, status), count in sorted(REQUEST_COUNT.items()):
        lines.append(
            f'http_requests_total{{method="{method}",path="{path}",status_code="{status}"}} {count}'
        )

    lines.extend(
        [
            "# HELP http_request_duration_seconds HTTP request latency histogram.",
            "# TYPE http_request_duration_seconds histogram",
        ]
    )

    cumulative = 0
    for bucket in LATENCY_BUCKETS:
        cumulative += LATENCY_BUCKET_COUNTS[bucket]
        lines.append(
            f'http_request_duration_seconds_bucket{{le="{bucket}"}} {cumulative}'
        )

    cumulative += LATENCY_BUCKET_COUNTS["+Inf"]
    lines.append(f'http_request_duration_seconds_bucket{{le="+Inf"}} {cumulative}')
    lines.append(f"http_request_duration_seconds_count {LATENCY_COUNT}")
    lines.append(f"http_request_duration_seconds_sum {LATENCY_SUM_SECONDS}")

    lines.extend(
        [
            "# HELP app_uptime_seconds Application uptime in seconds.",
            "# TYPE app_uptime_seconds gauge",
            f"app_uptime_seconds {get_uptime()}",
            "# HELP app_mode Application mode where 0=stable and 1=canary.",
            "# TYPE app_mode gauge",
            f"app_mode {1 if MODE == 'canary' else 0}",
            "# HELP chaos_active Chaos mode where 0=none, 1=slow, 2=error.",
            "# TYPE chaos_active gauge",
            f"chaos_active {CHAOS_MAP.get(chaos_mode, 0)}",
        ]
    )

    return "\n".join(lines) + "\n", 200, {"Content-Type": "text/plain; version=0.0.4"}


@app.route("/healthz", methods=["GET"])
def health():
    return jsonify({"status": "ok", "uptime": get_uptime()})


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
