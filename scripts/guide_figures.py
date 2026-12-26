"""Two figures for the project guide, generated from the recorded policy comparisons."""
from pathlib import Path
import json
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

root=Path(__file__).resolve().parents[1]
def load(name):
    return json.loads((root/'publication'/f'{name}.json').read_text())
def finish(fig,name):
    for ext in ['pdf','png']:
        fig.savefig(root/'figures'/f'{name}.{ext}',dpi=240,bbox_inches='tight',pad_inches=.05)
    plt.close(fig)

plt.rcParams.update({'pdf.fonttype':42, 'font.family':'DejaVu Sans', 'font.size':10,
                     'axes.spines.right':False,'axes.spines.top':False,
                     'axes.spines.left':False,'axes.spines.bottom':False})
navy,teal,copper,slate='#193B5A','#086E70','#AC4C2D','#6C89A1'
av=load('statistics')
cf=load('climate_statistics')
a=av['adaptive']
missing=load('components')['retrieval']['zero_pair_clear']
vals=[missing,a['n']-missing-a['decisions'],a['correct'],a['wrong']]
assert sum(vals)==427
fig,ax=plt.subplots(figsize=(7.1,1.49))
for i,(v,col) in enumerate(zip(vals,[slate,navy,teal,copper])):
    ax.barh(i,260,height=.48,color='#EFF3F6')
    ax.barh(i,v,height=.48,color=col)
    ax.text(294,i,f'{v}',ha='right',va='center',weight='bold',fontsize=11)
    ax.text(334,i,f'{v/sum(vals):.1%}',ha='right',va='center',fontsize=10)
ax.set_yticks(range(4),['No matching passage','Matched, no verdict','Correct verdict','Incorrect verdict'])
ax.set_xlim(0,336)
ax.set_ylim(3.48,-.48)
ax.set_xticks([])
ax.tick_params(length=0,pad=10)
finish(fig,'news_outcomes')

fig,ax=plt.subplots(figsize=(7.1,2.04))
for j,(name,d) in enumerate([('AVeriTeC',av),('CLIMATE-FEVER',cf)]):
    for i,(key,shade) in enumerate([('raw',slate),('adaptive',navy)]):
        r=d[key]
        value=r['correct']-2*r['wrong']
        y=j*2.45+i
        ax.barh(y,value,height=.63,color=shade)
        ax.text(value+(1.4 if value>=0 else -1.4),y,str(value).replace('-','−'),fontsize=11,ha='left' if value>=0 else 'right',va='center',weight='bold')
        ax.text(-16,y,name if i==0 else '',fontsize=10,ha='right',va='center',weight='bold')
ax.axvline(0,color='#333333',lw=.7)
ax.set_xlim(-16,68)
ax.set_ylim(4.1,-.56)
ax.set_xticks([0,15,30,45,60])
ax.set_yticks([])
ax.tick_params(length=0)
ax.set_axisbelow(True)
ax.grid(axis='x',lw=.5,color='#D3DEE7')
ax.set_xlabel('Illustrative value in points')
from matplotlib.patches import Patch
ax.legend(handles=[Patch(color=slate,label='Highest model score'),Patch(color=navy,label='Adaptive cutoff')],frameon=False,ncol=2,loc='lower center',bbox_to_anchor=(.48,.96))
finish(fig,'review_cost')
