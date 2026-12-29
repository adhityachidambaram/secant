#!/bin/bash
# all.sh <code> <prefix>: every test of Secant, 4 shards
. /root/work/venv/bin/activate; cd $1; export PYTHONPATH=/root/work/plug SHARDS=4
for i in 0 1 2 3; do (SHARD=$i python -m pytest -q -p shard -p no:cacheprovider > /tmp/$2.$i 2>&1) & done; wait
for i in 0 1 2 3; do grep -aE "^FAILED|^ERROR " /tmp/$2.$i | cut -c1-200; tail -1 /tmp/$2.$i; done
