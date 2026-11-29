"""Run Docling on every PDF of the benchmark set and save the raw output for scoring.

    pip install docling
    python run_docling_batch.py pdf  docling_out

For each PDF it writes <name>.md (Markdown export), <name>_tables.json (cells of every table) and
adds one line to timings.jsonl.  Finished documents are skipped, so the run can be interrupted
and started again."""
import sys, os, json, time, glob, platform, importlib.metadata as md

def table_rows(table, doc):
    try: df = table.export_to_dataframe(doc)
    except TypeError: df = table.export_to_dataframe()
    cols = [str(c) for c in df.columns]
    default_index = cols == [str(i) for i in range(len(cols))]      # no header row was detected
    return {"header": None if default_index else cols,
            "rows": [["" if v is None else str(v) for v in r] for r in df.values.tolist()]}

def main(src, out):
    os.makedirs(out, exist_ok=True)
    from docling.document_converter import DocumentConverter
    conv = DocumentConverter()
    env = {"python": platform.python_version(), "platform": platform.platform(), "cpu_count": os.cpu_count(),
           "docling": md.version("docling")}
    try:
        import torch; env["torch"] = torch.__version__; env["cuda"] = bool(torch.cuda.is_available())
    except Exception: pass
    json.dump(env, open(os.path.join(out, "env.json"), "w"), indent=1)
    pdfs = sorted(glob.glob(os.path.join(src, "*.pdf")))
    # warm-up: load the models once so that the first document is not penalised
    if pdfs: conv.convert(pdfs[0])
    for k, p in enumerate(pdfs, 1):
        name = os.path.splitext(os.path.basename(p))[0]
        if os.path.exists(os.path.join(out, name + "_tables.json")): continue
        t0 = time.perf_counter()
        try:
            doc = conv.convert(p).document
            dt = time.perf_counter() - t0
            open(os.path.join(out, name + ".md"), "w", encoding="utf-8").write(doc.export_to_markdown())
            tabs = [table_rows(t, doc) for t in doc.tables]
            json.dump(tabs, open(os.path.join(out, name + "_tables.json"), "w", encoding="utf-8"), ensure_ascii=False)
            rec = {"id": name, "seconds": dt, "tables": len(tabs), "pictures": len(getattr(doc, "pictures", []) or [])}
        except Exception as e:
            rec = {"id": name, "error": repr(e)}
        open(os.path.join(out, "timings.jsonl"), "a", encoding="utf-8").write(json.dumps(rec) + "\n")
        print(f"[{k}/{len(pdfs)}] {name}: {rec.get('seconds', 'ERROR')}", flush=True)

if __name__ == "__main__":
    if len(sys.argv) < 3: sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2])
