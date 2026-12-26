"""Recreate the offline comparison chart from saved counts."""
import json
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

root = Path(__file__).resolve().parents[1]
stats=json.loads((root/'evaluation/offline.json').read_text())
fig, axes=plt.subplots(1,2,figsize=(6.7,2.55),gridspec_kw={'width_ratios':[1,1.1]})
fig.subplots_adjust(left=.2,right=.975,bottom=.19,top=.76,wspace=.25)
for ax,title,field,high in zip(axes,['Claims decided','Correct among decisions'],['coverage','accuracy'],[20,100]):
    for i,(key,color) in enumerate(zip(['minilm','deberta','consensus'],['#2B537C','#08776B','#A24728'])):
        row=stats[key]
        y=2-i
        score=row[field]*100
        lo,hi=[v*100 for v in row[field+'_wilson']]
        ax.plot([lo,hi],[y,y],color=color,lw=1.8)
        ax.scatter([score],[y],s=40,color=color,zorder=3)
        value=f"{row['decisions']}/{row['n']}" if field=='coverage' else f"{row['correct']}/{row['decisions']}"
        ax.text(score if field=='coverage' else 76,y+.19,value,ha='center',fontsize=11,color='#162B40')
    ax.set_xlim(0,high) if field=='coverage' else ax.set_xlim(50,100)
    ax.set_ylim(-.42,2.65)
    ticks=[0,5,10,15,20] if field=='coverage' else [50,75,100]
    ax.set_xticks(ticks,[str(t)+'%' for t in ticks])
    ax.set_yticks([2,1,0],['MiniLM','DeBERTa','Dual review'] if field=='coverage' else ['']*3)
    ax.set_axisbelow(True)
    ax.grid(axis='x',color='#ccd6de',lw=.7)
    ax.spines[:].set_visible(False)
    ax.tick_params(length=0,pad=6,labelsize=11)
    ax.set_title(title,fontsize=11.5,weight='bold',pad=10)
for ext in ('png','pdf'):
    fig.savefig(root/'figures'/('offline_review.'+ext),dpi=300)
