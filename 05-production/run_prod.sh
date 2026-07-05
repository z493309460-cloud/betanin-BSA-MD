#!/bin/bash
# run_prod.sh - production MD launcher, designed to be started by Windows Task
# Scheduler (schtasks) so it survives SSH channel close. See ../05-production/README.md
#
# Key flags:
#   -cpi md.cpt   continue from checkpoint if present (safe to re-run after a crash)
#   -cpo md.cpt   write checkpoint
#   -cpt 15       checkpoint every 15 minutes
#   -maxh 24      hard wall-clock cap (hours), writes a clean checkpoint then stops
source /root/miniconda3/etc/profile.d/conda.sh && conda activate gmx
cd /root/md/BSA_betanin/run
gmx mdrun -deffnm md -nb gpu -pme gpu -bonded gpu \
    -cpi md.cpt -cpo md.cpt -cpt 15 -maxh 24 > md_run.log 2>&1
echo "EXIT=$? $(date)" >> md_run.log
