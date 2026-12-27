#!/bin/zsh
# Run the approved Hugging Face fetches one after another (one file at a time on the host).
# Smallest first, so the 1815-1825 newspapers can be scanned while the rest arrives.
#   beale/bulk_sources_run.sh        # resumable: rerun the same command
# Progress: data/raw/bulk_sources.run.log and each source's data/raw/<name>.download.log.
set -u
cd "${0:A:h}/.."
RUN=data/raw/bulk_sources.run.log
for job in "american_stories A" "loc_pd_books" "bl_books" "american_stories B"; do
  print "$(date -u +%FT%TZ) begin $job" >> $RUN
  beale/bulk_sources_fetch.sh ${=job}
  print "$(date -u +%FT%TZ) end $job (exit $?)" >> $RUN
done
print "$(date -u +%FT%TZ) all Hugging Face fetches finished" >> $RUN
