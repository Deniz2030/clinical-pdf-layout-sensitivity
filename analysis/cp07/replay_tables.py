import sys,json,csv,hashlib,concurrent.futures as cf
from pathlib import Path
import pdfplumber,pymupdf
ROOT=Path(sys.argv[1]); OUT=Path(sys.argv[2]);(OUT/'table_predictions').mkdir(exist_ok=True)
sys.path.insert(0,str(ROOT/'code/layouts'));import scoring_layouts as E
GT=ROOT/'data/layout_reports/ground_truth';PDF=ROOT/'data/layout_reports/pdf'
a=json.loads((ROOT/'results/layouts/bidmc_results.json').read_text());lookup={(x['id'],x['library'],x['cfg']):x for x in a if x['task']=='tables'}
def plumb(p,text):
    with pdfplumber.open(p) as pdf:return [t for pg in pdf.pages for t in pg.extract_tables(table_settings={'vertical_strategy':'text','horizontal_strategy':'text'} if text else {})]
def mup(p):
    with pymupdf.open(p) as d:return [t.extract() for pg in d for t in pg.find_tables().tables]
def run(p):
    preds=[]
    for lib,cfg,fn in [('pdfplumber','D',lambda:plumb(p,False)),('pdfplumber','X',lambda:plumb(p,True)),('PyMuPDF','D',lambda:mup(p))]:
        try:t=fn();err=None
        except Exception as e:t=[];err=repr(e)
        f=OUT/'table_predictions'/f'{p.stem}__{lib}_{cfg}.json';f.write_text(json.dumps(t,ensure_ascii=False));preds.append((lib,cfg,f,err))
    g=json.loads((GT/(p.stem+'.json')).read_text());rows=[]
    for lib,cfg,f,err in preds:
        t=json.loads(f.read_text());r=E.readings([row for tb in t for row in tb],g);a=lookup[p.stem,lib,cfg];rows.append(dict(id=p.stem,library=lib,cfg=cfg,error=err,archived_values=a['values_ok'],fresh_values=r['values_ok'],match=r['values_ok']==a['values_ok'] and not err,archived_tables=a['n_tables'],fresh_tables=len(t),table_match=len(t)==a['n_tables'] and not err,sha256=hashlib.sha256(f.read_bytes()).hexdigest()))
    return rows
if __name__=='__main__':
    files=sorted(p for p in PDF.glob('*.pdf') if (p.stem,'pdfplumber','D') in lookup);print('PDFs',len(files),flush=True)
    with cf.ProcessPoolExecutor(max_workers=6) as ex:results=[r for group in ex.map(run,files) for r in group]
    with (OUT/'FRESH_RULE_TABLE_COMPARISON.csv').open('w') as f:w=csv.DictWriter(f,fieldnames=list(results[0]));w.writeheader();w.writerows(results)
    print('matches',sum(x['match'] for x in results),'table count matches',sum(x['table_match'] for x in results),'total',len(results),'errors',sum(bool(x['error']) for x in results))
