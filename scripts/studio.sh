#!/usr/bin/env bash
# Start or stop the local server (API + built web UI) on 127.0.0.1.
# Usage: scripts/studio.sh start|stop|status   (PORT defaults to 8766)
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
PORT="${PORT:-8766}"
TOOLS="${SITE_TOOLS:-${EVP_TOOLS:-$HOME/.cache/explainer-video}}"
PY="${SITE_PYTHON:-${EVP_PYTHON:-$TOOLS/venv/bin/python}}"
DATA="${SITE_DATA:-$ROOT/data}"
PIDFILE="$DATA/server.pid"
mkdir -p "$DATA"

running() { [ -f "$PIDFILE" ] && kill -0 "$(cat "$PIDFILE")" 2>/dev/null; }

case "${1:-status}" in
  start)
    if running; then echo "already running (pid $(cat "$PIDFILE")) on http://127.0.0.1:$PORT"; exit 0; fi
    if [ ! -d "$ROOT/web/dist" ] && [ -f "$ROOT/web/package.json" ]; then
      (cd "$ROOT/web" && npm install --no-audit --no-fund && npm run build)
    fi
    cd "$ROOT/server"
    # setsid: own session, so the server survives the shell (or agent session) that started it.
    setsid nohup "$PY" -m uvicorn app.main:app --host 127.0.0.1 --port "$PORT" \
      >> "$DATA/server.log" 2>&1 < /dev/null &
    echo $! > "$PIDFILE"
    for _ in $(seq 1 20); do
      curl -fs -m 2 "http://127.0.0.1:$PORT/api/health" >/dev/null 2>&1 && break
      sleep 0.5
    done
    echo "started (pid $(cat "$PIDFILE")) on http://127.0.0.1:$PORT (log $DATA/server.log)"
    ;;
  stop)
    if running; then
      PID="$(cat "$PIDFILE")"
      kill "$PID"
      # wait for the old server to exit: until then it may still take a request and start a
      # job thread that dies with it (a stop + start right after each other lost a job)
      for _ in $(seq 1 40); do kill -0 "$PID" 2>/dev/null || break; sleep 0.25; done
      if kill -0 "$PID" 2>/dev/null; then echo "pid $PID did not exit in 10 s" >&2; exit 1; fi
      echo "stopped pid $PID"
    else echo "not running"; fi
    rm -f "$PIDFILE"
    ;;
  status)
    if running; then echo "running (pid $(cat "$PIDFILE")) on http://127.0.0.1:$PORT"; else echo "not running"; fi
    ;;
  *) echo "usage: $0 start|stop|status"; exit 2 ;;
esac
