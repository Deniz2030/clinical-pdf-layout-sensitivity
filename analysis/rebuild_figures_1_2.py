import pathlib, json, subprocess, sys, numpy as np, matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from PIL import Image
import fitz
from pathlib import Path
root=Path(sys.argv[1]); out=Path(sys.argv[2]); out.mkdir(exist_ok=True,parents=True)
r=root/'results'; s=out/'figure_data.json'
subprocess.run([sys.executable,str(root/'code/layouts/make_tables.py'),str(r/'layouts/bidmc_results.json'),str(r/'layouts/docling_bidmc_scored.json'),str(r/'icdar2013/icdar_results.json'),str(r/'icdar2013/docling_icdar_scored.json'),str(s)],check=True)
d=json.loads(s.read_text()); import statistics as st
explicit=json.loads((r/'layouts/docling_engines/scores_rapidocr.json').read_text()); d['values']['Docling (default)'][7:]=[None,None]; d['values']['Docling (explicit RapidOCR)']=[100*st.mean(x['tab']['value_acc'] for x in explicit if x['record']>=3 and x['layout']==L) if L in ['L2','L8','L9'] else None for L in [f'L{i}' for i in range(1,10)]]; s.write_text(json.dumps(d,indent=2)); plt.rcParams.update({'font.family':'DejaVu Sans','font.size':8.5,'axes.titlesize':9,'axes.labelsize':9})
def save(fig,n):
 fig.savefig(out/f'Fig{n}.png',dpi=600,facecolor='white'); fig.savefig(out/f'Fig{n}.pdf',facecolor='white'); Image.open(out/f'Fig{n}.png').convert('RGB').save(out/f'Fig{n}.tif',compression='tiff_lzw',dpi=(600,600)); plt.close(fig)
labels=list(d['values']); a=np.array(list(d['values'].values()),dtype=float); fig,ax=plt.subplots(figsize=(7.4,6.3)); fig.subplots_adjust(left=.43,right=.96,top=.92,bottom=.11); im=ax.imshow(a,cmap='YlGnBu',vmin=0,vmax=100,aspect='auto'); ax.set_xticks(range(9),[f'L{i}' for i in range(1,10)]); ax.set_yticks(range(len(labels)),labels); ax.tick_params(length=0); ax.xaxis.tick_top();
for i in range(a.shape[0]):
 for j in range(a.shape[1]): ax.text(j,i,f'{a[i,j]:.1f}' if np.isfinite(a[i,j]) else '—',ha='center',va='center',fontsize=7.2,color='white' if a[i,j]>65 else '#16232c')
fig.colorbar(im,ax=ax,orientation='horizontal',fraction=.05,pad=.05,label='Time-aligned value accuracy (%)'); save(fig,1)
rows=d['icdar']; fig,ax=plt.subplots(figsize=(7.4,3.8)); fig.subplots_adjust(left=.34,right=.96,bottom=.18,top=.94); y=np.arange(len(rows)); cols=['#577590','#90be6d','#f9844a'];
for i,key in enumerate(['Precision','Recall','F1']): ax.barh(y+(i-1)*.23,[r[1][i] for r in rows],height=.21,label=key,color=cols[i]);
ax.set_yticks(y,[r[0] for r in rows]); ax.invert_yaxis(); ax.set_xlim(0,100); ax.set_xlabel('Document-mean adjacency score (%)'); ax.legend(loc='lower right',ncol=1,fontsize=8); ax.grid(axis='x',alpha=.2); save(fig,2)
