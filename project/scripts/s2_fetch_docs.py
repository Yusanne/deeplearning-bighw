#!/usr/bin/env python
"""S2: download all PDFs listed in the MMLongBench-Doc documents folder.

Verify downloaded PDFs and any existing files against the frozen GitHub file list.

Usage: python -I s2_fetch_docs.py <doc_list.json> <documents_dir>
"""
import hashlib
import json
from pathlib import Path
import os
import sys
import time

import requests


def verify(data, entry):
    if not data.startswith(b"%PDF-") or len(data) != entry["size"]:
        return False
    header = f"blob {len(data)}".encode("ascii") + bytes(1)
    return hashlib.sha1(header + data, usedforsecurity=False).hexdigest() == entry["sha"]


def main(doclist_path, outdir):
    os.makedirs(outdir, exist_ok=True)
    listing = json.load(open(doclist_path, encoding="utf-8"))
    todo = [e for e in listing if e.get("type") == "file"]
    ok, skip, fail = [], [], []
    for i, entry in enumerate(todo, 1):
        name, url = entry["name"], entry.get("download_url")
        if Path(name).name != name:
            raise ValueError("Unsafe document name")
        dest = os.path.join(outdir, name)
        if os.path.exists(dest):
            if not verify(Path(dest).read_bytes(), entry):
                fail.append((name, "existing-file-checksum-mismatch"))
                continue
            skip.append(name)
            continue
        if not url:
            fail.append((name, "no-url"))
            continue
        for attempt in range(3):
            try:
                r = requests.get(url, timeout=300)
                if r.status_code == 200 and verify(r.content, entry):
                    temp = Path(dest + ".part")
                    temp.write_bytes(r.content)
                    temp.replace(dest)
                    ok.append(name)
                    print(f"[{i}/{len(todo)}] OK {name} {len(r.content)//1024}KB", flush=True)
                    break
                if attempt == 2:
                    fail.append((name, f"http{r.status_code}" if r.status_code != 200 else "checksum-mismatch"))
                else:
                    time.sleep(5 * (attempt + 1))
            except Exception as e:
                if attempt == 2:
                    fail.append((name, repr(e)[:80]))
                else:
                    time.sleep(5 * (attempt + 1))
    print(f"done ok={len(ok)} skip={len(skip)} fail={len(fail)}")
    if fail:
        print("FAILED:", json.dumps(fail, ensure_ascii=False))
        raise SystemExit(1)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
