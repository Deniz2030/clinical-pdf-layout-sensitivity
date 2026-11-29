"""Docling with different OCR engines, plus EasyOCR applied directly to header images.

    pip install docling easyocr rapidocr-onnxruntime
    python run_docling_engines.py <pdf_folder> <out_folder> [header_png_folder]

For every engine a sub-folder is written with <name>.md, <name>_tables.json and timings.jsonl.
An engine that cannot be started is skipped and the reason is written to errors.txt.
Finished documents are skipped on a second run."""
import sys, os, json, time, glob, platform, traceback, importlib.metadata as md

def table_rows(table, doc):
    try: df = table.export_to_dataframe(doc)
    except TypeError: df = table.export_to_dataframe()
    cols = [str(c) for c in df.columns]
    return {"header": None if cols == [str(i) for i in range(len(cols))] else cols,
            "rows": [["" if v is None else str(v) for v in r] for r in df.values.tolist()]}

def converter(engine):
    from docling.document_converter import DocumentConverter
    if engine == "default": return DocumentConverter()
    from docling.document_converter import PdfFormatOption
    from docling.datamodel.base_models import InputFormat
    import docling.datamodel.pipeline_options as po
    opts = po.PdfPipelineOptions(); opts.do_ocr = True; opts.do_table_structure = True
    opts.ocr_options = getattr(po, {"easyocr": "EasyOcrOptions", "rapidocr": "RapidOcrOptions",
                                    "tesseract_cli": "TesseractCliOcrOptions"}[engine])()
    return DocumentConverter(format_options={InputFormat.PDF: PdfFormatOption(pipeline_options=opts)})

def main(src, out, png=None):
    os.makedirs(out, exist_ok=True); pdfs = sorted(glob.glob(os.path.join(src, "*.pdf")))
    print(len(pdfs), "PDF files found in", os.path.abspath(src))
    if not pdfs: sys.exit("No PDF files found - check the folder name.")
    env = {"python": platform.python_version(), "platform": platform.platform(), "cpu_count": os.cpu_count()}
    for pkg in ("docling", "easyocr", "rapidocr-onnxruntime", "torch"):
        try: env[pkg] = md.version(pkg)
        except Exception: env[pkg] = None
    json.dump(env, open(os.path.join(out, "env.json"), "w"), indent=1)
    for engine in ("default", "easyocr", "rapidocr", "tesseract_cli"):
        d = os.path.join(out, "docling_" + engine); os.makedirs(d, exist_ok=True)
        try:
            conv = converter(engine); conv.convert(pdfs[0])            # warm-up, loads the models
        except Exception:
            open(os.path.join(out, "errors.txt"), "a", encoding="utf-8").write(f"== {engine}\n{traceback.format_exc()}\n")
            print("engine skipped:", engine); continue
        for k, p in enumerate(pdfs, 1):
            name = os.path.splitext(os.path.basename(p))[0]
            if os.path.exists(os.path.join(d, name + "_tables.json")): continue
            t0 = time.perf_counter()
            try:
                doc = conv.convert(p).document; dt = time.perf_counter() - t0
                open(os.path.join(d, name + ".md"), "w", encoding="utf-8").write(doc.export_to_markdown())
                tabs = [table_rows(t, doc) for t in doc.tables]
                json.dump(tabs, open(os.path.join(d, name + "_tables.json"), "w", encoding="utf-8"), ensure_ascii=False)
                rec = {"id": name, "seconds": dt, "tables": len(tabs), "pictures": len(getattr(doc, "pictures", []) or [])}
            except Exception as e:
                rec = {"id": name, "error": repr(e)}
            open(os.path.join(d, "timings.jsonl"), "a", encoding="utf-8").write(json.dumps(rec) + "\n")
            print(f"[{engine} {k}/{len(pdfs)}] {name}: {rec.get('seconds', 'ERROR')}", flush=True)
    if png:                                                               # EasyOCR directly on the header images
        d = os.path.join(out, "easyocr_direct"); os.makedirs(d, exist_ok=True)
        try:
            import easyocr; from PIL import Image; import numpy as np
            reader = easyocr.Reader(["en"], gpu=False)
            for f in sorted(glob.glob(os.path.join(png, "*.png"))):
                name = os.path.splitext(os.path.basename(f))[0]; im = Image.open(f).convert("L"); res = {}
                for s in (1, 2, 3):
                    g = im if s == 1 else im.resize((im.width * s, im.height * s), Image.LANCZOS)
                    t0 = time.perf_counter(); r = reader.readtext(np.asarray(g)); dt = time.perf_counter() - t0
                    res[str(s)] = {"seconds": dt, "lines": [[x[1], float(x[2])] for x in r]}
                json.dump(res, open(os.path.join(d, name + ".json"), "w", encoding="utf-8"), ensure_ascii=False); print("easyocr", name, flush=True)
        except Exception:
            open(os.path.join(out, "errors.txt"), "a", encoding="utf-8").write(f"== easyocr_direct\n{traceback.format_exc()}\n"); print("easyocr direct skipped")

if __name__ == "__main__":
    if len(sys.argv) < 3: sys.exit(__doc__)
    main(*sys.argv[1:4])
