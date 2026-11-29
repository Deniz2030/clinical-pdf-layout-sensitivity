"""Benchmark on the BIDMC document set.
usage: python bench_layouts.py <scripts> <pdf_dir> <gt_dir> <out_dir> <part> <nparts> [--time N]"""
import sys, os, json, time, io, glob, warnings, logging, statistics
warnings.filterwarnings("ignore"); logging.disable(logging.WARNING)
sys.path.insert(0, sys.argv[1]); import scoring_layouts as E
PDF, GT, OUT, PART, NP = sys.argv[2], sys.argv[3], sys.argv[4], int(sys.argv[5]), int(sys.argv[6])
REP = int(sys.argv[8]) if len(sys.argv) > 8 and sys.argv[7] == "--time" else 1
os.makedirs(OUT + "/raw", exist_ok=True)
from pypdf import PdfReader
from pdfminer.high_level import extract_text as pm_text
from pdfminer.layout import LAParams
import pdfplumber, pymupdf, camelot, pytesseract
from pdf2image import convert_from_path
from PIL import Image
TD = (f'--tessdata-dir "{os.environ["TESSDATA_DIR"]}"' if os.environ.get("TESSDATA_DIR") else "")   # folder with eng/tur traineddata (tessdata_fast in the study)

def t_pypdf(p, g):          return "\n".join((pg.extract_text() or "") for pg in PdfReader(p).pages)
def t_pdfminer(p, g):       return pm_text(p)
def t_pdfminer_t(p, g):     return pm_text(p, laparams=LAParams(char_margin=30))
def t_plumber(p, g):
    with pdfplumber.open(p) as pdf: return "\n".join((pg.extract_text() or "") for pg in pdf.pages)
def t_mupdf(p, g):          return "\n".join(pg.get_text() for pg in pymupdf.open(p))
def t_mupdf_t(p, g):        return "\n".join(pg.get_text(sort=True) for pg in pymupdf.open(p))
def lang(g): return "tur" if g["language"] == "tr" else "eng"
def _ocr(p, g, psm, thr, dpi=300):
    out = []
    for img in convert_from_path(p, dpi=dpi):
        im = img.convert("L")
        if thr: im = im.point(lambda v: 255 if v > thr else 0)
        out.append(pytesseract.image_to_string(im, lang=lang(g), config=f"{TD} --oem 1 --psm {psm}"))
    return "\n".join(out)
def t_ocr(p, g):   return _ocr(p, g, 6, 160)
def t_ocr_t(p, g): return _ocr(p, g, 4, None)
import cv2, numpy as np
def delines(img, dpi):
    """Remove ruling lines before OCR: long horizontal and vertical runs found by morphological opening are painted white."""
    a = np.asarray(img.convert("L"))
    bw = cv2.adaptiveThreshold(a, 255, cv2.ADAPTIVE_THRESH_MEAN_C, cv2.THRESH_BINARY_INV, 31, 15)
    h = cv2.morphologyEx(bw, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_RECT, (int(dpi * 0.30), 1)))
    v = cv2.morphologyEx(bw, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_RECT, (1, int(dpi * 0.12))))
    m = cv2.dilate(cv2.bitwise_or(h, v), np.ones((3, 3), np.uint8))
    out = a.copy(); out[m > 0] = 255
    return Image.fromarray(out)
LDPI, LPSM = int(os.environ.get("LDPI", 200)), int(os.environ.get("LPSM", 4))   # selected on recordings 01-02 (tune_ocr.py)
def _ocr_l(p, g, dpi=None, psm=None):
    dpi = dpi or LDPI; psm = psm or LPSM
    return "\n".join(pytesseract.image_to_string(delines(img, dpi), lang=lang(g), config=f"{TD} --oem 1 --psm {psm}")
                     for img in convert_from_path(p, dpi=dpi))
def t_ocr_l(p, g): return _ocr_l(p, g)
def _img_ocr(doc, page, g):
    out = []
    for im in page.get_images(full=True):
        pix = pymupdf.Pixmap(doc, im[0])
        if pix.n - pix.alpha >= 4: pix = pymupdf.Pixmap(pymupdf.csRGB, pix)
        gimg = Image.open(io.BytesIO(pix.tobytes("png"))).convert("L")
        gimg = gimg.resize((gimg.width * 3, gimg.height * 3), Image.LANCZOS)
        d = pytesseract.image_to_data(gimg, lang=lang(g), config=f"{TD} --oem 1 --psm 11", output_type=pytesseract.Output.DICT)
        lines = {}
        for i, w in enumerate(d["text"]):
            if w.strip() and float(d["conf"][i]) >= 60:
                lines.setdefault((d["block_num"][i], d["par_num"][i], d["line_num"][i]), []).append(w)
        out.append("\n".join(" ".join(v) for v in lines.values()))
    return "\n".join(out)
def routed(p, g):
    """Per page: no text layer -> full-page OCR (300 dpi, PSM 4); otherwise text layer and ruled tables with
    pdfplumber plus OCR of every embedded raster image."""
    doc = pymupdf.open(p); texts = []; tables = []
    with pdfplumber.open(p) as pdf:
        for n, pg in enumerate(pdf.pages):
            t = pg.extract_text() or ""
            if len(t.strip()) < 50:
                img = convert_from_path(p, dpi=LDPI, first_page=n + 1, last_page=n + 1)[0]
                texts.append(pytesseract.image_to_string(delines(img, LDPI), lang=lang(g), config=f"{TD} --oem 1 --psm {LPSM}"))
            else:
                it = _img_ocr(doc, doc[n], g)
                texts.append((it + "\n" if it else "") + t); tables += pg.extract_tables()
    return "\n".join(texts), tables
def tb_plumber(p, g):
    with pdfplumber.open(p) as pdf: return [t for pg in pdf.pages for t in pg.extract_tables()]
def tb_plumber_text(p, g):
    ts = {"vertical_strategy": "text", "horizontal_strategy": "text"}
    with pdfplumber.open(p) as pdf: return [t for pg in pdf.pages for t in pg.extract_tables(table_settings=ts)]
def tb_mupdf(p, g):  return [t.extract() for pg in pymupdf.open(p) for t in pg.find_tables().tables]
def _cam(p, **kw):   return [t.df.values.tolist() for t in camelot.read_pdf(p, pages="all", **kw)]
def tb_cam(p, g):    return _cam(p, flavor="lattice")
def tb_cam_t(p, g):  return _cam(p, flavor="lattice", line_scale=40)
def tb_cam_s(p, g):  return _cam(p, flavor="stream")

TEXT = [("pypdf", "D", t_pypdf), ("pdfminer.six", "D", t_pdfminer), ("pdfminer.six", "T", t_pdfminer_t),
        ("pdfplumber", "D", t_plumber), ("PyMuPDF", "D", t_mupdf), ("PyMuPDF", "T", t_mupdf_t),
        ("pytesseract", "D", t_ocr), ("pytesseract", "T", t_ocr_t), ("pytesseract", "L", t_ocr_l)]
TABLES = [("pdfplumber", "D", tb_plumber), ("pdfplumber", "X", tb_plumber_text), ("PyMuPDF", "D", tb_mupdf),
          ("Camelot", "D", tb_cam), ("Camelot", "T", tb_cam_t), ("Camelot", "S", tb_cam_s)]

def run(fn, p, g):
    ts = []
    for _ in range(REP):
        t0 = time.perf_counter()
        try: r = fn(p, g); err = None
        except Exception as e: r = None; err = repr(e)[:200]
        ts.append((time.perf_counter() - t0) * 1000)
    return r, statistics.median(ts), err

if __name__ != "__main__": raise SystemExit
docs = sorted(glob.glob(f"{GT}/*.json"))
if REP > 1: docs = [d for d in docs if "bidmc03_" in d]
for k, j in enumerate(docs):
    if k % NP != PART: continue
    g = json.load(open(j, encoding="utf-8")); p = f"{PDF}/{g['id']}.pdf"; outp = f"{OUT}/{g['id']}.json"
    if os.path.exists(outp): continue
    res = dict(id=g["id"], record=g["record"], layout=g["layout"], rows=[])
    for lib, cfg, fn in TEXT:
        txt, ms, err = run(fn, p, g); txt = txt or ""
        if REP == 1: open(f"{OUT}/raw/{g['id']}__text_{lib}_{cfg}.txt", "w", encoding="utf-8").write(txt)
        rows = E.text_rows(txt)
        res["rows"].append(dict(task="text", library=lib, cfg=cfg, ms=ms, error=err, **E.text_metrics(txt, g),
                                **E.readings(rows, g), **E.summary_cells(rows, g)))
    for lib, cfg, fn in TABLES:
        tabs, ms, err = run(fn, p, g); tabs = tabs or []
        if REP == 1: json.dump(tabs, open(f"{OUT}/raw/{g['id']}__tables_{lib}_{cfg}.json", "w", encoding="utf-8"), ensure_ascii=False)
        rows = [r for t in tabs for r in t]
        res["rows"].append(dict(task="tables", library=lib, cfg=cfg, ms=ms, error=err, n_tables=len(tabs),
                                expected_tables=E.expected_tables(g), **E.readings(rows, g), **E.summary_cells(rows, g)))
    out, ms, err = run(routed, p, g); txt, tabs = out if out else ("", [])
    if REP == 1: json.dump(dict(text=txt, tables=tabs), open(f"{OUT}/raw/{g['id']}__routed.json", "w", encoding="utf-8"), ensure_ascii=False)
    rows_t = [r for t in tabs for r in t]; rows_x = E.text_rows(txt)
    a = E.readings(rows_t, g) if rows_t else E.readings(rows_x, g)
    s = E.summary_cells(rows_t, g) if rows_t else E.summary_cells(rows_x, g)
    res["rows"].append(dict(task="routed", library="Routed pipeline", cfg="R", ms=ms, error=err, n_tables=len(tabs),
                            **E.text_metrics(txt, g), **a, **s))
    json.dump(res, open(outp, "w"), indent=0); print(g["id"], "done", flush=True)
