#!/bin/bash
# Parallel build of the M3 ABC reference tables (process pools are blocked in the sandbox).
cd "$(dirname "$0")/.."
for k in 0 1 2 3 4 5 6 7 8; do .venv/bin/python -m beale.m3_abc worker $k & done
wait
.venv/bin/python -m beale.m3_abc merge
