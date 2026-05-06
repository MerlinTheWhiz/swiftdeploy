package canary

default allow := false

allow if {
    input.error_rate <= 1.0
    input.p99_latency <= 500
}

reason := "Canary checks passed" if {
    allow
}

reason := "High error rate or latency detected" if {
    not allow
}