"""Draw the verification pathways and decision counts for the paper."""
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
from pathlib import Path
import numpy as np
from scripts.judge_audit import rows,metrics,ENGINES,PATHS

NAVY='#132F46'
TEAL='#006F66'
BLUE='#305986'
BROWN='#A94728'
GOLD='#F6E7C5'
plt.rcParams.update({'font.family':'DejaVu Sans','text.color':NAVY,'font.size':11,'pdf.fonttype':42})
OUT=Path(__file__).resolve().parents[1]/'figures'


def save(fig,name):
    for ext in ['pdf','png']:
        fig.savefig(OUT/(name+'.'+ext),dpi=240,facecolor='white')
    plt.close(fig)


def workflow():
    fig,ax=plt.subplots(figsize=(6.7,5.15))
    fig.subplots_adjust(left=0,right=1,bottom=0,top=1)
    ax.set(xlim=(0,100),ylim=(0,100))
    ax.axis('off')
    def node(x,y,w,h,label,bg,ink=NAVY,size=11.5):
        ax.add_patch(FancyBboxPatch((x-w/2,y-h/2),w,h,boxstyle='round,pad=0.1,rounding_size=1.5',lw=0,fc=bg))
        ax.text(x,y,label,ha='center',va='center',color=ink,size=size,weight='bold',linespacing=1.22)
    def arrow(x,y,t,u):
        ax.annotate('',xy=(t,u),xytext=(x,y),arrowprops=dict(arrowstyle='-|>',color='#58748C',lw=1.45,mutation_scale=12))
    for x,txt in [(16,'Text, URL or PDF\nSelect a claim'),(50,'Screenshot\nRead with OCR'),(84,'Audio or video\nTranscribe speech')]:
        node(x,91,31.3,15,txt,'#E6EFF8',size=11.1)
        arrow(x,83.5,max(16,min(x,84)),78.4)
    node(50,71,99,14.2,'Review the wording and language\nTranslate into English when needed',NAVY,'white',12.4)
    arrow(31,64,31,58)
    node(31,50,61,15,'Rank and inspect passages\nCheck source, date and attribution','#DDF0ED',TEAL)
    arrow(31,42.5,31,36)
    node(31,28,61,15,'Compare each passage with the claim\nApply context and conflict checks','#DDF0ED',TEAL)
    arrow(31,20.5,31,14)
    node(31,7,61,12,'Supported  /  Refuted  /  Uncertain',TEAL,'white',11.7)
    node(82,50,35,15,'Photo or frame\nReview separately',GOLD)
    arrow(82,42.5,82,36)
    node(82,26,35,19,'Caption similarity\nCredentials\nFace model',GOLD)
    ax.text(82,7,'Context only\nNo verdict vote',ha='center',va='center',color=BROWN,weight='bold',size=11.5)
    save(fig,'input_paths')


def judges():
    fig,axes=plt.subplots(1,2,figsize=(7.2,2.96))
    fig.subplots_adjust(top=.76,left=.208,right=.96,bottom=.2,wspace=.38)
    data=[metrics(rows('offline'),k) for k in ENGINES]
    for col,(measure,label,limit) in enumerate([('coverage','Coverage',30),('accuracy','Decision accuracy',100)]):
        ax=axes[col]
        ax.set_xlim(0,limit)
        ax.set_ylim(2.45,-.66)
        ax.set_yticks([0,1,2],['MiniLM','DeBERTa','Dual review'] if not col else ['']*3)
        ax.tick_params(length=0,pad=5,labelsize=11.2,colors=NAVY)
        ax.set_xticks([0,limit/2,limit],[str(int(x))+'%' for x in (0,limit/2,limit)])
        ax.grid(axis='x',color='#d8e1e4')
        ax.set_axisbelow(True)
        ax.spines[:].set_visible(False)
        ax.set_title(label,weight='bold',size=12.5,loc='left',pad=10)
        for i,d in enumerate(data):
            c=TEAL if not col else BLUE
            a,b=[v*100 for v in d[measure+'_interval']]
            ax.plot([a,b],[i,i],color=c,lw=3)
            ax.scatter(d[measure]*100,i,s=69,color=c,edgecolor='white',linewidth=1.2,zorder=4)
            tag=f"{d['decisions']}/427" if not col else f"{d['correct']}/{d['decisions']}"
            ax.text(0 if col else 29.9,i,tag,color=NAVY,ha='left' if col else 'right',va='center',size=10.8,weight='bold')
    save(fig,'judge_intervals')


def paired():
    data=rows('paired_inputs')
    if len(data)!=450:
        return
    names=['English · auto','Spanish · auto','Hindi · auto','Hindi · fixed','Hindi · OCR']
    fig,ax=plt.subplots(figsize=(7.4,3.55))
    fig.subplots_adjust(left=.258,right=.965,top=.78,bottom=.17)
    ax.set(xlim=(0,60),ylim=(4.58,-.7))
    for i,k in enumerate(PATHS):
        d=metrics([r for r in data if r['route']==k],'deberta')
        left=0
        for j,(key,name,color) in enumerate([('correct','Correct',TEAL),('wrong','Wrong',BROWN),('withheld','No verdict','#DFE7ED')]):
            width=d[key]
            ax.barh(i,width,left=left,height=.66,color=color,label=name if i==0 else None)
            if width:
                ax.text(left+width/2,i,str(width),ha='center',va='center',color='white' if j<2 else NAVY,weight='bold',size=10 if width<3 else 11.3)
            left+=width
    ax.set_yticks(range(5),names)
    ax.set_xticks([0,15,30,45,60])
    ax.tick_params(length=0,pad=6,labelsize=11.7,colors=NAVY)
    ax.spines[:].set_visible(False)
    ax.legend(loc='upper center',bbox_to_anchor=(.45,1.34),frameon=False,ncol=3,handlelength=1.3,columnspacing=1.5)
    save(fig,'paired_verdicts')


if __name__=='__main__':
    workflow()
    judges()
    paired()
