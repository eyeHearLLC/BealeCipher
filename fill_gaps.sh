#!/bin/zsh
# The full-Gutenberg key scan, one source after another. Each step skips ids already recorded in
# data/derived/gutenberg_scan/results.jsonl, so later steps only fill what earlier ones lacked
# (copies in order of text fidelity; see results/copy_fidelity_*.json):
#   1. manu/project_gutenberg (2023, 38k books)   local, no network
#   2. AdhyanshVerma/pg-en (2026 copy)             local, no network
#   3. sedthh/gutenberg_english (2023 copy)        local, no network (least faithful copy)
#   4. the xmission mirror, polite pace             only the English ids still missing
# Rerunning resumes. `touch data/derived/gutenberg_scan/STOP` stops the current step and the chain.
set -u
cd "${0:A:h}"
PY=.venv/bin/python
log() { print "$(date +%FT%T) fill_gaps: $*" >> data/derived/gutenberg_scan/run.log }
log "queued (pid $$): manu -> pgen -> sedthh -> mirror"
$PY -m beale.hf_scan scan --source manu --wait-lock || { log "stopped after manu (exit $?)"; exit 3 }
$PY -m beale.hf_scan scan --source pgen --wait-lock || { log "stopped after pgen (exit $?)"; exit 3 }
$PY -m beale.hf_scan scan --source sedthh --wait-lock || { log "stopped after sedthh (exit $?)"; exit 3 }
log "local copies done; fetching the remaining English ids from the mirror"
$PY -m beale.gutenberg_scan > data/derived/gutenberg_scan/stdout.log 2>&1
log "mirror step ended (exit $?)"
