import sys,json,csv,hashlib,importlib.metadata as md,concurrent.futures as cf
from pathlib import Path
from pypdf import PdfReader
from pdfminer.high_level import extract_text
from pdfminer.layout import LAParams
import pdfplumber, pymupdf
ROOT=Path(sys.argv[1]); OUT=Path(sys.argv[2]); OUT.mkdir(parents=True,exist_ok=True); (OUT/'predictions').mkdir(exist_ok=True)
sys.path.insert(0,str(ROOT/'code/layouts')); import scoring_layouts as E
GT=ROOT/'data/layout_reports/ground_truth'; PDF=ROOT/'data/layout_reports/pdf'
archive=json.loads((ROOT/'results/layouts/bidmc_results.json').read_text()); lookup={(x['id'],x['library'],x['cfg']):x for x in archive if x['task']=='text'}
def plumb(p):
    with pdfplumber.open(p) as d:return '\n'.join(pg.extract_text() or '' for pg in d.pages)
def mup(p,sort):
    with pymupdf.open(p) as d:return '\n'.join(pg.get_text(sort=sort) for pg in d)
def run(p):
    fns=[('pypdf','D',lambda:'\n'.join(pg.extract_text() or '' for pg in PdfReader(p).pages)),('pdfminer.six','D',lambda:extract_text(p)),('pdfminer.six','T',lambda:extract_text(p,laparams=LAParams(char_margin=30))),('pdfplumber','D',lambda:plumb(p)),('PyMuPDF','D',lambda:mup(p,False)),('PyMuPDF','T',lambda:mup(p,True))]
    preds=[]
    for lib,cfg,fn in fns:
        try: text=fn();err=None
        except Exception as e: text='';err=repr(e)
        f=OUT/'predictions'/f'{p.stem}__{lib}_{cfg}.txt';f.write_text(text,encoding='utf8');preds.append((lib,cfg,f,err))
    g=json.loads((GT/(p.stem+'.json')).read_text()); rows=[]
    for lib,cfg,f,err in preds:
        t=f.read_text();r=E.readings(E.text_rows(t),g);m=E.text_metrics(t,g);a=lookup[(p.stem,lib,cfg)];rows.append(dict(id=p.stem,layout=g['layout'],library=lib,cfg=cfg,error=err,archived_values=a['values_ok'],fresh_values=r['values_ok'],match=r['values_ok']==a['values_ok'] and not err,archived_token_f1=a['f1'],fresh_token_f1=m['f1'],token_match=abs(m['f1']-a['f1'])<1e-12 and not err,sha256=hashlib.sha256(f.read_bytes()).hexdigest()))
    return rows
if __name__=='__main__':
    files=sorted(p for p in PDF.glob('*.pdf') if (p.stem,'pypdf','D') in lookup);print('test PDFs',len(files),flush=True)
    with cf.ProcessPoolExecutor(max_workers=4) as ex: results=[r for group in ex.map(run,files) for r in group]
    with (OUT/'FRESH_TEXT_PARSER_COMPARISON.csv').open('w') as f:w=csv.DictWriter(f,fieldnames=list(results[0]));w.writeheader();w.writerows(results)
    versions={p:md.version(p) for p in ['pypdf','pdfminer.six','pdfplumber','PyMuPDF']};print(versions);print('matches',sum(x['match'] for x in results),'token',sum(x['token_match'] for x in results),'total',len(results),'errors',sum(bool(x['error']) for x in results));(OUT/'environment.json').write_text(json.dumps(versions,indent=2))
