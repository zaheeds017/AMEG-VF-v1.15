"""Regenerate field figures from saved CSV and JSON data. Requires matplotlib."""
from pathlib import Path
import csv,json
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.ticker import PercentFormatter
base=Path(__file__).resolve().parents[1]
data=base/'evaluation/field'
dst=base/'figures'
ink='#000000'
green='#086E70'
red='#b74027'
grey='#607385'
plt.rcParams.update({'font.size':10,'text.color':ink,'xtick.color':ink,'ytick.color':ink,
                     'axes.labelcolor':ink,'axes.spines.top':False,'axes.spines.right':False,
                     'axes.spines.left':False,'axes.spines.bottom':False,'pdf.fonttype':42})
def finish(fig,name):
    for ext in ['pdf','png']:
        fig.savefig(dst/(name+'.'+ext),dpi=220,bbox_inches='tight',pad_inches=.10)
    plt.close(fig)

def matrix():
    m=json.loads((data/'metrics.json').read_text())['groups']['all']['passage']['by_label']
    labels=['Supported','Refuted','Conflicting Evidence/Cherrypicking','Not Enough Evidence']
    vals=[]
    for k in labels:
        r=m[k]
        vals.append([r.get('Supported',0),r.get('Refuted',0),sum(r.values())-r.get('Supported',0)-r.get('Refuted',0)])
    fig,ax=plt.subplots(figsize=(5.1,2.05))
    ax.imshow(vals,cmap=LinearSegmentedColormap.from_list('blue',['#F0F5F9','#184569']),aspect='auto',vmin=0)
    ax.set_xticks(range(3),['Supported','Refuted','No decision'])
    ax.set_yticks(range(4),['Supported','Refuted','Conflicting / selective','Insufficient evidence'])
    ax.xaxis.tick_top()
    ax.tick_params(length=0,pad=7)
    for (y,x),v in np.ndenumerate(vals):
        ax.text(x,y,v,ha='center',va='center',weight='bold',color='white' if v>np.max(vals)*.63 else ink,fontsize=13)
    for i in [.5,1.5,2.5]:
        ax.axhline(i,color='white',lw=2)
        if i<2:ax.axvline(i,color='white',lw=2)
    finish(fig,'field_verdicts')

def ocr():
    def rows(f):
        with (data/f).open(encoding='utf8') as source:
            return list(csv.DictReader(source))
    saved=rows('ocr.csv')
    batches=[rows('web_ocr.csv')]+[[r for r in saved if r['profile']==p] for p in ['desktop','mobile','compressed']]
    fig,ax=plt.subplots(figsize=(5.2,1.95))
    for i,rs in enumerate(batches):
        n=sum(r['exact']=='True' for r in rs)
        ax.barh(i,12,color='#e2ebef',height=.54)
        ax.barh(i,n,color=green if i==0 else '#184569',height=.54)
        ax.text(12.25,i,f'{n} / 12',va='center',weight='bold')
    ax.set_yticks(range(4),['Publisher page','Desktop render','Mobile render','Compressed render'])
    ax.invert_yaxis()
    ax.set_xticks([])
    ax.tick_params(length=0,pad=8)
    ax.set_xlim(0,14.5)
    finish(fig,'field_ocr')

if __name__=='__main__':
    matrix()
    ocr()
