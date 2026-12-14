#!/bin/bash
# S39: quota-revival loop for the expanded answer-quality generation.
# Polls free-tier models; whichever revives first resumes s6b until all rows done.
# API key comes from OPENAI_API_KEY env (never hard-coded here).
set -u
cd "$(dirname "$0")/.."
PY=/home/iah_public/Yusanne/深度学习/.venv/bin/python
MAN=results/raw/aq_expanded_200/aq_manifest_expanded.jsonl
OUT=results/raw/aq_expanded_200/aqx_answers_omni.jsonl
MODELS=${MODELS:-"kimi-k3.1-pro qwen3.8-omni-flash qwen-flash deepseek-v4-flash"}

todo() {
  "$PY" -I - "$MAN" "$OUT" <<'EOF'
import json, sys, os
man = {json.loads(l)["qid"] for l in open(sys.argv[1], encoding="utf-8")}
done = set()
if os.path.exists(sys.argv[2]):
    for l in open(sys.argv[2], encoding="utf-8"):
        try:
            d = json.loads(l)
            if not d.get("failed") and d.get("gen_answer"):
                done.add(d["qid"])
        except Exception:
            pass
print(len(man - done))
EOF
}

probe() {
  "$PY" -I - "$1" <<'EOF'
import sys, os, httpx
key = os.environ.get("OPENAI_API_KEY", "")
if not key:
    print("NOKEY"); sys.exit(0)
try:
    r = httpx.post(
        "https://dashscope.aliyuncs.com/compatible-mode/v1/chat/completions",
        headers={"Authorization": "Bearer " + key},
        json={"model": sys.argv[1],
              "messages": [{"role": "user", "content": "hi"}],
              "max_tokens": 1},
        timeout=30)
    print(r.status_code)
except Exception:
    print("ERR")
EOF
}

while true; do
  T=$(todo "$MAN" "$OUT")
  echo "$(date '+%F %T') todo=$T"
  [ "$T" -eq 0 ] && { echo "ALL_DONE"; break; }
  for M in $MODELS; do
    CODE=$(probe "$M")
    if [ "$CODE" = "200" ]; then
      echo "$(date '+%T') model=$M alive, resuming"
      OPENAI_MODEL="$M" "$PY" -I scripts/s6b_gen_answers_concurrent.py "$MAN" "$OUT" 4
      break
    fi
  done
  sleep 600
done
