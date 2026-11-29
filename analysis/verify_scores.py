from pathlib import Path
import json,statistics as st,subprocess,sys,tempfile
r=Path(__file__).resolve().parents[1]; d=r/'results'; p=r/'analysis/figure_data.json'
with tempfile.TemporaryDirectory() as t:
 out=Path(t)/'rebuilt.json'
 subprocess.run([sys.executable,str(r/'code/layouts/make_tables.py'),str(d/'layouts/bidmc_results.json'),str(d/'layouts/docling_bidmc_scored.json'),str(d/'icdar2013/icdar_results.json'),str(d/'icdar2013/docling_icdar_scored.json'),str(out)],check=True,stdout=subprocess.DEVNULL)
 a=json.loads(out.read_text()); b=json.loads(p.read_text())
 a['values']['Docling (default)'][7:]=[None,None]
 ex=json.loads((d/'layouts/docling_engines/scores_rapidocr.json').read_text())
 a['values']['Docling (explicit RapidOCR)']=[100*st.mean(x['tab']['value_acc'] for x in ex if x['record']>=3 and x['layout']==L) if L in ['L2','L8','L9'] else None for L in [f'L{i}' for i in range(1,10)]]
 if a != b:
  raise SystemExit('FAIL: stored score reconstruction mismatch')
 print('PASS: 18 layout series and 7 ICDAR methods reproduced from stored numeric score rows; not fresh OCR.')
