# SwiftDeploy; Declarative DevOps Deployment CLI

SwiftDeploy is a lightweight DevOps automation tool that builds, deploys, and manages a full containerized stack from a single declarative configuration file (`manifest.yaml`).

Instead of manually writing infrastructure configs, SwiftDeploy generates everything (Docker Compose + Nginx) and manages the full lifecycle; from validation to deployment, promotion, and teardown.

---

# Features

* Declarative deployment using `manifest.yaml`
* Automatic generation of:

  * `docker-compose.yml`
  * `nginx.conf`
* One-command deployment
* Pre-flight validation checks
* Canary ↔ Stable promotion system
* Chaos engineering support (canary mode)
* Full teardown and cleanup support
* Secure containers (non-root, minimal image)

---

# Architecture Overview

```
manifest.yaml
      ↓
swiftdeploy CLI
      ↓
-----------------------
| docker-compose.yml  |
| nginx.conf          |
-----------------------
      ↓
Docker Engine
      ↓
App Container + Nginx
      ↓
HTTP Requests via Reverse Proxy
```

---

# Project Structure

```
.
├── manifest.yaml
├── swiftdeploy
├── Dockerfile
├── README.md
├── app/
│   ├── main.py
│   └── requirements.txt
└── templates/
    ├── docker-compose.template.yml
    └── nginx.template.conf
```

---

# Manifest Configuration

The `manifest.yaml` file is the **single source of truth**.

### Example:

```yaml
services:
  image: swift-deploy-1-node:latest
  port: 3000

nginx:
  image: nginx:latest
  port: 8080

network:
  name: swiftdeploy-net
  driver_type: bridge

mode: stable
```

---

# Setup Instructions

## 1. Clone Repository

```bash
git clone <your-repo-url>
cd swiftdeploy
```

---

## 2. Install Dependencies

```bash
pip install pyyaml flask
```

---

## 3. Build Docker Image

```bash
docker build -t swift-deploy-1-node:latest .
```

---

## 4. Make CLI Executable

```bash
chmod +x swiftdeploy
```

---

# CLI Usage

---

## 1. Initialize Configs

Generate `docker-compose.yml` and `nginx.conf`:

```bash
./swiftdeploy init
```

---

## 2. Validate Setup

Runs pre-flight checks:

```bash
./swiftdeploy validate
```

### Checks include:

* Valid `manifest.yaml`
* Required fields present
* Docker image exists
* Port availability
* Nginx config validity

---

## 3. Deploy Stack

```bash
./swiftdeploy deploy
```

This will:

* Generate configs
* Start containers
* Wait for health check (`/healthz`)
* Timeout after 60 seconds if unhealthy

---

## 4. Promote Deployment Mode

### Switch to canary:

```bash
./swiftdeploy promote canary
```

### Switch back to stable:

```bash
./swiftdeploy promote stable
```

### What happens:

* Updates `manifest.yaml`
* Regenerates configs
* Restarts only the app container
* Verifies health

---

## 5. Teardown Stack

```bash
./swiftdeploy teardown
```

Remove everything including volumes:

```bash
./swiftdeploy teardown --clean
```

---

# API Endpoints

Base URL:

```
http://localhost:8080
```

---

## GET /

Returns:

```json
{
  "message": "Welcome to SwiftDeploy API",
  "mode": "stable",
  "version": "1.0.0",
  "timestamp": "..."
}
```

---

## GET /healthz

```json
{
  "status": "ok",
  "uptime": 120
}
```

---

## POST /chaos (canary only)

### Slow response:

```json
{ "mode": "slow", "duration": 5 }
```

### Random failures:

```json
{ "mode": "error", "rate": 0.5 }
```

### Recover:

```json
{ "mode": "recover" }
```

---

# Canary Mode Behavior

When in canary mode:

* Adds header:

```
X-Mode: canary
```

* Enables `/chaos` endpoint

---

# Security & Best Practices

* Containers run as non-root user
* Lightweight base image (`python:3.11-slim`)
* Environment variables used for configuration
* Health checks implemented
* Reverse proxy via Nginx (no direct app exposure)

---

# Nginx Features

* Reverse proxy to app container
* Custom access log format:

```
$time_iso8601 | $status | ${request_time}s | $upstream_addr | $request
```

* JSON error responses (502/503/504)
* Adds `X-Deployed-By: swiftdeploy` header

---

# Summary

SwiftDeploy demonstrates:

* Declarative infrastructure design
* Automated configuration generation
* Container orchestration
* Canary deployment strategy
* Chaos engineering principles
* Full lifecycle management

---

# Author

Michael Nathan
