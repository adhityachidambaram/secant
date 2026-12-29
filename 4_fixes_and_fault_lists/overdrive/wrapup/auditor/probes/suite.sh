#!/bin/bash
# usage: suite.sh <tree> <label> <workers>
T=$1; L=$2; N=$3; cd $T
ls tests/test_*.py | xargs -P $N -I{} sh -c 'f=$(basename {} .py); s=$(date +%s); /root/w/venv/bin/python -m pytest -q --durations=3 -p no:cacheprovider {} > /root/w/logs/'$L'_$f.log 2>&1; echo "$? $(( $(date +%s)-s ))s $f $(grep -E "passed|failed|error" /root/w/logs/'$L'_$f.log | tail -1)" >> /root/w/logs/'$L'_summary.txt'
echo done >> /root/w/logs/${L}_summary.txt
