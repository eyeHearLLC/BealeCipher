#!/bin/zsh
# M8.86: after the sizing run ends, write the manifest; fetch only if the exact total lies in the approved
# interval (m886_fetch.py refuses otherwise; m886_manifest.py write leaves FETCH_SKIPPED); then everything
# before the freeze. Each step is resumable; rerun after a restart.
set -u
cd "$(dirname "$0")/.."
until grep -q "SIZE DONE" data/raw/ia_t2.run.log; do sleep 30; done
.venv/bin/python -I beale/m886_manifest.py write > data/raw/ia_t2_write.out 2>&1 || { echo "write: metadata missing"; exit 2; }
[[ -f data/derived/ia_t2/FETCH_SKIPPED ]] && { echo "fetch skipped: total outside the approved interval"; exit 0; }
.venv/bin/python -I beale/m886_fetch.py > data/raw/ia_t2_fetch.out 2>&1
echo "fetch exit $?"
[[ -f data/derived/ia_t2/FETCH_COMPLETE ]] || { echo "no FETCH_COMPLETE"; exit 3; }
./beale/m886_prefreeze.sh
echo "chain finished"
