"""Score printed-and-rescanned reports with the image-only branch of the routed pipeline.

Scans are named <report id>_<anything>.pdf, e.g. bidmc03_L1_ScanA_300dpi_StraightScan.pdf; the reference is
<report id>.json in the ground-truth folder. Each scan is rendered at 200 dpi (the setting fixed on recordings 01-02)
and read with (1) Tesseract after ruling-line removal, PSM 4, and (2) RapidOCR 3, each without and with the
projection-profile deskew (search over +-3 degrees, outer 4% of the page ignored). The skew angle of every page
is measured with the same search widened to +-6 degrees and reported.

    python score_real_scans.py <scans_folder> <ground_truth_folder> <out.json>
"""
import sys, os, re, json, glob, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import numpy as np, cv2, pytesseract
from PIL import Image
from pdf2image import convert_from_path
import scoring_layouts as E
from rapidocr import RapidOCR

SCANS, GT, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
TD = (f'--tessdata-dir "{os.environ["TESSDATA_DIR"]}"' if os.environ.get("TESSDATA_DIR") else "")
DPI = 200
R3 = RapidOCR(params={"EngineConfig.onnxruntime.intra_op_num_threads": 2, "Global.log_level": "warning"})


def delines(img, dpi):   # identical to bench_layouts.delines
    a = np.asarray(img.convert("L"))
    bw = cv2.adaptiveThreshold(a, 255, cv2.ADAPTIVE_THRESH_MEAN_C, cv2.THRESH_BINARY_INV, 31, 15)
    h = cv2.morphologyEx(bw, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_RECT, (int(dpi * 0.30), 1)))
    v = cv2.morphologyEx(bw, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_RECT, (1, int(dpi * 0.12))))
    m = cv2.dilate(cv2.bitwise_or(h, v), np.ones((3, 3), np.uint8))
    out = a.copy(); out[m > 0] = 255
    return Image.fromarray(out)


def skew_angle(img, lim=3.0):   # same search as routed_rapidocr3.deskew; lim is widened only to measure the angle
    a = np.asarray(img.convert("L")); H, W = a.shape; m = int(0.04 * min(H, W))   # ignore a 4% border (scanner edge shadows)
    small = cv2.resize(a[m:H - m, m:W - m], None, fx=0.25, fy=0.25, interpolation=cv2.INTER_AREA)
    bw = (small < 128).astype(np.float32); best, ang = -1, 0.0
    for d in np.arange(-lim, lim + 0.01, 0.1):
        M = cv2.getRotationMatrix2D((bw.shape[1] / 2, bw.shape[0] / 2), d, 1.0)
        v = float(np.var(cv2.warpAffine(bw, M, (bw.shape[1], bw.shape[0])).sum(1)))
        if v > best: best, ang = v, float(d)
    return round(ang, 1)


def rotate(img, ang):
    a = np.asarray(img.convert("L")); M = cv2.getRotationMatrix2D((a.shape[1] / 2, a.shape[0] / 2), ang, 1.0)
    return Image.fromarray(cv2.warpAffine(a, M, (a.shape[1], a.shape[0]), borderValue=255))


def r3_text(img):
    r = R3(np.asarray(img.convert("RGB")))
    if r.boxes is None: return ""
    items = []
    for quad, t in zip(r.boxes, r.txts):
        ys = [float(p[1]) for p in quad]; xs = [float(p[0]) for p in quad]
        items.append(((min(ys) + max(ys)) / 2, max(ys) - min(ys), min(xs), t))
    items.sort(); lines = []
    for cy, h, x, t in items:
        if lines and abs(cy - lines[-1]["cy"]) < 0.5 * min(h, lines[-1]["h"]): lines[-1]["w"].append((x, t))
        else: lines.append({"cy": cy, "h": h, "w": [(x, t)]})
    return "\n".join(" ".join(t for _, t in sorted(L["w"])) for L in lines)


rows = []
for pdf in sorted(glob.glob(os.path.join(SCANS, "*.pdf"))):
    m = re.search(r"(bidmc\d\d_L\d)", os.path.basename(pdf))
    if not m or not os.path.exists(os.path.join(GT, m.group(1) + ".json")): print("skip", pdf); continue
    g = json.load(open(os.path.join(GT, m.group(1) + ".json"), encoding="utf-8")); lang = "tur" if g["language"] == "tr" else "eng"
    pages = convert_from_path(pdf, dpi=DPI); angles = [skew_angle(p, 6.0) for p in pages]
    for dsk in (False, True):
        imgs = [rotate(p, skew_angle(p)) if dsk else p for p in pages]
        for eng in ("tesseract", "rapidocr3"):
            t0 = time.time()
            if eng == "tesseract": txt = "\n".join(pytesseract.image_to_string(delines(i, DPI), lang=lang, config=f"{TD} --oem 1 --psm 4") for i in imgs)
            else: txt = "\n".join(r3_text(i) for i in imgs)
            rr = E.text_rows(txt)
            rows.append(dict(file=os.path.basename(pdf), id=g["id"], record=g["record"], layout=g["layout"], engine=eng, deskew=dsk,
                             page_angles=angles, seconds=round(time.time() - t0, 1), **E.readings(rr, g), **E.summary_cells(rr, g), **E.text_metrics(txt, g)))
            print(os.path.basename(pdf), eng, "deskew" if dsk else "-", angles, round(100 * rows[-1]["value_acc"], 1), flush=True)
json.dump(rows, open(OUT, "w"), indent=1)
