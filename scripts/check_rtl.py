"""Optional Verilog-2005 elaboration and structural checks with Yosys."""
import subprocess,shutil
from pathlib import Path
root=Path(__file__).resolve().parents[1]
yosys=shutil.which('yosys') or shutil.which('yowasp-yosys')
if not yosys: raise SystemExit('Install yosys or yowasp-yosys for this optional check')
with (root/'results/structural.txt').open('w') as out:
    for n,p in enumerate('SABC'):
        top='scalar' if p=='S' else 'superscalar'
        param='' if n==0 else f'chparam -set POLICY {n-1} superscalar; '
        cmd=f'read_verilog -Irtl rtl/units.v rtl/{top}.v; {param}hierarchy -check -top {top}; proc; opt_clean; check -assert; stat'
        run=subprocess.run([yosys,'-p',cmd],cwd=root,capture_output=True,text=True)
        if run.returncode or 'Latch inferred for' in run.stdout:
            raise SystemExit(run.stdout[-2000:]+run.stderr)
        print('PASS',p)
        print(p,cmd,file=out)
        for line in run.stdout.splitlines():
            if line.startswith(('Warning:','Found and reported','Yosys ')): print(line,file=out)
