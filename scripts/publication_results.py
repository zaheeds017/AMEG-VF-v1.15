"""Regenerate comparable binary-label tables, component checks and the paper figure."""
from collections import Counter
from scripts.policy_study import ROOT,read,stats,BINARY,POLICIES
import json,sys

base=ROOT/'evaluation'
dest=ROOT/'publication'

def audit():
    result={}
    for key in ('control','upgrade'):
        rows=read(base/(key+'.csv'))
        for r in rows:
            r['label']=r['expected']
        result[key]=stats(rows,'observed')
    assert {r['claim_id'] for r in read(base/'upgrade.csv')}=={r['claim_id'] for r in read(base/'control.csv')}
    for key in ('liar_valid','liar_test','snli_test'):
        rows=read(base/(key+'.csv'))
        correct=sum(r['gold']==r['prediction'] for r in rows)
        f1=[]
        for lab in sorted({r['gold'] for r in rows}):
            tp=sum(r['gold']==r['prediction']==lab for r in rows)
            f1.append(2*tp/(sum(r['gold']==lab for r in rows)+sum(r['prediction']==lab for r in rows)))
        result[key]=dict(n=len(rows),correct=correct,accuracy=correct/len(rows),macro_f1=sum(f1)/len(f1))
        group,part=key.split('_')
        ref=json.loads((base/(group+'.json')).read_text())
        if group=='liar':
            ref=ref[part]
        for k in ('accuracy','macro_f1','n'):
            assert abs(ref[k]-result[key][k])<1e-9
    rows=read(dest/'policies.csv')
    assert len(rows)==500
    clear=[r for r in rows if r['label'] in BINARY]
    result['retrieval']=dict(sentences=sum(int(r['parts']) for r in rows),pairs=sum(int(r['pairs']) for r in rows),
                             zero_pair_all=sum(r['pairs']=='0' for r in rows),zero_pair_clear=sum(r['pairs']=='0' for r in clear))
    result['majority_on_adaptive_subset']=sum(r['adaptive'] in BINARY and r['label']=='Refuted' for r in clear)
    (dest/'components.json').write_text(json.dumps(result,indent=2)+'\n')
    print('Component results verified from row files.')

def plot():
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    plt.rcParams.update({'font.size':10,'pdf.fonttype':42,'axes.spines.top':False,
        'axes.spines.right':False,'axes.spines.left':False,'axes.spines.bottom':False})
    fig,axes=plt.subplots(1,2,figsize=(8.3,3.55),sharey=True)
    fig.subplots_adjust(left=.16,right=.98,top=.77,bottom=.11,wspace=.14)
    series=[('AVeriTeC',-.155,'#193B5A','o','statistics'),('CLIMATE-FEVER',.155,'#AC4C2D','D','climate_statistics')]
    for ax,measure,title in zip(axes,['coverage','accuracy'],['Coverage (%)','Accuracy among decisions (%)']):
        for label,delta,col,marker,src in series:
            res=json.loads((dest/(src+'.json')).read_text())
            for i,name in enumerate(POLICIES):
                datum=res[name][measure]*100
                lo,hi=[x*100 for x in res[name][measure+'_wilson']]
                ax.plot([lo,hi],[i+delta]*2,lw=1.45,color=col)
                ax.scatter(datum,i+delta,s=23,color=col,marker=marker,zorder=3,label=label if i==0 and ax==axes[0] else None)
        ax.set_ylim(5.55,-.6)
        ax.set_xlim((0,45) if measure=='coverage' else (35,103))
        ax.set_xticks(range(0,41,10) if measure=='coverage' else range(40,101,15))
        ax.tick_params(length=0,pad=5)
        ax.set_yticks(range(6),['NLI winner','Checks only','Fixed 0.80','Fixed 0.92','Fixed 0.97','Adaptive'])
        ax.set_title(title,fontsize=11,fontweight='bold',loc='left',pad=7)
        ax.grid(axis='x',color='#dae2e6',linewidth=.7)
        ax.set_axisbelow(True)
    fig.legend(loc='upper center',ncol=2,frameon=False,bbox_to_anchor=(.54,1.01))
    for ext in ('pdf','png'):
        fig.savefig(ROOT/'figures'/('policy_intervals.'+ext),dpi=250,bbox_inches='tight')
    plt.close(fig)

if __name__=='__main__':
    audit()
    if '--check-only' not in sys.argv:
        plot()
