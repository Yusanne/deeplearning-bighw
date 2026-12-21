#!/usr/bin/env python3
"""Recover reader text for scan-only MMLongBench-Doc evaluation PDFs, outside data/pages."""
import argparse
from concurrent.futures import ProcessPoolExecutor
import os
from pathlib import Path
import subprocess
import sys

import pymupdf

sys.path.insert(0, str(Path(__file__).resolve().parent))
import lib_cf as L
from workshop_common import RESULTS, WORK, content_id, load, save, sha256

CFG = Path("configs/ocr_sensitivity.json")
OUT = WORK / "ocr_pages"


def ocr_document(task):
    doc_id, cfg, version = task
    path = Path("data/documents") / doc_id
    dest = OUT / f"{doc_id}.json"
    pdf_hash = sha256(path)
    cache = WORK / "ocr_cache" / content_id(pdf_hash, cfg, version)
    with pymupdf.open(path) as doc:
        pages = {}
        for page in doc:
            saved = cache / f"{page.number}.json"
            if not saved.is_file():
                scale = cfg["long_edge_pixels"] / max(page.rect.width, page.rect.height)
                pix = page.get_pixmap(matrix=pymupdf.Matrix(scale, scale),
                                      colorspace=pymupdf.csGRAY, alpha=False)
                run = subprocess.run(["tesseract", "stdin", "stdout", "-l", cfg["language"],
                                      "--psm", str(cfg["page_segmentation_mode"])],
                                     input=pix.tobytes("png"), capture_output=True, timeout=180,
                                     check=True, env=dict(os.environ, OMP_THREAD_LIMIT="1"))
                save(saved, run.stdout.decode("utf-8"))
            pages[page.number] = load(saved)
    if len(pages) != len(L.load_pages("data/pages", doc_id)):
        raise ValueError(f"Page count changed in {doc_id}")
    save(dest, pages, compact=True)
    result = dict(doc=doc_id, pdf_sha256=pdf_hash, ocr_sha256=sha256(dest),
                  pages=len(pages), indexed=len(L.corpus_pages(pages, cfg["corpus_min_chars"])))
    print(doc_id, result["indexed"], "/", len(pages), flush=True)
    return result


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--workers", type=int, default=2)
    args = ap.parse_args()
    cfg = load(CFG)
    version = {"tesseract": subprocess.check_output(["tesseract", "--version"], text=True).splitlines()[0],
               "pymupdf": pymupdf.version[0], "mupdf": pymupdf.version[1]}
    tessdata = Path(os.environ["TESSDATA_PREFIX"]) / (cfg["language"] + ".traineddata")
    if version["tesseract"] != "tesseract " + cfg["tesseract"] or sha256(tessdata) != cfg["traineddata_sha256"]:
        raise ValueError("Unexpected OCR engine or language file, check configs/ocr_sensitivity.json")
    data = load(cfg["split"])
    selected, counts = set(), {}
    for split in ("dev", "test"):
        counts[split] = 0
        for row in data[split]:
            doc = row["doc_id"]
            pages = L.load_pages("data/pages", doc)
            if not pages:
                raise FileNotFoundError(f"Extract native pages first: {doc}")
            if not L.corpus_pages(pages, cfg["corpus_min_chars"]):
                selected.add(doc)
                counts[split] += 1
    if counts != cfg["expected_missing"]:
        raise ValueError(f"Scan subset changed: {counts}")
    tasks = [(d, cfg, version) for d in sorted(selected)]
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        rows = list(pool.map(ocr_document, tasks))
    save(RESULTS / "retrieval/ocr_provenance.json",
         dict(software=version, protocol_sha256=sha256(CFG), questions=counts, documents=rows))


if __name__ == "__main__":
    main()
