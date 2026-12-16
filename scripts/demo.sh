#!/usr/bin/env bash
set -euo pipefail
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
export AUDINO_HOME="${AUDINO_DEMO_HOME:-artifacts/terminal-demo}"
run() {
    printf '\n$ audino %s\n' "$*"
    audino "$@"
}
run doctor
run data inspect --dataset demo
run demo
run models list
run benchmark compare --dataset demo
run recommend --listener demo --model user -k 3
run report
port="${AUDINO_DEMO_PORT:-18766}"
printf '\n$ audino serve --port %s\n' "$port"
audino serve --port "$port" &
pid=$!
trap 'kill "$pid" 2>/dev/null || true' EXIT
for _ in {1..50}; do
    kill -0 "$pid"
    if curl -fsS "http://127.0.0.1:$port/ready" 2>/dev/null; then
        printf '\n'
        if [[ "${1:-}" == "--keep" ]]; then wait "$pid"; fi
        exit 0
    fi
    sleep 0.2
done
exit 1
