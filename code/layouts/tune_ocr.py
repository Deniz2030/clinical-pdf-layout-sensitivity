"""Select resolution and page segmentation mode for OCR with line removal on the tuning records (01, 02)."""
import sys, json, glob, itertools, runpy, os
import os as _os
HERE = _os.path.dirname(_os.path.abspath(__file__))
DOCS = _os.environ.get("LAYOUT_DOCS", "docs")   # folder that holds the report PDFs and their reference JSON files together
RES = _os.environ.get("LAYOUT_RES", "res")      # output folder
_os.makedirs(RES, exist_ok=True)
import tempfile
sys.argv = ["x", HERE, DOCS, DOCS, _os.path.join(tempfile.gettempdir(), "tune_ocr_scratch"), "0", "1"]   # bench_layouts is imported for its OCR functions only
sys.path.insert(0, HERE)
import importlib.util
spec = importlib.util.spec_from_file_location("b2", _os.path.join(HERE, "bench_layouts.py")); b2 = importlib.util.module_from_spec(spec)
try: spec.loader.exec_module(b2)
except SystemExit: pass
import scoring_layouts as E
res = {}
for j in sorted(glob.glob(f"{DOCS}/bidmc0[12]_L*.json")):
    g = json.load(open(j, encoding="utf-8")); p = f"{DOCS}/{g['id']}.pdf"
    for dpi, psm in itertools.product((200, 300), (4, 6)):
        txt = b2._ocr_l(p, g, dpi, psm); r = E.readings(E.text_rows(txt), g); m = E.text_metrics(txt, g)
        res.setdefault((dpi, psm), []).append((g["layout"], r["value_acc"], m["f1"]))
    print(g["id"], flush=True)
out = {f"{d}_{p}": dict(value_acc=sum(x[1] for x in v) / len(v), f1=sum(x[2] for x in v) / len(v),
                       by_layout={l: sum(x[1] for x in v if x[0] == l) / 2 for l in sorted({x[0] for x in v})}) for (d, p), v in res.items()}
json.dump(out, open(_os.path.join(RES, "tune_ocr.json"), "w"), indent=1)
for k, v in out.items(): print(k, f"val={v['value_acc']*100:.1f} F1={v['f1']*100:.1f}", {l: round(a*100) for l, a in v["by_layout"].items()})
