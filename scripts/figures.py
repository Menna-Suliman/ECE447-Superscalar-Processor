"""Optional figure refresh after a regression. Needs matplotlib and PyMuPDF."""
from pathlib import Path
import re,csv,fitz,matplotlib.pyplot as plt
root=Path(__file__).resolve().parents[1]
for i,s in enumerate(re.findall('<svg.*?</svg>',(root/'results/evidence.html').read_text(encoding='utf8')),1):
    s=s.replace('<svg ','<svg xmlns="http://www.w3.org/2000/svg" font-size="16" font-family="monospace" ')
    doc=fitz.open(stream=s.encode(),filetype='svg')
    doc[0].get_pixmap(matrix=fitz.Matrix(2,2)).save(str(root/f'docs/S{i}.png'))
data={(r['test'],r['policy']):int(r['cycles']) for r in csv.DictReader((root/'results/metrics.csv').open())}
for n,tests,labels,series,names in [
    (1,['array1','array2','array4'],['Plain','Unroll by 2','Unroll by 4'],list('SABC'),['Scalar','A','B','C']),
    (2,['dependency','renaming','bubble','d_independent'],['Dependency','Renaming','Bubble pass','Independent'],['C4','C','C16'],['4 entries','8 entries','16 entries'])]:
    fig,ax=plt.subplots(figsize=(8.4,3.0),layout='constrained')
    dx=.8/len(series)
    for j,p in enumerate(series):
        bars=ax.bar([i-.4+dx*(j+.5) for i in range(len(tests))],[data[t,p] for t in tests],width=dx*.92,color=['#173c55','#80a4b6','#cb702c','#08786d'][j],label=names[j])
        ax.bar_label(bars,padding=2,fontsize=9)
    ax.set_xticks(range(len(tests)),labels)
    ax.set_ylabel('Cycles');ax.set_ylim(0,ax.get_ylim()[1]*1.12)
    ax.spines[['right','top']].set_visible(False)
    ax.legend(loc='lower center',bbox_to_anchor=(.5,1),ncol=4,frameon=False)
    fig.savefig(root/f'docs/chart{n}.png',dpi=190)
