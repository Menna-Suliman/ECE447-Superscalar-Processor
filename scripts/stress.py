"""Extra random programs, checked like the regression: python scripts/stress.py [count] [seed]
Harder than random00-09: few registers (dense RAW/WAR/WAW), counted backward
loops, forward branches of several lengths, jumps, computed addresses that
alias, and FP loads and stores. Files go to build/stress, not to programs/.
"""
import random,shutil,struct,subprocess,sys
from pathlib import Path
root=Path(__file__).resolve().parents[1]
count=int(sys.argv[1]) if len(sys.argv)>1 else 20
first=int(sys.argv[2]) if len(sys.argv)>2 else 1
out=root/'build/stress'
if out.exists(): shutil.rmtree(out)
out.mkdir(parents=True)
def bits(x): return '0x'+struct.pack('>f',x).hex()
def program(rng):
    nr=rng.choice([3,4,6]);nf=rng.choice([2,3,5])
    r=lambda:'R%d'%rng.randint(1,nr)
    f=lambda:'F%d'%rng.randrange(nf)
    mix=rng.choice([(8,2,3,2),(3,5,4,1),(3,1,8,2),(4,2,3,5)]) # int, fp, memory, branch
    # R10 counts the loop and R11 holds a masked address. F0-F4 use slots 16-20.
    # Integers use words 0-18 and FP values words 32-39, so FP inputs stay legal.
    lines=[f'.reg F{i} {bits(rng.uniform(-9,9))}' for i in range(nf)]
    lines+=[f'.reg R{i} {rng.randint(0,2**32-1)}' for i in range(1,nr+1)]
    lines+=['.reg R12 15','.mem 0 '+' '.join(str(rng.randint(-99,99)) for _ in range(19)),
            '.mem 32 '+' '.join(bits(rng.uniform(-9,9)) for _ in range(8))]
    for loop in range(rng.randint(1,4)):
        n=rng.randint(4,28)
        lines.append(f'ADDI R10 Z {rng.randint(0,5)}')
        for i in range(n):
            kind=rng.choices(['int','fp','mem','branch'],mix)[0] if i else 'int'
            if kind=='int':
                op=rng.choice('ADD SUB AND OR MUL SHL SHR ADDI MULI NOP'.split())
                line='NOP' if op=='NOP' else f'{op} {r()} {r()} '+(str(rng.randint(-2048,2047)) if op[-1]=='I' else r())
            elif kind=='fp': line=f"{rng.choice(['FADD','FMUL'])} {f()} {f()} {f()}"
            elif kind=='branch':
                op=rng.choice(['BEQ','BLE','BLT','BGEZ','JMP'])
                regs='' if op=='JMP' else r()+' ' if op=='BGEZ' else r()+' '+r()+' '
                line=f'{op} {regs}L{loop}_{rng.randint(i+1,min(n,i+5))}'
            else:
                op=rng.choice(['LOAD','STORE']);pick=rng.randrange(4)
                if pick==0: line='AND R11 '+r()+' R12'
                elif pick==1: line=f'{op} {r()} R11 {rng.randint(0,3)}'
                elif pick==2: line=f'{op} {r()} Z {rng.randint(0,18)}'
                else: line=f'{op} {f()} Z {rng.randint(32,39)}'
            lines.append((f'L{loop}_{i}: ' if i else f'B{loop}: ')+line)
        lines+=[f'L{loop}_{n}: ADDI R10 R10 -1',f'BGEZ R10 B{loop}']
    return lines+['HALT']
for seed in range(first,first+count):
    (out/f's{seed:05d}.asm').write_text('\n'.join(program(random.Random(seed)))+'\n')
raise SystemExit(subprocess.run([sys.executable,root/'scripts/run.py','--programs',out]).returncode)
