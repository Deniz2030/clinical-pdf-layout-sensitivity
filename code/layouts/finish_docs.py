"""Convert .docx to PDF, make simulated scans (L8 clean, L9 degraded) and verify the ground truth
against Poppler pdftotext.  usage: python finish_docs.py <docs_folder> <soffice executable>"""
import sys, os, glob, json, subprocess, unicodedata, io
from collections import Counter
import numpy as np
from PIL import Image, ImageFilter
import img2pdf
D, SO = sys.argv[1], sys.argv[2]
for f in sorted(glob.glob(f"{D}/*.docx")):
    if not os.path.exists(f[:-5] + ".pdf"):
        subprocess.run(([sys.executable, SO] if SO.endswith(".py") else [SO]) + ["--headless", "--convert-to", "pdf", "--outdir", D, f], capture_output=True)
def toks(s): return unicodedata.normalize("NFKC", s).split()
def expected(g):
    t = []
    if not g["header_is_image"]:
        t += toks(g["title"])
        for k, v in g["fields"]: t += toks(f"{k}: {v}")
    if g["layout"] != "L6": pass
    for x in g["extra_text"]:
        if not (g["layout"] == "L6" and x == g["extra_text"][1]): t += toks(x)
    for r in g["summary"]:
        for c in r: t += toks(c)
    for tb in g["tables"]:
        for r in tb:
            for c in r: t += toks(c)
    for m in g.get("merged", []):
        for c in m: t += toks(c)
    for c in g.get("captions", []): t += toks(c)
    return t
bad = 0
for j in sorted(glob.glob(f"{D}/*.json")):
    g = json.load(open(j, encoding="utf-8"))
    if g["layout"] in ("L8", "L9"): continue
    pdf = j[:-5] + ".pdf"
    out = subprocess.run(["pdftotext", "-layout", pdf, "-"], capture_output=True, text=True).stdout
    a, b = Counter(toks(out)), Counter(expected(g))
    # L4 repeats its header row on every page
    extra = a - b; miss = b - a
    if g["layout"] == "L4":
        hdr = Counter(t for c in g["tables"][0][0] for t in toks(c)); n = 0
        while extra and all(extra[k] >= v for k, v in hdr.items()): extra = extra - hdr; n += 1
        g["header_repeats"] = n
    g["n_tokens"] = sum(b.values()); g["pages"] = int(subprocess.run(["pdfinfo", pdf], capture_output=True, text=True).stdout.split("Pages:")[1].split()[0])
    json.dump(g, open(j, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    if extra or miss: bad += 1; print("MISMATCH", g["id"], dict(extra), dict(miss))
    # simulated scans from L1
    if g["layout"] == "L1":
        base = j[:-8]
        for lay, dpi in (("L8", 200), ("L9", 150)):
            subprocess.run(["pdftoppm", "-r", str(dpi), "-gray", "-png", pdf, f"{base}_{lay}_pg"], check=True)
            pages = sorted(glob.glob(f"{base}_{lay}_pg-*.png")); jp = []
            for k, pg in enumerate(pages):
                im = Image.open(pg).convert("L")
                if lay == "L9":
                    rng = np.random.default_rng(1000 * g["record"] + k)
                    im = im.rotate(1.2 if k % 2 == 0 else -0.9, resample=Image.BICUBIC, fillcolor=255).filter(ImageFilter.GaussianBlur(0.6))
                    a_ = np.asarray(im).astype(float) * 0.93 + 12 + rng.normal(0, 8, (im.height, im.width))
                    im = Image.fromarray(np.clip(a_, 0, 255).astype("uint8"))
                buf = io.BytesIO(); im.save(buf, "JPEG", quality=85 if lay == "L8" else 60, dpi=(dpi, dpi)); jp.append(buf.getvalue()); os.remove(pg)
            open(f"{base}_{lay}.pdf", "wb").write(img2pdf.convert(jp))
            g2 = dict(g, id=f"bidmc{g['record']:02d}_{lay}", layout=lay, scan=dict(dpi=dpi, degraded=(lay == "L9"), simulated=True, source="L1"))
            json.dump(g2, open(f"{base}_{lay}.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("checked; mismatches:", bad, "| pdfs:", len(glob.glob(f"{D}/*.pdf")))
