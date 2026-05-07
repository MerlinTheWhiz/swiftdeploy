package canary

thresholds := data.config.canary

error_violations := [msg |
    input.metrics.error_rate_pct > thresholds.max_error_rate_pct
    msg := sprintf("Error rate is %v%%, above the allowed %v%%.", [input.metrics.error_rate_pct, thresholds.max_error_rate_pct])
]

latency_violations := [msg |
    input.metrics.p99_latency_ms > thresholds.max_p99_latency_ms
    msg := sprintf("P99 latency is %vms, above the allowed %vms.", [input.metrics.p99_latency_ms, thresholds.max_p99_latency_ms])
]

violations := array.concat(error_violations, latency_violations)

allow := count(violations) == 0

summary := "Canary safety policy passed." if allow
summary := "Canary safety policy blocked promotion." if not allow

reasons := ["Error rate and P99 latency are within policy thresholds."] if allow
reasons := violations if not allow

decision := {
    "allow": allow,
    "domain": "canary",
    "summary": summary,
    "reasons": reasons,
    "violations": violations,
    "observed": {
        "window_seconds": input.metrics.window_seconds,
        "total_requests": input.metrics.total_requests,
        "error_rate_pct": input.metrics.error_rate_pct,
        "p99_latency_ms": input.metrics.p99_latency_ms,
    },
    "context": input.context,
}
