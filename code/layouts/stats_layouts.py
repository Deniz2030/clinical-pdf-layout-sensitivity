"""Patient-clustered bootstrap confidence intervals (test recordings 03-10).

Recordings 06-09 come from one patient, so the eight test recordings form five patient clusters:
{03}, {04}, {05}, {06, 07, 08, 09}, {10}. Each bootstrap sample draws five clusters with replacement and averages
the value accuracy of all recordings in the drawn clusters. With five clusters the intervals are approximate and
cannot be narrower than the between-patient spread allows; they are reported to show that spread, not to test.

    python stats_layouts.py <results/layouts> <out.json>
"""
import sys, json, os, random
RES, OUT = sys.argv[1], sys.argv[2]
CL = {3: "a", 4: "b", 5: "c", 6: "d", 7: "d", 8: "d", 9: "d", 10: "e"}
B = 10000; rng = random.Random(2026)
LAY = [f"L{k}" for k in range(1, 10)]


def boot(vals):
    """vals: {record: accuracy}. Returns mean and 95% percentile interval over patient clusters."""
    groups = {}
    for r, v in vals.items(): groups.setdefault(CL[r], []).append(v)
    keys = sorted(groups); est = sum(vals.values()) / len(vals); bs = []
    for _ in range(B):
        s = [x for k in (rng.choice(keys) for _ in keys) for x in groups[k]]; bs.append(sum(s) / len(s))
    bs.sort(); return dict(mean=round(100 * est, 1), lo=round(100 * bs[int(0.025 * B)], 1), hi=round(100 * bs[int(0.975 * B) - 1], 1), n_rec=len(vals), n_clusters=len(keys))


def boot_diff(a, b):
    d = {r: a[r] - b[r] for r in a if r in b}; x = boot(d); return x


rows = json.load(open(os.path.join(RES, "bidmc_results.json")))
cfgs = {"Routed pipeline": ("routed", "Routed pipeline", "R"), "OCR with line removal": ("text", "pytesseract", "L"),
        "pdfplumber tables (lines)": ("tables", "pdfplumber", "D"), "Camelot stream": ("tables", "Camelot", "S"), "PyMuPDF find_tables": ("tables", "PyMuPDF", "D")}
per = {}
for name, key in cfgs.items():
    for L in LAY:
        per.setdefault(name, {})[L] = {r["record"]: r["value_acc"] for r in rows if (r["task"], r["library"], r["cfg"]) == key and r["layout"] == L and r["record"] >= 3 and r.get("value_acc") is not None}
for name, f in [("Routed pipeline, RapidOCR 3 on scans", "routed_rapidocr3.json"), ("Routed pipeline, RapidOCR 3 on deskewed scans", "routed_rapidocr3_deskew.json")]:
    p = os.path.join(RES, f)
    if os.path.exists(p):
        for r in json.load(open(p))["test_rows"]: per.setdefault(name, {}).setdefault(r["layout"], {})[int(r["record"])] = r["value_acc"]
p = os.path.join(RES, "scan_tesseract_deskew.json")
if os.path.exists(p):
    for r in json.load(open(p))["rows"]:
        if r["deskew"]: per.setdefault("Routed pipeline, Tesseract on deskewed scans", {}).setdefault(r["layout"], {})[int(r["record"])] = r["value_acc"]
for eng in ("rapidocr", "easyocr"):
    p = os.path.join(RES, "docling_engines", "scores_timenorm", eng + ".json")
    if os.path.exists(p):
        for r in json.load(open(p)):
            if r["record"] >= 3: per.setdefault(f"Docling ({'RapidOCR' if eng == 'rapidocr' else 'EasyOCR'}), time stamps normalised", {}).setdefault(r["layout"], {})[r["record"]] = r["tab"]["value_acc"]
out = {"clusters": "03 | 04 | 05 | 06-09 | 10", "resamples": B, "ci": {}, "differences": {}}
for name, d in per.items():
    out["ci"][name] = {L: boot(v) for L, v in d.items() if v}
pairs = [("Routed pipeline, RapidOCR 3 on deskewed scans", "Routed pipeline, Tesseract on deskewed scans"),
         ("Routed pipeline, Tesseract on deskewed scans", "Routed pipeline"), ("Routed pipeline, RapidOCR 3 on deskewed scans", "Routed pipeline"), ("Routed pipeline, RapidOCR 3 on scans", "Routed pipeline"),
         ("Docling (RapidOCR), time stamps normalised", "Routed pipeline")]
for a, b in pairs:
    if a in per:
        out["differences"][f"{a} minus {b}"] = {L: boot_diff(per[a][L], per[b][L]) for L in ("L8", "L9") if L in per[a] and L in per[b]}
json.dump(out, open(OUT, "w"), indent=1)
for name, d in out["ci"].items():
    print(f"{name:50s}", "  ".join(f"{L} {x['mean']} [{x['lo']}-{x['hi']}]" for L, x in d.items() if L in ("L3", "L6", "L8", "L9")))
for k, d in out["differences"].items(): print(k, d)
