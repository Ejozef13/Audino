#!/usr/bin/env bash
set -euo pipefail
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
export AUDINO_HOME="${AUDINO_HOME:-artifacts/research}"
for profile in music ratings wide; do
    audino data download --dataset "$profile"
    audino benchmark compare --dataset "$profile" --seed 42
done
audino train --dataset music --model all
audino benchmark hardware --seed 42
for model in user bpr; do
    audino benchmark latency --dataset music --model "$model" --requests 200
done
audino report
