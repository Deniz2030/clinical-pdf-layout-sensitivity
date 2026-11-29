"""Routed pipeline with RapidOCR 3 (PP-OCRv6) instead of Tesseract on image-only pages (simulated scans L8, L9).

    python routed_rapidocr3.py <docs_folder> <out.json> [--deskew]

<docs_folder> holds the report PDFs and their reference JSON files together. The rendering resolution (200 or 300 dpi) and
the use of line removal are selected on recordings 01-02 (value accuracy), then applied unchanged to recordings 03-10.
Recognised boxes are grouped into lines by their vertical centres and ordered left to right, and the text is scored with
the same functions as every other method (scoring_layouts.readings / summary_cells / text_metrics).
"""
import sys, os, json, glob, time, statistics as st
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from pdf2image import convert_from_path
import scoring_layouts as E
import cv2
from PIL import Image
from rapidocr import RapidOCR


def delines(img, dpi):
    """Same line removal as bench_layouts.delines: long horizontal and vertical runs are painted white."""
    a = np.asarray(img.convert("L"))
    bw = cv2.adaptiveThreshold(a, 255, cv2.ADAPTIVE_THRESH_MEAN_C, cv2.THRESH_BINARY_INV, 31, 15)
    h = cv2.morphologyEx(bw, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_RECT, (int(dpi * 0.30), 1)))
    v = cv2.morphologyEx(bw, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_RECT, (1, int(dpi * 0.12))))
    m = cv2.dilate(cv2.bitwise_or(h, v), np.ones((3, 3), np.uint8))
    out = a.copy(); out[m > 0] = 255
    return Image.fromarray(out)

DOCS, OUT = sys.argv[1], sys.argv[2]
ENGINE = RapidOCR(params={"EngineConfig.onnxruntime.intra_op_num_threads": 2, "Global.log_level": "warning"})


DESKEW = False   # --deskew: straighten the page image before OCR (projection-profile search over -3..3 degrees)


def deskew(img):
    a = np.asarray(img.convert("L")); H, W = a.shape; m = int(0.04 * min(H, W))   # ignore a 4% border (scanner edge shadows)
    small = cv2.resize(a[m:H - m, m:W - m], None, fx=0.25, fy=0.25, interpolation=cv2.INTER_AREA)
    bw = (small < 128).astype(np.float32); best, ang = -1, 0.0
    for d in np.arange(-3, 3.01, 0.1):
        M = cv2.getRotationMatrix2D((bw.shape[1] / 2, bw.shape[0] / 2), d, 1.0)
        prof = cv2.warpAffine(bw, M, (bw.shape[1], bw.shape[0])).sum(1); v = float(np.var(prof))
        if v > best: best, ang = v, d
    M = cv2.getRotationMatrix2D((a.shape[1] / 2, a.shape[0] / 2), ang, 1.0)
    return Image.fromarray(cv2.warpAffine(a, M, (a.shape[1], a.shape[0]), borderValue=255))


def page_text(img):
    r = ENGINE(np.asarray(img.convert("RGB")))
    if r.boxes is None: return ""
    items = []
    for quad, text in zip(r.boxes, r.txts):
        ys = [float(p[1]) for p in quad]; xs = [float(p[0]) for p in quad]
        items.append(((min(ys) + max(ys)) / 2, max(ys) - min(ys), min(xs), text))
    items.sort(); lines = []
    for cy, h, x, t in items:
        if lines and abs(cy - lines[-1]["cy"]) < 0.5 * min(h, lines[-1]["h"]): lines[-1]["w"].append((x, t))
        else: lines.append({"cy": cy, "h": h, "w": [(x, t)]})
    return "\n".join(" ".join(t for _, t in sorted(L["w"])) for L in lines)


def ocr_doc(pdf, dpi, use_delines):
    out = []
    for img in convert_from_path(pdf, dpi=dpi):
        if DESKEW: img = deskew(img)
        out.append(page_text(delines(img, dpi) if use_delines else img.convert("L")))
    return "\n".join(out)


def score(txt, g):
    rows = E.text_rows(txt)
    return dict(**E.readings(rows, g), **E.summary_cells(rows, g), **E.text_metrics(txt, g))


DESKEW = "--deskew" in sys.argv[3:]
refs = [json.load(open(j, encoding="utf-8")) for j in sorted(glob.glob(os.path.join(DOCS, "bidmc*_L[89].json")))]
sel = [g for g in refs if g["record"] <= 2]; test = [g for g in refs if g["record"] >= 3]
grid = {}
for dpi in (200, 300):
    for dl in (True, False):
        v = [score(ocr_doc(os.path.join(DOCS, g["id"] + ".pdf"), dpi, dl), g)["value_acc"] for g in sel]
        grid[f"{dpi}|{dl}"] = st.mean(v); print("selection", dpi, "line removal" if dl else "no line removal", round(st.mean(v) * 100, 1), flush=True)
best = max(grid, key=grid.get); dpi, dl = int(best.split("|")[0]), best.split("|")[1] == "True"
rows = []
for g in test:
    t0 = time.perf_counter(); txt = ocr_doc(os.path.join(DOCS, g["id"] + ".pdf"), dpi, dl); sec = time.perf_counter() - t0
    s = score(txt, g); s.update(id=g["id"], record=g["record"], layout=g["layout"], seconds=sec); rows.append(s)
    print(g["id"], round(s["value_acc"] * 100, 1), flush=True)
summary = {L: st.mean(r["value_acc"] for r in rows if r["layout"] == L) for L in ("L8", "L9")}
json.dump(dict(selection=grid, selected=dict(dpi=dpi, line_removal=dl), test_rows=rows, value_acc=summary),
          open(OUT, "w", encoding="utf-8"), indent=1)
print("selected", dpi, dl, {k: round(v * 100, 1) for k, v in summary.items()})
