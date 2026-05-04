from flask import Flask, jsonify, request
import os
import time
import random

app = Flask(__name__)

# Environment variables
MODE = os.getenv("MODE", "stable")
APP_VERSION = os.getenv("APP_VERSION", "1.0.0")
START_TIME = time.time()

# Chaos state
chaos_mode = None
chaos_config = {}


# Helper: uptime
def get_uptime():
    return int(time.time() - START_TIME)


# Middleware: add headers in canary mode
@app.after_request
def add_headers(response):
    if MODE == "canary":
        response.headers["X-Mode"] = "canary"
    return response


# Route: Home
@app.route("/", methods=["GET"])
def home():
    return jsonify({
        "message": "Welcome to SwiftDeploy API",
        "mode": MODE,
        "version": APP_VERSION,
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    })


# Route: Health check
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


if __name__ == "__main__":
    port = int(os.getenv("APP_PORT", 3000))
    app.run(host="0.0.0.0", port=port)