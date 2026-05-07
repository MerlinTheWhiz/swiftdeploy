package infra

thresholds := data.config.infra

disk_violations := [msg |
    input.host.disk_free_gb < thresholds.min_disk_free_gb
    msg := sprintf("Disk free is %vGB, below the required %vGB.", [input.host.disk_free_gb, thresholds.min_disk_free_gb])
]

cpu_violations := [msg |
    input.host.cpu_load_1m > thresholds.max_cpu_load_1m
    msg := sprintf("CPU load is %v, above the allowed %v.", [input.host.cpu_load_1m, thresholds.max_cpu_load_1m])
]

violations := array.concat(disk_violations, cpu_violations)

allow := count(violations) == 0

summary := "Infrastructure policy passed." if allow
summary := "Infrastructure policy blocked deployment." if not allow

reasons := ["Disk free and CPU load are within policy thresholds."] if allow
reasons := violations if not allow

decision := {
    "allow": allow,
    "domain": "infra",
    "summary": summary,
    "reasons": reasons,
    "violations": violations,
    "observed": {
        "cpu_load_1m": input.host.cpu_load_1m,
        "disk_free_gb": input.host.disk_free_gb,
        "mem_available_gb": input.host.mem_available_gb,
    },
    "context": input.context,
}
