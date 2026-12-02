#!/usr/bin/env bash
# Start a policy server on port 8011 (POLICY_PORT in gpu_env.sh), detached, with the GPU settings in gpu_env.sh, and
# return only when it answers a model call at normal speed.
#
#   stage1/start_server.sh LOG SCRIPT [ARGS...]
#     LOG     log file (the server's PID goes to LOG.pid)
#     SCRIPT  run with `uv run` inside ~/openpi; --port is appended. Examples:
#               stage1/start_server.sh stage1/runs/repro/server.log scripts/serve_policy.py --env LIBERO
#               stage1/start_server.sh stage1/runs/queue/server.log ~/vla_final/stage1/serve_policy.py
#
# Steps: refuse if the port is taken; wait (up to GPU_WAIT_S, default 600 s) until the card's used memory is at most
# GPU_MAX_USED_BEFORE_SERVER_MIB, so the server and two clients fit without spilling; start the server with setsid
# nohup; wait (up to 600 s) for /healthz; send 1 warm-up call (JAX compiles on the first call, ~18-21 s here) and 10
# timed calls with a blank observation; fail if their mean is above GUARD_MAX_CALL_S.
# Exit codes: 0 ready, 1 server died or never got ready, 2 GPU busy before start, 3 port taken, 4 calls too slow
# (the server is left running for inspection). Stop a server it started with: kill -INT -- -$(cat LOG.pid)
# (LOG.pid is the process group of uv and its python child).
set -u
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=gpu_env.sh
source "$HERE/gpu_env.sh"

if [ $# -lt 2 ]; then
  sed -n '2,20p' "$0"; exit 64
fi
LOG="$(realpath -m "$1")"; shift
PORT="${POLICY_PORT:-8011}"
mkdir -p "$(dirname "$LOG")"
say() { echo "$(date '+%F %T') start_server: $*" | tee -a "$LOG.events" >&2; }

if ss -ltn 2>/dev/null | awk '{print $4}' | grep -qE "[:.]$PORT\$"; then
  say "port $PORT is already in use; not starting"; exit 3
fi

used() { nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits | head -1 | tr -d ' '; }
deadline=$(( $(date +%s) + ${GPU_WAIT_S:-600} ))
while :; do
  u=$(used)
  if [ -z "${GPU_MAX_USED_BEFORE_SERVER_MIB:-}" ] || [ "$u" -le "$GPU_MAX_USED_BEFORE_SERVER_MIB" ]; then break; fi
  if [ "$(date +%s)" -ge "$deadline" ]; then
    say "GPU already uses $u MiB (limit $GPU_MAX_USED_BEFORE_SERVER_MIB before our server); not starting"; exit 2
  fi
  say "GPU uses $u MiB before start (limit $GPU_MAX_USED_BEFORE_SERVER_MIB); waiting"
  sleep 30
done
say "GPU used before start: $u MiB; XLA_PYTHON_CLIENT_MEM_FRACTION=$XLA_PYTHON_CLIENT_MEM_FRACTION"

cd "$HOME/openpi" || exit 1
setsid nohup uv run "$@" --port "$PORT" >> "$LOG" 2>&1 < /dev/null &
SPID=$!
echo "$SPID" > "$LOG.pid"
say "started PID $SPID: uv run $* --port $PORT (log $LOG)"

deadline=$(( $(date +%s) + 600 ))
until curl -s -m 3 -o /dev/null "http://127.0.0.1:$PORT/healthz"; do
  if ! kill -0 "$SPID" 2>/dev/null; then say "server exited before it was ready; see $LOG"; exit 1; fi
  if [ "$(date +%s)" -ge "$deadline" ]; then say "server not ready after 600 s; see $LOG"; exit 1; fi
  sleep 3
done

# Warm-up and timing, from the LIBERO client venv (it has openpi_client). Blank images, zero state.
OUT=$("$HOME/openpi/examples/libero/.venv/bin/python" -I - "$PORT" <<'EOF' 2>/dev/null
import sys, time
import numpy as np
from openpi_client import websocket_client_policy as wcp
c = wcp.WebsocketClientPolicy("127.0.0.1", int(sys.argv[1]))
obs = {"observation/image": np.zeros((224, 224, 3), np.uint8), "observation/wrist_image": np.zeros((224, 224, 3), np.uint8),
       "observation/state": np.zeros(8), "prompt": "warm up"}
t = time.time(); c.infer(obs); first = time.time() - t
ts = []
for _ in range(10):
    t = time.time(); c.infer(obs); ts.append(time.time() - t)
print(f"{first:.2f} {np.mean(ts):.4f} {np.max(ts):.4f}")
EOF
)
if [ -z "$OUT" ]; then say "warm-up call failed; see $LOG"; exit 1; fi
read -r first mean max <<< "$OUT"
used_now=$(used)
if awk -v m="$mean" -v lim="$GUARD_MAX_CALL_S" 'BEGIN{exit !(m > lim)}'; then
  say "SLOW: 10 calls mean ${mean} s (max ${max} s) > ${GUARD_MAX_CALL_S} s; GPU used $used_now MiB; server left running (PID $SPID)"
  exit 4
fi
say "ready: PID $SPID, first call ${first} s, then 10 calls mean ${mean} s (max ${max} s), GPU used $used_now MiB"
