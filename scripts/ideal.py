"""Ideal full-window schedules of the dependency and renaming programs. One-cycle operations.
Conservative WAR requires a read in an earlier cycle. HALT is excluded.
"""
from model import assemble,OPS
from pathlib import Path
root=Path(__file__).resolve().parents[1]
def schedule(name,ordered,rename):
    code=assemble(root/'programs'/(name+'.asm'))[0][:-1]
    units=['Int1','Int2','FP'] if name=='dependency' else ['Int1','Int2','Int3','Int4']
    src=[]; dest=[]; deps=[]; waiting=set(range(len(code)))
    for i,x in enumerate(code):
        src.append({(x>>17)&31,(x>>12)&31}-{0})
        dest.append((x>>22)&31)
        for j in range(i):
            if dest[j] in src[i] and dest[j] not in dest[j+1:i]:
                deps.append((j,i,'RAW',dest[j]))
            if dest[i] in src[j]: deps.append((j,i,'WAR',dest[i]))
            if dest[i]==dest[j]: deps.append((j,i,'WAW',dest[i]))
    lines=[' / '.join([name,'in order' if ordered else 'out of order','renamed' if rename else 'original'])]
    for j,i,kind,r in deps: lines.append(f'{kind} I{j+1} -> I{i+1} via R{r%31}')
    lines.append('Cycle\t'+'\t'.join(units)); c=0
    while waiting:
        picks={}; c+=1
        for i in sorted(waiting):
            blocked=any(j in waiting and k==i and (kind=='RAW' or not rename) for j,k,kind,_ in deps)
            fp=OPS[code[i]>>27].startswith('F')
            u=next((u for u in units if (u=='FP')==fp and u not in picks),None)
            if blocked or u is None:
                if ordered: break
            else: picks[u]=i
        assert picks
        waiting-=set(picks.values())
        lines.append(str(c)+'\t'+'\t'.join('I'+str(picks[u]+1) if u in picks else '-' for u in units))
    return '\n'.join(lines)
if __name__=='__main__':
    print('\n\n'.join(schedule(*p) for p in [('dependency',1,0),('dependency',0,0),('renaming',0,0),('renaming',0,1)]))
