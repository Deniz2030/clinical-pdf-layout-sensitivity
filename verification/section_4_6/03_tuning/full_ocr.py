"""Independent full-page Tesseract check, archived functions unchanged."""
import os,sys,ast,json,time,concurrent.futures
from pathlib import Path
ROOT=Path(sys.argv[1]).resolve(); OUT=Path(sys.argv[2]).resolve(); OUT.mkdir(parents=True,exist_ok=True)
os.environ['OMP_THREAD_LIMIT']='1'; os.environ['TESSDATA_DIR']=str(ROOT/'environment/tessdata'); sys.path.insert(0,str(ROOT/'code/layouts'))
import scoring_layouts as E
import cv2,numpy as np,pytesseract,pymupdf,pdfplumber,io
from pdf2image import convert_from_path
from PIL import Image
cv2.setNumThreads(1)
TD=f'--tessdata-dir "{os.environ["TESSDATA_DIR"]}"'; LDPI=200; LPSM=4
p=ROOT/'code/layouts/bench_layouts.py'; tree=ast.parse(p.read_text()); names={'lang','_ocr','t_ocr','t_ocr_t','delines','_ocr_l','t_ocr_l','_img_ocr','routed'}
exec(compile(ast.Module(body=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in names],type_ignores=[]),str(p),'exec'))
def task(j):
 g=json.loads(j.read_text()); pdf=str(ROOT/'data/layout_reports/pdf'/(g['id']+'.pdf')); out=OUT/(g['id']+'.json'); rows=[]
 if out.exists(): rows=json.loads(out.read_text())
 completed={r['cfg'] for r in rows}
 configs=[('D',lambda:t_ocr(pdf,g)),('T',lambda:t_ocr_t(pdf,g)),('L',lambda:t_ocr_l(pdf,g))]
 if g['record']<=2: configs += [(f'tune_{d}_{s}',lambda d=d,s=s:_ocr_l(pdf,g,d,s)) for d,s in [(200,6),(300,4),(300,6)]]
 for cfg,fn in configs:
  if cfg in completed: continue
  t=time.monotonic(); txt=fn(); r=E.text_rows(txt); rows.append(dict(id=g['id'],record=g['record'],layout=g['layout'],cfg=cfg,seconds=time.monotonic()-t,**E.readings(r,g),**E.text_metrics(txt,g),raw_text=txt))
  # write atomically after each completed configuration to retain partial evidence
  tmp=out.with_suffix('.tmp'); tmp.write_text(json.dumps(rows,ensure_ascii=False)); tmp.replace(out)
 return out.name
if __name__=='__main__':
 files=sorted((ROOT/'data/layout_reports/ground_truth').glob('*.json'))
 with concurrent.futures.ProcessPoolExecutor(max_workers=4) as ex:
  for f in concurrent.futures.as_completed([ex.submit(task,j) for j in files]): print(f.result(),flush=True)
