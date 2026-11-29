"""Rerun original Tesseract routines using archived traineddata; write each PDF result separately."""
import os,sys,json,ast,re,time,concurrent.futures,collections
from pathlib import Path
ROOT=Path(sys.argv[1]).resolve(); OUT=Path(sys.argv[2]).resolve(); OUT.mkdir(parents=True,exist_ok=True)
os.environ['OMP_THREAD_LIMIT']='1'; os.environ['TESSDATA_DIR']=str(ROOT/'environment/tessdata'); sys.path.insert(0,str(ROOT/'code/layouts'))
import cv2, numpy as np, pytesseract
from PIL import Image
from pdf2image import convert_from_path
import scoring_layouts as E
cv2.setNumThreads(1)
for name,funcs in [('scan_tesseract_deskew.py',{'delines','deskew'}),('score_real_scans.py',{'skew_angle','rotate'})]:
 p=ROOT/'code/layouts'/name; tree=ast.parse(p.read_text()); nodes=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in funcs]; exec(compile(ast.Module(body=nodes,type_ignores=[]),str(p),'exec'))
TD=f'--tessdata-dir "{os.environ["TESSDATA_DIR"]}"'
def triplets(rows,g):
 block=None; out=[]; keys=['HR','PULSE','RESP','SpO2']; labels=g['row_labels']
 for row in rows:
  c=[E.cell(x) for x in row]; ntime=sum(bool(E.TIME.match(x)) for x in c); li,pos=E._label(row,labels)
  if ntime>=2 and li==0: block=c[pos:]; continue
  if ntime==1:
   i=next(k for k,x in enumerate(c) if E.TIME.match(x)); out.extend((c[i],key,val) for key,val in zip(keys,c[i+1:i+5]) if val); block=None; continue
  if block is not None and li is not None and li>=1:
   vals=c[pos:]
   if len(vals)==len(block): out.extend((t,keys[li-1],v) for t,v in zip(block,vals) if E.TIME.match(t) and v)
 ref=collections.Counter((r['time'],k,E.cell(r[k])) for r in g['readings'] for k in keys if E.cell(r[k])); pred=collections.Counter(out); tp=sum((ref&pred).values()); fp=sum(pred.values())-tp; fn=sum(ref.values())-tp
 return dict(triplet_tp=tp,triplet_fp=fp,triplet_fn=fn,triplet_precision=tp/(tp+fp) if tp+fp else 0,triplet_recall=tp/(tp+fn) if tp+fn else 0,triplet_f1=2*tp/(2*tp+fp+fn) if 2*tp+fp+fn else 0)
def work(item):
 kind,pdf,gt=item; g=json.loads(gt.read_text()); target=OUT/(kind+'__'+pdf.stem+'.json')
 if target.exists(): return target.name
 pages=convert_from_path(str(pdf),dpi=200); angles=[skew_angle(p,6) for p in pages] if kind=='physical' else None; records=[]
 for dsk in (False,True):
  imgs=[(rotate(p,skew_angle(p)) if kind=='physical' else deskew(p)) if dsk else p for p in pages]; t0=time.monotonic(); txt='\n'.join(pytesseract.image_to_string(delines(i,200),lang='tur' if g['language']=='tr' else 'eng',config=f'{TD} --oem 1 --psm 4') for i in imgs); rr=E.text_rows(txt); records.append(dict(kind=kind,file=pdf.name,id=g['id'],record=g['record'],layout=g['layout'],engine='tesseract',deskew=dsk,page_angles=angles,seconds=time.monotonic()-t0,**E.readings(rr,g),**E.summary_cells(rr,g),**E.text_metrics(txt,g),**triplets(rr,g),raw_text=txt))
 target.write_text(json.dumps(records,ensure_ascii=False,indent=1)); return target.name
if __name__=='__main__':
 gt=ROOT/'data/layout_reports/ground_truth'; p=ROOT/'data/layout_reports/pdf'; s=ROOT/'data/layout_reports/real_scans'; items=[]
 for f in sorted(p.glob('bidmc*_L[89].pdf')):
  if int(f.stem[5:7])>=3: items.append(('simulated',f,gt/(f.stem+'.json')))
 for f in sorted(s.glob('*.pdf')): items.append(('physical',f,gt/(re.match(r'bidmc\d\d_L\d',f.name).group()+'.json')))
 start=int(sys.argv[3]) if len(sys.argv)>3 else 0; stop=int(sys.argv[4]) if len(sys.argv)>4 else len(items)
 with concurrent.futures.ProcessPoolExecutor(max_workers=4) as ex:
  for f in concurrent.futures.as_completed([ex.submit(work,i) for i in items[start:stop]]): print(f.result(),flush=True)
