#!/bin/zsh
# M8.9: wait for the curve phase (168 solves) to finish, then run beale/keyless_b3_finish.sh.
cd "$(dirname "$0")/.." || exit 1
D=data/derived/keyless_b3
until [ $(cat $D/runs/curve.w*.jsonl 2>/dev/null | wc -l) -ge 168 ]; do sleep 60; [ -e $D/STOP ] && exit 3; done
sleep 30
./beale/keyless_b3_finish.sh >> $D/logs/finish.log 2>&1
