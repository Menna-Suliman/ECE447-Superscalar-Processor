"""Functional coverage from the recorded cycle traces: python scripts/coverage.py
Reads results/*_{A,B,C}.csv after a full run. An empty bin is an error, except
where the policy forbids the event. Those bins must be empty.
"""
import csv
from collections import Counter
from pathlib import Path
from model import assemble,execute,OPS
root=Path(__file__).resolve().parents[1]
BRANCH=('BEQ','BGEZ','BLE','BLT')
UNIT=['INT','INT','FP','LSU']
ops=Counter();branches=Counter();bins={p:Counter() for p in 'ABC'}
for path in sorted((root/'programs').glob('*.asm')):
    trace=execute(*assemble(path))
    order=[t[0] for t in trace]
    for n,(pc,ins,_,_) in enumerate(trace):
        op=OPS[ins>>27];ops[op]+=1
        if op in BRANCH: branches[op,'taken' if order[n+1]!=pc+1 else 'not taken']+=1
    for p in 'ABC':
        b=bins[p];issued=[];finished=[]
        for row in csv.DictReader((root/f'results/{path.stem}_{p}.csv').open()):
            r={k:int(v) for k,v in row.items()}
            for k in ('raw','war','waw'): b['decode pair '+k.upper()]+=r[k]
            for k,name in ((1,'data stall'),(2,'resource stall'),(3,'redirect')): b[name]+=r['stall']==k
            i=[r[k] for k in ('issue0','issue1') if r[k]!=999];issued+=i
            f=[r[k] for k in ('complete0','complete1') if r[k]!=999];finished+=f
            if len(i)==2: b['dual issue '+'+'.join(sorted((UNIT[r['unit0']],UNIT[r['unit1']])))]+=1
            b['dual completion']+=len(f)==2
            b['dual commit']+=r['commit1']!=999
        # Positions where the PC sequence departs from program order.
        b['out-of-order issue']+=sum(x!=y for x,y in zip(issued,order))
        b['out-of-order completion']+=sum(x!=y for x,y in zip(finished,order))
missing=[o for o in OPS if not ops[o]]
missing+=[f'{o} {d}' for o in BRANCH for d in ('taken','not taken') if not branches[o,d]]
print('Opcodes executed: %d of %d'%(sum(ops[o]>0 for o in OPS),len(OPS)))
print('Branch directions: %d of %d'%(len(branches),2*len(BRANCH)))
print(f"{'Event':28}{'A':>8}{'B':>8}{'C':>8}")
forbidden={('out-of-order issue','A'),('out-of-order issue','B'),('out-of-order completion','A')}
for e in ['decode pair RAW','decode pair WAR','decode pair WAW','data stall','resource stall','redirect',
          'dual issue INT+INT','dual issue FP+INT','dual issue INT+LSU','dual issue FP+LSU',
          'dual completion','dual commit','out-of-order issue','out-of-order completion']:
    print(f'{e:28}'+''.join(f'{bins[p][e]:8}' for p in 'ABC'))
    for p in 'ABC':
        if (bins[p][e]>0)==((e,p) in forbidden): missing.append(f'{e} under {p}')
print('All bins as expected' if not missing else 'UNEXPECTED: '+', '.join(missing))
raise SystemExit(bool(missing))
