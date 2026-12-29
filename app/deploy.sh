#!/bin/bash
# Send the code to both machines and restart Dad's desktop.
set -euo pipefail
cd "$(dirname "$0")"
fly sprites exec -o personal -s desk --no-port-forward -- bash -c 'cat app/history.jsonl 2>/dev/null || true' > history.jsonl     # the notebook so far, for the replay
PYTHONDONTWRITEBYTECODE=1 python3 build_replay.py
put() { local m=$1; shift; COPYFILE_DISABLE=1 tar --no-xattrs -cf - "$@" | fly sprites exec -o personal -s "$m" --no-port-forward --stdin -- bash -c 'mkdir -p ~/app && tar -xf - -C ~/app'; }
put desk line.py sprites.py dad_side.py repair.py round_test.py sorter.py sort_test.py notebook.py box.py trail.py make_voices.py voice.py memory.py practice.json check_letters.json desk.py desk.html visit_test.py audio/vm?.mp3 audio/fixed.mp3 audio/said-*.mp3 replay &  a=$!
put dads-computer line.py desktop.py desktop.html art.py & b=$!
wait $a; wait $b
fly sprites exec -o personal -s dads-computer --no-port-forward --timeout 30s -- bash -lc 'PY=$(python3 -c "import sys,os;print(os.path.realpath(sys.executable))")
sprite-env services list | grep -q app/desktop.py || sprite-env services create http --cmd $PY --args /home/sprite/app/desktop.py --http-port 8080 >/dev/null
sprite-env services restart http >/dev/null && sleep 1.5 && curl -sf -m 5 localhost:8080/state | wc -c'
fly sprites exec -o personal -s desk --no-port-forward --timeout 60s -- bash -lc 'PY=$(python3 -c "import sys,os;print(os.path.realpath(sys.executable))")
sprite-env services list | grep -q app/desk.py || sprite-env services create http --cmd $PY --args /home/sprite/app/desk.py --http-port 8080 >/dev/null; T=$(date +%s); sprite-env services restart http >/dev/null
for i in $(seq 40); do B=$(sprite-env services logs http --lines 5 | grep -oE "ready good-[0-9]+" | tail -1 | grep -oE "[0-9]+"); [ "${B:-0}" -ge "$T" ] && echo "front desk ready" && exit 0; sleep 1; done; echo "FRONT DESK NOT READY"; sprite-env services logs http --lines 8; exit 1'
