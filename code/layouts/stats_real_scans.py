"""Summary of the printed-and-rescanned reports: mean value accuracy per layout, scan set, engine and deskew,
with 95% bootstrap intervals over the five patients (one report per patient and layout), and paired differences.

    python stats_real_scans.py <real_scans.json> <out.json>
"""
import sys, json, random
rows = json.load(open(sys.argv[1])); B = 10000; rng = random.Random(2026)
SET = lambda f: "A" if "scanA" in f else "B" if "scanB" in f else "C"


def boot(v):
    k = sorted(v); est = sum(v[r] for r in k) / len(k); bs = []
    for _ in range(B):
        s = [v[rng.choice(k)] for _ in k]; bs.append(sum(s) / len(s))
    bs.sort(); return dict(mean=round(100 * est, 1), lo=round(100 * bs[int(0.025 * B)], 1), hi=round(100 * bs[int(0.975 * B) - 1], 1), n=len(k))


cell = {}
for r in rows: cell.setdefault((r["layout"], SET(r["file"]), r["engine"], r["deskew"]), {})[r["record"]] = r["value_acc"]
out = {"ci": {}, "diff": {}, "angles": {}, "f1": {}}
for (L, s, e, d), v in sorted(cell.items()): out["ci"][f"{L}|{s}|{e}|{'deskew' if d else 'none'}"] = boot(v)
for L in ("L1", "L3"):
    for s in "ABC":
        a, b = cell.get((L, s, "rapidocr3", True)), cell.get((L, s, "tesseract", True))
        if a and b: out["diff"][f"{L}|{s}|rapidocr3 minus tesseract, deskewed"] = boot({r: a[r] - b[r] for r in a if r in b})
        for e in ("rapidocr3", "tesseract"):
            x, y = cell.get((L, s, e, True)), cell.get((L, s, e, False))
            if x and y: out["diff"][f"{L}|{s}|{e}: deskew minus none"] = boot({r: x[r] - y[r] for r in x if r in y})
for r in rows:
    if r["engine"] == "tesseract" and not r["deskew"]: out["angles"][r["file"]] = r["page_angles"]
    out["f1"].setdefault(f"{r['layout']}|{SET(r['file'])}|{r['engine']}|{'deskew' if r['deskew'] else 'none'}", []).append(r["f1"])
out["f1"] = {k: round(100 * sum(v) / len(v), 1) for k, v in out["f1"].items()}
json.dump(out, open(sys.argv[2], "w"), indent=1)
for k, v in out["ci"].items(): print(f"{k:35s} {v['mean']:5.1f} [{v['lo']}-{v['hi']}]  F1 {out['f1'][k]}")
for k, v in out["diff"].items(): print(f"{k:50s} {v['mean']:+5.1f} [{v['lo']}, {v['hi']}]")
