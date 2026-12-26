#!/bin/bash
# Send the code to both machines and restart Dad's desktop.
set -euo pipefail
cd "$(dirname "$0")"
put() { local m=$1; shift; COPYFILE_DISABLE=1 tar --no-xattrs -cf - "$@" | fly sprites exec -o personal -s "$m" --no-port-forward --stdin -- bash -c 'mkdir -p ~/app && tar -xf - -C ~/app'; }
put desk line.py sprites.py dad_side.py repair.py round_test.py sorter.py sort_test.py desk.py desk.html visit_test.py audio/vm?.mp3 audio/fixed.mp3 &  a=$!
put dads-computer line.py desktop.py desktop.html art.py & b=$!
wait $a; wait $b
fly sprites exec -o personal -s dads-computer --no-port-forward --timeout 30s -- bash -lc 'python3 ~/app/desktop.py seed && sprite-env services restart http >/dev/null && sleep 1.5 && curl -sf -m 5 localhost:8080/state | wc -c'
fly sprites exec -o personal -s desk --no-port-forward --timeout 60s -- bash -lc 'PY=$(python3 -c "import sys,os;print(os.path.realpath(sys.executable))")
sprite-env services create http --cmd $PY --args /home/sprite/app/desk.py --http-port 8080 >/dev/null; sprite-env services restart http >/dev/null
for i in $(seq 40); do sprite-env services logs http --lines 3 | grep -q "ready good" && break; sleep 1; done; sprite-env services logs http --lines 4 | grep -oE "\"data\":\"[^\"]*" | tail -4'
