"""Render direct counts from scripts.retrieval_audit with Matplotlib."""
import csv
import matplotlib.pyplot as plt
from pathlib import Path


def main():
    with Path('evaluation/retrieval.csv').open() as source:
        cases=list(csv.DictReader(source))
    fig,ax=plt.subplots(figsize=(9,3.35))
    fig.subplots_adjust(left=.19,right=.96,top=.8,bottom=.18)
    fig.text(.027,.89,'Where did the target answer appear?',size=15,weight='bold',color='#142e44')
    for y,(key,title) in enumerate([('lexical','Keywords'),('semantic','MiniLM'),('hybrid','Combined')]):
        ranks=[float(row[key]) for row in cases]
        for i,(limit,c) in enumerate([(1,'#156e67'),(5,'#436b9b')]):
            n=sum(x<=limit for x in ranks)
            pos=y+(i-.5)*.31
            ax.barh(pos,n,.25,color=c,label=['First','Within five'][i] if y==0 else None)
            ax.text(n+6,pos,str(n),va='center',size=11,weight='bold',color=c)
    ax.set_xlim(0,len(cases))
    ax.set_yticks([0,1,2],['Keywords','MiniLM','Combined'])
    ax.tick_params(length=0,labelsize=11,pad=6)
    ax.invert_yaxis()
    ax.set_axisbelow(True)
    ax.grid(axis='x',color='#e1e6ec')
    ax.spines[:].set_visible(False)
    ax.legend(loc='upper right',bbox_to_anchor=(1.03,1.34),ncol=2,frameon=False)
    fig.text(.027,.022,'AVeriTeC development set   /   500 claims   /   496 distinct candidate passages',size=10,color='#344d62')
    for ext in ['png','pdf']:
        fig.savefig('figures/retrieval.'+ext,dpi=200)


if __name__=='__main__':
    main()
