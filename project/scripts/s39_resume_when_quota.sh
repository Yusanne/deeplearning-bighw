#!/usr/bin/env bash
# Historical API entry point. One explicit model per output stream, no polling.
# Use workshop_reader_inputs.py and workshop_generate.py for the workshop cohorts.
set -euo pipefail
cd "$(dirname "$0")/.."
: "${OPENAI_API_KEY:?Set OPENAI_API_KEY for this optional historical API command}"
: "${OPENAI_BASE_URL:?Set the intended API base for the selected model}"
: "${OPENAI_MODEL:?Specify one model. Its outputs must stay in a separate stream.}"
if [[ ! $OPENAI_MODEL =~ ^[A-Za-z0-9][A-Za-z0-9._-]*$ ]]; then
    echo 'Use a model ID without path separators.' >&2
    exit 2
fi
mkdir -p work/legacy
exec "${PYTHON:-python3}" -I scripts/s6b_gen_answers_concurrent.py \
    results/raw/aq_expanded_200/aq_manifest_expanded.jsonl \
    "work/legacy/answers_${OPENAI_MODEL}.jsonl" "${WORKERS:-4}"
