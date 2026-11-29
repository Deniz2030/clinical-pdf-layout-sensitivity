"""Control run: the Tesseract branch of the routed pipeline on image-only pages (L8, L9), with and without the same
projection-profile deskew used in routed_rapidocr3.py --deskew. Settings are those of the routed pipeline
(200 dpi, line removal, PSM 4, tessdata_fast); only the deskew step differs. Test recordings 03-10.

    python scan_tesseract_deskew.py <docs_folder> <out.json>
"""
import sys, os, json, glob, statistics as st
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import numpy as np, cv2, pytesseract
from PIL import Image
from pdf2image import convert_from_path
import scoring_layouts as E

DOCS, OUT = sys.argv[1], sys.argv[2]
TD = (f'--tessdata-dir "{os.environ["TESSDATA_DIR"]}"' if os.environ.get("TESSDATA_DIR") else "")
DPI, PSM = 200, 4


def delines(img, dpi):   # identical to bench_layouts.delines
    a = np.asarray(img.convert("L"))
    bw = cv2.adaptiveThreshold(a, 255, cv2.ADAPTIVE_THRESH_MEAN_C, cv2.THRESH_BINARY_INV, 31, 15)
    h = cv2.morphologyEx(bw, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_RECT, (int(dpi * 0.30), 1)))
    v = cv2.morphologyEx(bw, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_RECT, (1, int(dpi * 0.12))))
    m = cv2.dilate(cv2.bitwise_or(h, v), np.ones((3, 3), np.uint8))
    out = a.copy(); out[m > 0] = 255
    return Image.fromarray(out)


def deskew(img):         # identical to routed_rapidocr3.deskew
    a = np.asarray(img.convert("L")); H, W = a.shape; m = int(0.04 * min(H, W))   # ignore a 4% border (scanner edge shadows)
    small = cv2.resize(a[m:H - m, m:W - m], None, fx=0.25, fy=0.25, interpolation=cv2.INTER_AREA)
    bw = (small < 128).astype(np.float32); best, ang = -1, 0.0
    for d in np.arange(-3, 3.01, 0.1):
        M = cv2.getRotationMatrix2D((bw.shape[1] / 2, bw.shape[0] / 2), d, 1.0)
        prof = cv2.warpAffine(bw, M, (bw.shape[1], bw.shape[0])).sum(1); v = float(np.var(prof))
        if v > best: best, ang = v, d
    M = cv2.getRotationMatrix2D((a.shape[1] / 2, a.shape[0] / 2), ang, 1.0)
    return Image.fromarray(cv2.warpAffine(a, M, (a.shape[1], a.shape[0]), borderValue=255))


def ocr(pdf, g, dsk):
    lang = "tur" if g["language"] == "tr" else "eng"; out = []
    for img in convert_from_path(pdf, dpi=DPI):
        if dsk: img = deskew(img)
        out.append(pytesseract.image_to_string(delines(img, DPI), lang=lang, config=f"{TD} --oem 1 --psm {PSM}"))
    return "\n".join(out)


rows = []
for j in sorted(glob.glob(os.path.join(DOCS, "bidmc*_L[89].json"))):
    g = json.load(open(j, encoding="utf-8"))
    if g["record"] < 3: continue
    for dsk in (False, True):
        t = ocr(os.path.join(DOCS, g["id"] + ".pdf"), g, dsk); r = E.text_rows(t)
        rows.append(dict(id=g["id"], record=g["record"], layout=g["layout"], deskew=dsk, **E.readings(r, g), **E.text_metrics(t, g)))
        print(g["id"], dsk, round(rows[-1]["value_acc"] * 100, 1), flush=True)
summ = {f"{L} deskew={d}": round(100 * st.mean(r["value_acc"] for r in rows if r["layout"] == L and r["deskew"] == d), 1) for L in ("L8", "L9") for d in (False, True)}
json.dump(dict(settings=dict(dpi=DPI, psm=PSM, line_removal=True), rows=rows, value_acc=summ), open(OUT, "w"), indent=1); print(summ)
