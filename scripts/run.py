"""Full regression, one command: python scripts/run.py
Uses Icarus Verilog or ModelSim, whichever is on PATH (Icarus first).
Each hardware configuration runs in its own process, side by side.
"""
import argparse,csv,os,subprocess,shutil,time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from model import prepare,OPS
root=Path(__file__).resolve().parents[1]
build=root/'build'
p=argparse.ArgumentParser()
p.add_argument('--test',help='program stem, e.g. dependency')
p.add_argument('--programs',help='directory of .asm files to run instead of programs/')
p.add_argument('--wave',action='store_true',help='save VCDs for all selected runs')
p.add_argument('--sim',choices=['icarus','modelsim'],help='default: the first one found')
p.add_argument('--jobs',type=int,default=max(1,min(8,(os.cpu_count() or 2)//2)))
args=p.parse_args()
sim=args.sim or ('icarus' if shutil.which('iverilog') else 'modelsim' if shutil.which('vsim') else None)
if not sim: raise SystemExit('Neither iverilog nor vsim is on PATH')
full=not(args.test or args.programs)
out=root/('results' if full else 'build/demo')
out.mkdir(parents=True,exist_ok=True)
tests=sorted(Path(args.programs or root/'programs').resolve().glob('*.asm'))
if args.test: tests=[t for t in tests if t.stem==args.test]
if not tests: raise SystemExit('No matching program')
# label: (policy, window, integer ALUs)
configs={'S':(-1,8,1),'A':(0,8,2),'B':(1,8,2),'C':(2,8,2),'C4':(2,4,2),'C16':(2,16,2),
         'C1i':(2,8,1),'C4i':(2,8,4),'U':(3,8,2)}
RTL=['rtl/units.v','rtl/scalar.v','rtl/superscalar.v','tb/check.v']
SHOWN=('dependency','renaming','bubble','d_completion','d_taken','d_load_use')

# Assemble once per program and run the golden model.
golden={}
for path in tests:
    work=build/path.stem;work.mkdir(parents=True,exist_ok=True)
    golden[path.stem]=prepare(path,work)
def selected(label):
    return [t.stem for t in tests if label!='U' or (t.stem=='renaming' and not args.programs)]
def rundir(label,name): return build/'run'/label/name
def waved(label,name): return args.wave or (name in SHOWN and label in 'SABCU')
def call(cmd,cwd,timeout):
    r=subprocess.run(cmd,cwd=cwd,text=True,capture_output=True,stdin=subprocess.DEVNULL,timeout=timeout)
    return r.returncode,r.stdout+r.stderr
def icarus(label,policy,w,nint):
    exe=build/(label+'.vvp')
    rc,log=call(['iverilog','-g2012','-Irtl','-s','check','-o',str(exe),*(['-DSCALAR'] if label=='S' else []),
        f'-Pcheck.POLICY={policy}',f'-Pcheck.W={w}',f'-Pcheck.NINT={nint}',*RTL],root,120)
    if rc: raise SystemExit(log)
    return {n:call(['vvp',str(exe)],rundir(label,n),45)[1] for n in selected(label)}
def modelsim(label,policy,w,nint):
    # Loading a design takes seconds, so load once per configuration and restart
    # for each program. A restart returns every register and memory to time zero.
    home=build/'run'/label;lib=home/'lib'
    if not lib.exists():
        rc,log=call(['vlib','lib'],home,60)
        if rc: raise SystemExit(log)
    rel='../../../'
    rc,log=call(['vlog','-quiet','-sv','-work','lib','+incdir+'+rel+'rtl',*(['+define+SCALAR'] if label=='S' else []),
        *(rel+f for f in RTL)],home,120)
    if rc: raise SystemExit(log)
    lines=['onbreak {resume}','onerror {quit -f -code 1}']
    for n in selected(label):
        lines+=[f'echo @@{n}','file delete trace.csv wave.vcd',
            f'foreach f [glob {n}/*.hex] {{file copy -force $f .}}','restart -force','run -all',
            f'file copy -force trace.csv {n}/trace.csv']
        # The VCD is complete once the next restart or quit closes it.
        if waved(label,n): lines+=['restart -force',f'file copy -force wave.vcd {n}/wave.vcd']
    (home/'run.do').write_text('\n'.join(lines+['quit -f'])+'\n')
    _,log=call(['vsim','-c','-quiet','-onfinish','stop','-voptargs=+acc','-l','run.log','-lib','lib',f'-gPOLICY={policy}',
        f'-gW={w}',f'-gNINT={nint}','check','-do','run.do'],home,900)
    return {part.split()[0]:part for part in log.split('# @@')[1:]}
def configuration(item):
    label,cfg=item
    names=selected(label)
    for n in names:
        shutil.copytree(build/n,rundir(label,n),dirs_exist_ok=True)
        for old in ('trace.csv','wave.vcd'): (rundir(label,n)/old).unlink(missing_ok=True)
        t=golden[n]
        meta=(len(t),sum(OPS[i>>27]=='STORE' for _,i,_,_ in t),int(waved(label,n)))
        (rundir(label,n)/'cfg.hex').write_text(''.join(f'{x:08x}\n' for x in meta))
    return label,(icarus if sim=='icarus' else modelsim)(label,*cfg) if names else {}

start=time.time()
with ThreadPoolExecutor(args.jobs) as pool: logs=dict(pool.map(configuration,configs.items()))
rows=[]
for label in configs:
    for name in selected(label):
        log=logs[label].get(name,'no output from the simulator')
        if 'PASS ' not in log: raise SystemExit(f'FAIL {label} {name}\n{log}')
        c,m,d,r,b,i,j,f,l,pairs=map(int,log.split('PASS ')[1].splitlines()[0].split())
        if label=='S':
            with (out/(name+'_expected.txt')).open('w') as file:
                for key in ('init','regs','ram','mem'):
                    file.write(key+' (hex, index 0 first)\n'+(build/name/(key+'.hex')).read_text())
        if waved(label,name): shutil.copyfile(rundir(label,name)/'wave.vcd',out/f'{name}_{label}.vcd')
        shutil.copyfile(rundir(label,name)/'trace.csv',out/f'{name}_{label}.csv')
        scalar=next((x['cycles'] for x in rows if x['test']==name and x['policy']=='S'),c)
        rows.append(dict(test=name,policy=label,cycles=c,commits=m,CPI=round(c/m,4),IPC=round(m/c,4),
            speedup=round(scalar/c,4),data=d,resource=r,redirect=b,int0=i,int1=j,fp=f,lsu=l,
            dual=pairs,**{key:round(100*v/c,2) for key,v in zip(('i0_pct','i1_pct','fp_pct','lsu_pct'),(i,j,f,l))}))
        if not args.programs: print(f'PASS {label:3} {name:18} {c:5} cycles  {m:4} commits  IPC={m/c:.3f}')
with (out/'metrics.csv').open('w',newline='') as file:
    writer=csv.DictWriter(file,fieldnames=rows[0]);writer.writeheader();writer.writerows(rows)
if full or args.test=='renaming' or args.wave:
    from waves import render
    render(out)
print(f'{len(rows)} checked simulations passed on {sim} in {time.time()-start:.0f} s. Output: {out}')
