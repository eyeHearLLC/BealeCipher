#!/bin/zsh
# M8.86 real pass after the freeze commit: exact pipeline, matcher, A2 on crossings and on the
# sensitivity read's candidates, report. Resumable: rerun after a restart.
set -u
cd "$(dirname "$0")/.."
./beale/m886_run.sh xscan
./beale/m886_run.sh mscan
.venv/bin/python -I beale/m886_ia_t2.py a2 >> data/derived/ia_t2/a2.out 2>&1
.venv/bin/python -I beale/m886_ia_t2.py a2sens >> data/derived/ia_t2/a2.out 2>&1
.venv/bin/python -I beale/m886_ia_t2.py report > /dev/null 2>> data/derived/ia_t2/a2.out
echo "real pass finished"
