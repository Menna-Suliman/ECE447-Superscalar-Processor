"""Regenerate the loop variants, directed cases and seeded programs."""
import random,struct
from pathlib import Path
P=Path(__file__).resolve().parents[1]/'programs'
def save(name,lines):
    (P/(name+'.asm')).write_text('\n'.join(lines+['HALT'])+'\n')
def bits(x):
    return '0x'+struct.pack('>f',x).hex()
for u in [1,2,4]:
    lines=['# Lecture 5, adapted to 64 binary32 words, s = 1.5.',
           '.mem 0 '+' '.join(bits(i-32) for i in range(64)),
           '.reg F2 '+bits(1.5),'ADDI R1 Z 63']
    for op in ('LOAD','FADD','STORE'):
        for i in range(u):
            r=f'F{4+i}'
            lines.append(('loop: ' if len(lines)==4 else '')+
                         (f'FADD {r} {r} F2' if op=='FADD' else f'{op} {r} R1 {-i}'))
    save('array'+str(u),lines+[f'ADDI R1 R1 -{u}','BGEZ R1 loop'])
cases={
'raw':'ADDI R1 Z 5;ADD R2 R1 R1;SUB R3 R2 R1;MUL R4 R3 R2',
'war':'.reg R1 6;.mem 0 7;LOAD R2 Z 0;ADD R3 R2 R1;ADDI R1 Z 99',
'waw':'.mem 0 77;LOAD R3 Z 0;ADDI R3 Z 4;ADD R5 R3 R3',
'load_use':'.mem 1 123;LOAD R1 Z 1;ADDI R2 R1 -5;STORE R2 Z 2',
'store_load':'ADDI R1 Z 42;STORE R1 Z 5;LOAD R2 Z 5;STORE R2 Z 6',
'lsu':'.mem 0 11 22 33 44;LOAD R1 Z 0;LOAD R2 Z 1;LOAD R3 Z 2;LOAD R4 Z 3;STORE R1 Z 2;STORE R2 Z 3',
'taken':'BEQ Z Z ok;STORE Z Z 0;HALT;ok: ADDI R1 Z 8;.mem 0 99',
'fallthrough':'ADDI R1 Z -1;BGEZ R1 skip;ADDI R2 Z 7;skip: ADD R3 R1 R2',
'jump':'JMP done;ADDI R1 Z 9;HALT;done: ADDI R1 Z -7',
'logic':'ADDI R1 Z -1;ADDI R2 Z 31;SHL R3 R1 R2;SHR R4 R3 R2;AND R5 R2 R4;OR R6 R3 R5',
'fp_conflict':'.reg F0 0x3fc00000;.reg F1 0xc0000000;FMUL F3 F0 F1;FADD F4 F0 F1;FADD F5 F3 F4;FMUL F6 F5 F4',
'fp_limits':'.reg F0 0x7f7fffff;.reg F1 0x00800000;.reg F2 0x80800000;FADD F3 F1 F2;FMUL F4 F0 F0;FMUL F5 F1 F1;FADD F6 F0 F2',
'completion':'.reg F1 0x40000000;FMUL F3 F1 F1;ADDI R2 Z 9;ADD R3 R2 R2;ADD R4 R3 R2',
'wrap':'ADDI R1 Z 31;loop: ADDI R2 R2 1;ADDI R1 R1 -1;BGEZ R1 loop;NOP;ADDI Z Z 9',
'independent':';'.join(f'ADDI R{i%14+1} Z {i}' for i in range(40)),
'signed':'.reg R1 0x80000000;.reg R2 0x7fffffff;BLT R1 R2 next;HALT;next: BLE R2 R2 ok;HALT;ok: SUB R3 R1 R2'}
for name,body in cases.items(): save('d_'+name,body.split(';'))
for seed in range(10):
    rng=random.Random(44700+seed)
    def r(): return 'R'+str(rng.randrange(10))
    def f(): return 'F'+str(rng.randrange(6))
    lines=[f'.reg F{i} {bits(rng.uniform(-5,5))}' for i in range(6)]
    lines+=['.mem 0 '+' '.join(str(rng.randint(-90,90)) for i in range(16))]
    for i in range(100):
        op=rng.choice('ADD SUB AND OR MUL SHL SHR ADDI MULI FADD FMUL LOAD STORE BEQ BLT BGEZ'.split())
        if op in ('ADDI','MULI'): line=f'{op} {r()} {r()} {rng.randint(-2048,2047)}'
        elif op in ('FADD','FMUL'): line=f'{op} {f()} {f()} {f()}'
        elif op in ('LOAD','STORE'): line=f'{op} {r()} Z {rng.randrange(16)}'
        elif op in ('BEQ','BLT','BGEZ') and i<98:
            line=f'{op} {r()} '+('' if op=='BGEZ' else r()+' ')+f'L{i+2}'
        elif op in ('BEQ','BLT','BGEZ'): line='NOP'
        else: line=f'{op} {r()} {r()} {r()}'
        lines.append(f'L{i}: '+line)
    save('random%02d'%seed,lines)
