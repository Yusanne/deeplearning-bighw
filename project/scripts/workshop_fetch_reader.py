#!/usr/bin/env python3
"""Fetch a public, revision-pinned reader. Verify large files before running."""
import argparse
import hashlib
import json
from pathlib import Path


def file_digest(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as f:
        for block in iter(lambda: f.read(2**20), b""):
            digest.update(block)
    return digest.hexdigest()


def main():
    from huggingface_hub import HfApi, snapshot_download
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("spec", type=Path)
    parser.add_argument("model_dir", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    cfg = json.loads(args.spec.read_text(encoding="utf-8"))["answer"]
    model_id, revision = cfg["reader"], cfg["revision"]
    meta = HfApi().model_info(model_id, revision=revision, files_metadata=True)
    if meta.sha != revision:
        raise ValueError("Wrong model revision")
    # Only fetch the Transformers shards. Some repositories also host a second
    # consolidated copy for a different runtime, which would duplicate the weights.
    files = [e.rfilename for e in meta.siblings
             if e.rfilename.endswith((".safetensors", ".json", ".txt", ".model"))
             and e.rfilename != "consolidated.safetensors"]
    snapshot_download(model_id, revision=revision, local_dir=args.model_dir, max_workers=4,
                      allow_patterns=files)
    hashes = {}
    for entry in meta.siblings:
        if entry.rfilename not in files:
            continue
        path = args.model_dir / entry.rfilename
        if path.parent != args.model_dir:
            raise ValueError("Unexpected subdirectory in the reader snapshot")
        digest = file_digest(path)
        if entry.lfs and digest != entry.lfs.sha256:
            raise ValueError(f"Checksum mismatch: {entry.rfilename}")
        hashes[entry.rfilename] = digest
        print(entry.rfilename, path.stat().st_size, flush=True)
    args.out.write_text(json.dumps({"repo": model_id, "revision": revision, "files": hashes},
                                  sort_keys=True, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
