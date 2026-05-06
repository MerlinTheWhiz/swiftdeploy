package infra

default allow = false

allow if {
    input.cpu <= 2.0
    input.disk >= 10
}

reason := "Infrastructure checks passed" if {
    allow
}

reason := "CPU or Disk threshold violated" if {
    not allow
}