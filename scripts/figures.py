"""Regenerate publication figures from the saved evaluations."""
from pathlib import Path
import csv
import json
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
import numpy as np

root=Path(__file__).resolve().parents[1]
out=root/'figures'
def data(name):
    return json.loads((root/'evaluation'/f'{name}.json').read_text())


ink='#193B5A'
green='#086E70'
gold='#C89544'
red='#AC4C2D'
plt.rcParams.update({'font.size':10,'axes.spines.top':False,'axes.spines.right':False,
                     'text.color':'black','axes.labelcolor':'black','xtick.color':'black','ytick.color':'black',
                     'axes.edgecolor':'#b8cac7','font.family':'DejaVu Sans','pdf.fonttype':42})


def save(f,name):
    for ext in ['pdf','png']:
        f.savefig(out/(name+'.'+ext),dpi=210,bbox_inches='tight',pad_inches=.09)
    plt.close(f)


def matrix(counts,labels,name):
    f,ax=plt.subplots(figsize=(4.0,3.0))
    values=np.array(counts)
    ax.imshow(values/values.sum(axis=1)[:,None],cmap=LinearSegmentedColormap.from_list('teal',['#F0F5F9','#A4CDDA','#184569']),vmin=0,vmax=1,aspect='auto')
    for (i,j),v in np.ndenumerate(values):
        share=v/sum(values[i])
        ax.text(j,i,f'{v:,}\n{share:.1%}',color='white' if share>.71 else "black",ha='center',va='center',weight='bold')
    for k in range(1,len(labels)):
        ax.axhline(k-.5,lw=2.4,color='white')
        ax.axvline(k-.5,lw=2.4,color='white')
    for spine in ax.spines.values():
        spine.set_visible(False)
    ax.set_xticks(range(len(labels)),labels)
    ax.set_yticks(range(len(labels)),labels)
    ax.tick_params(length=0,pad=7)
    ax.set_xlabel('Predicted label',labelpad=9)
    ax.set_ylabel('Reference label',labelpad=6)
    save(f,name)


l=data('liar')
matrix(l['test']['confusion'],['Lower','Upper'],'liar_matrix')
f,ax=plt.subplots(figsize=(5,2.8))
for i,(field,label,color) in enumerate([('majority_accuracy','Majority class','#8298AC'),('accuracy','TF-IDF + logistic',green)]):
    bars=ax.bar(np.arange(2)+(i-.5)*.33,[l[s][field]*100 for s in ['valid','test']],width=.31,color=color,label=label)
    ax.bar_label(bars,fmt='%.2f%%',padding=3,fontsize=9)
ax.set_xticks([0,1],['Validation','Test'])
ax.set_ylim(0,80)
ax.set_ylabel('Accuracy (%)')
ax.legend(ncol=2,loc='upper center',bbox_to_anchor=(.5,1.18),frameon=False)
save(f,'screening')
demo=list(csv.DictReader(open(root/'evaluation/demo.csv',encoding='utf8')))
labels=['Supported','Refuted','Uncertain']
matrix([[sum(r['expected']==i and r['observed']==j for r in demo) for j in labels] for i in labels],labels,'demo_matrix')
f,ax=plt.subplots(figsize=(5.2,2.8))
for count,r in enumerate(demo):
    ax.bar(count+1,float(r['ms']),color=[green,red,gold][labels.index(r['observed'])],width=.8,
           label=r['observed'] if not any(q['observed']==r['observed'] for q in demo[:count]) else None)
ax.legend(frameon=False,ncol=3,loc='upper center',bbox_to_anchor=(.5,1.17),fontsize=9)
ax.set_yscale('log')
ax.set_xticks([1,5,10,15,20,25,30])
ax.set_xlabel('Example in execution order')
ax.set_ylabel('Latency (ms, log scale)')
ax.grid(axis='y',alpha=.22)
ax.set_axisbelow(True)
save(f,'latency')
if (root/'evaluation/snli.json').exists():
    n=data('snli')
    matrix(n['confusion'],['Refutes','Supports','Neutral'],'snli_matrix')
    f,ax=plt.subplots(figsize=(5,2.8))
    for i,(metric,label,color) in enumerate([('precision','Precision',ink),('recall','Recall',green),('f1-score','F1',gold)]):
        ax.bar(np.arange(3)+(i-1)*.24,[n['breakdown'][s][metric] for s in n['labels']],width=.22,color=color,label=label)
    ax.legend(frameon=False,ncol=3,loc='upper center',bbox_to_anchor=(.5,1.2))
    ax.set_xticks([0,1,2],['Refutes','Supports','Neutral'])
    ax.set_ylabel('Score')
    ax.set_ylim(0,1)
    save(f,'stance')
if (root/'evaluation/upgrade.json').exists():
    versions=[data('control'),data('upgrade')]
    matrix(versions[1]['confusion'],['Supported','Refuted','Uncertain'],'climate_matrix')
    f,ax=plt.subplots(figsize=(5.2,2.7))
    for i,(stat,label,color) in enumerate([('decisions','Decisions',ink),('correct_decided','Correct',green),('wrong_decisions','Wrong',red)]):
        vals=[v['decisions']-v['wrong_decisions'] if stat=='correct_decided' else v[stat] for v in versions]
        bars=ax.bar(np.arange(2)+(i-1)*.24,vals,width=.22,color=color,label=label)
        ax.bar_label(bars,padding=3)
    ax.set_xticks([0,1],['Release 2.0','Release 3.0'])
    ax.legend(ncol=3,loc='upper center',bbox_to_anchor=(.5,1.18),frameon=False,fontsize=8)
    ax.set_ylabel('Count out of 300 claims')
    ax.set_ylim(0,32)
    save(f,'release_comparison')
