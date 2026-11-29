"""Complete missing predictions after interrupted table run. Preserves existing output files; only missing ones executed here."""
import sys,json,csv,hashlib,concurrent.futures as cf
from pathlib import Path
import pdfplumber,pymupdf
ROOT=Path(sys.argv[1]); OUT=Path(sys.argv[2]); DEST=OUT/'table_predictions';DEST.mkdir(exist_ok=True)
sys.path.insert(0,str(ROOT/'code/layouts'));import scoring_layouts as E
GT=ROOT/'data/layout_reports/ground_truth';PDF=ROOT/'data/layout_reports/pdf'
a=json.loads((ROOT/'results/layouts/bidmc_results.json').read_text());lookup={(x['id'],x['library'],x['cfg']):x for x in a if x['task']=='tables'}
def plumb(p,text):
    with pdfplumber.open(p) as pdf:return [t for pg in pdf.pages for t in pg.extract_tables(table_settings={'vertical_strategy':'text','horizontal_strategy':'text'} if text else {})]
def mup(p):
    with pymupdf.open(p) as d:return [t.extract() for pg in d for t in pg.find_tables().tables]
def run(p):
    out=[]
    for lib,cfg,fn in [('pdfplumber','D',lambda:plumb(p,False)),('pdfplumber','X',lambda:plumb(p,True)),('PyMuPDF','D',lambda:mup(p))]:
        f=DEST/f'{p.stem}__{lib}_{cfg}.json';new=False;err=None
        if not f.exists():
            new=True
            try:t=fn()
            except Exception as e:t=[];err=repr(e)
            f.write_text(json.dumps(t,ensure_ascii=False));(DEST/f'{f.stem}.status').write_text(json.dumps({'error':err}))
        t=json.loads(f.read_text());g=json.loads((GT/f'{p.stem}.json').read_text());r=E.readings([row for tb in t for row in tb],g);a=lookup[p.stem,lib,cfg]
        status=DEST/f'{f.stem}.status';s=json.loads(status.read_text()) if status.exists() else None
        out.append(dict(id=p.stem,library=lib,cfg=cfg,execution_status='RECORDED' if s is not None else 'RECOVERED_OUTPUT_ONLY',error=s['error'] if s is not None else 'NOT_RETAINED',archived_values=a['values_ok'],fresh_values=r['values_ok'],value_match=r['values_ok']==a['values_ok'],archived_tables=a['n_tables'],fresh_tables=len(t),table_match=len(t)==a['n_tables'],sha256=hashlib.sha256(f.read_bytes()).hexdigest()))
    return out
if __name__=='__main__':
    files=sorted(p for p in PDF.glob('*.pdf') if (p.stem,'pdfplumber','D') in lookup)
    with cf.ProcessPoolExecutor(max_workers=6) as ex: rows=[r for group in ex.map(run,files) for r in group]
    with (OUT/'ALL_TABLE_OUTPUT_COMPARISON.csv').open('w') as f:w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    print('total',len(rows),'values',sum(x['value_match'] for x in rows),'table counts',sum(x['table_match'] for x in rows),'new execution records',sum(x['execution_status']=='RECORDED' for x in rows))
