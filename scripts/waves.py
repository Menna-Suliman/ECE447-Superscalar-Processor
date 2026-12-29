"""Render sampled rising-edge values from the testbench VCD, offline."""
from pathlib import Path
import csv
groups=[
('S1','Scalar load-use interlock','d_load_use_S','load_use issue0 ip0 wb we waddr wdata ret0 rp0',3),
('S2','Dual issue on the dependency program','dependency_A','issue0 ip0 unit0 issue1 ip1 unit1 ret0 rp0 ret1 rp1',3),
('S3','Completion in program order','d_completion_A','finish0 fp0 finish1 fp1 issue0 ip0 ret0 rp0 ret1 rp1',4),
('S4','Out-of-order completion','d_completion_B','finish0 fp0 finish1 fp1 issue0 ip0 ret0 rp0 ret1 rp1',4),
('S5','Out-of-order issue without renaming','renaming_U','issue0 ip0 tag0 issue1 ip1 tag1 ret0 rp0 ret1 rp1',4),
('S6','Out-of-order issue with renaming','renaming_C','issue0 ip0 tag0 issue1 ip1 tag1 ret0 rp0 ret1 rp1',4),
('S7','Taken branch and wrong-path squash','d_taken_C','blocked redirect valid fetch issue0 ip0 ret0 rp0 we',4)]
def sample(path,signals):
    scope=[]; ids={}; values={}; samples=[]; widths={}
    # Use values just before the clock edge. VCD has a 1 ps timescale.
    for line in path.read_text().splitlines():
        p=line.split()
        if not p: continue
        if p[0]=='$scope': scope.append(p[2])
        elif p[0]=='$upscope': scope.pop()
        elif p[0]=='$var' and scope==['check','dut'] and p[4] in signals:
            ids[p[3]]=p[4]; widths[p[4]]=int(p[2])
        elif line[0]=='#' and int(line[1:])>=25000 and int(line[1:])%10000==5000:
            samples.append(values.copy())
        elif line[0] in 'b01xz':
            val,ident=(p[0][1:],p[1]) if line[0]=='b' else (line[0],line[1:])
            if ident in ids: values[ids[ident]]=int(val,2) if set(val)<={'0','1'} else 'X'
    assert set(signals)==set(widths) and len(samples)>0, (path,widths)
    return samples,widths
def render(out):
    html="""<!doctype html><meta charset="utf-8"><title>ECE447 simulation evidence</title>
<style>body{font:17px Arial;background:#edf2f6;color:#132e44;max-width:1140px;margin:25px auto;padding:0 15px}
section{padding:24px 30px;background:white;margin:26px 0;break-inside:avoid}h2{margin:0 0 6px}p{margin:5px 0 15px}
svg{width:100%;font:16px monospace}a{margin-right:18px;color:#07645c}table{border-collapse:collapse;width:100%}th,td{padding:9px;text-align:right;border-bottom:1px solid #d8e7ef}th{background:#15364b;color:white}</style>
<h1>ECE447 simulation evidence</h1><p>Signals sampled immediately before each rising edge. The blue column marks a cycle of interest. Read each PC and tag only when its enable is high.</p>"""
    html+=''.join(f'<a href="#{g[0]}">{g[0]}</a>' for g in groups if (out/(g[2]+'.vcd')).exists())+'<a href="#S8">S8</a>'
    for num,title,key,ss,focus in groups:
        path=out/(key+'.vcd')
        if not path.exists(): continue
        sig=ss.split(); rows,width=sample(path,sig)
        assert len(rows)==len(list(csv.DictReader(path.with_suffix('.csv').open())))
        n=len(rows); dx=900/n; h=70+len(sig)*34
        html+=f'<section id="{num}"><h2>{num} &nbsp; {title}</h2><p>{key}.vcd &nbsp; / &nbsp; Unsigned decimal &nbsp; / &nbsp; 10 ns clock</p><svg viewBox="0 0 1050 {h}">'
        html+=f'<rect x="{138+(focus-1)*dx}" y="0" width="{dx}" height="{h}" fill="#d7eefb"/>'
        for j,v in enumerate(['Cycle','Edge (ns)']+sig):
            y=18+34*j
            html+=f'<text x="3" y="{y}" fill="#15364b">{v}</text>'
            for i,r in enumerate(rows):
                x=138+i*dx; val=i+1 if j==0 else (25+i*10 if j==1 else r[v])
                html+=f'<path d="M{x} {y-17}v34" stroke="#c6d5df"/>'
                if j>=2 and width[v]==1:
                    level=y+6-18*val; prev=y+6-18*rows[i-1][v] if i else level
                    html+=f'<path fill="none" stroke="#04766e" stroke-width="2.4" d="M{x} {prev}V{level}h{dx}"/>'
                else:
                    if j>=2: html+=f'<path fill="none" stroke="#799bae" d="M{x} {y-5}l5 -12h{dx-10}l5 12 -5 12h{-dx+10}Z"/>'
                    html+=f'<text x="{x+dx/2}" y="{y}" fill="#183751" text-anchor="middle">{val}</text>'
        html+='</svg></section>'
    rows=list(csv.DictReader((out/'metrics.csv').open()))
    html+=f'<section id="S8"><h2>S8 &nbsp; Regression results</h2><p>{len(rows)} checked simulations passed. Selected cycle counts include HALT.</p><table><tr><th>Program<th>Scalar<th>A<th>B<th>C<th>C speedup'
    for name in ['dependency','renaming','bubble','array1','array2','array4','d_independent']:
        d={r['policy']:r for r in rows if r['test']==name}
        if d: html+=f'<tr><td>{name}'+''.join('<td>'+d[p]['cycles'] for p in 'SABC')+f"<td>{float(d['C']['speedup']):.3f}×"
    html+='</table></section>'
    (out/'evidence.html').write_text(html,encoding='utf-8')
if __name__=='__main__': render(Path(__file__).resolve().parents[1]/'results')
