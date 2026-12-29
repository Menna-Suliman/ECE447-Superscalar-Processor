"""Assembler and sequential golden model. No scheduling knowledge."""
from fractions import Fraction
from pathlib import Path
OPS='NOP ADD SUB AND OR SHL SHR ADDI MUL FADD FMUL LOAD STORE BEQ BGEZ JMP HALT BLE BLT MULI'.split()
MASK=2**32-1
def reg(x):
    if x=='Z': return 0
    n=int(x[1:])
    if x[0]=='F' and 0<=n<16: return n+16
    if x[0]=='R' and 0<=n<=30: return n or 31
    raise ValueError(x)
def assemble(path):
    R=[0]*32; M=[0]*256; labels={}; lines=[]; code=[]
    for line in path.read_text().splitlines():
        line=line.split('#')[0].replace(',',' ').strip()
        if ':' in line:
            label,line=line.split(':',1)
            assert label not in labels
            labels[label]=len(lines)
        if not line.strip(): continue
        op,*v=line.split()
        if op=='.reg': R[reg(v[0])]=int(v[1],0)&MASK
        elif op=='.mem':
            for i,x in enumerate(v[1:]): M[int(v[0],0)+i]=int(x,0)&MASK
        else: lines.append((op,v))
    assert R[0]==0 and len(lines)<=256
    for pc,(op,v) in enumerate(lines):
        d=a=b=m=0
        if op in ('ADDI','LOAD','MULI','STORE'):
            a=reg(v[1]); m=int(v[2],0)
            if op=='STORE': b=reg(v[0])
            else: d=reg(v[0])
        elif op in ('BEQ','BGEZ','JMP','BLE','BLT'):
            m=labels[v[-1]]-pc-1
            if op!='JMP': a=reg(v[0])
            if op not in ('BGEZ','JMP'): b=reg(v[1])
        elif op not in ('HALT','NOP'): d,a,b=map(reg,v)
        assert -2048<=m<2048
        code.append((OPS.index(op)<<27)|(d<<22)|(a<<17)|(b<<12)|(m&4095))
    return code,R,M
def unpack(x):
    e=(x>>23)&255
    if not e: return Fraction(0)
    assert e<255
    return (-1 if x>>31 else 1)*((1<<23)+(x&0x7fffff))*Fraction(2)**(e-150)
def pack(x):
    sign=int(x<0)<<31
    x=abs(x)
    if x<Fraction(2)**-126: return 0
    e=x.numerator.bit_length()-x.denominator.bit_length()
    e-=int(x<Fraction(2)**e)
    if e>127: return sign|0x7f7fffff
    return sign|((e+127)<<23)|(int(x*Fraction(2)**(23-e))&0x7fffff)
def signed(x): return x-(1<<32) if x>>31 else x
def execute(code,R,M):
    trace=[]; pc=0
    while len(trace)<4096:
        ins=code[pc]; op=OPS[ins>>27]; d=(ins>>22)&31
        a=R[(ins>>17)&31]; b=R[(ins>>12)&31]
        m=ins&4095
        if m>=2048: m-=4096
        nxt=pc+1; y=0; addr=(a+m)&255
        if op=='ADD': y=a+b
        elif op=='SUB': y=a-b
        elif op=='ADDI': y=a+m
        elif op=='MULI': y=a*m
        elif op=='MUL': y=a*b
        elif op=='AND': y=a&b
        elif op=='OR': y=a|b
        elif op=='SHL': y=a<<(b&31)
        elif op=='SHR': y=a>>(b&31)
        elif op=='LOAD': y=M[addr]
        elif op=='STORE': M[addr]=y=b
        elif op=='FADD': y=pack(unpack(a)+unpack(b))
        elif op=='FMUL': y=pack(unpack(a)*unpack(b))
        elif (op=='BEQ' and a==b or op=='BGEZ' and signed(a)>=0 or op=='JMP'
              or op=='BLE' and signed(a)<=signed(b) or op=='BLT' and signed(a)<signed(b)): nxt+=m
        if d: R[d]=y&MASK
        trace.append((pc,ins,y&MASK,addr))
        if op=='HALT': return trace
        pc=nxt&255
    raise ValueError('No HALT in 4096 instructions')
def prepare(path,out):
    code,r,m=assemble(path)
    def dump(name,values):
        (out/(name+'.hex')).write_text(''.join(f'{v:08x}\n' for v in values))
    dump('rom',code+[0]*(256-len(code)));dump('init',r);dump('ram',m)
    t=execute(code,r,m)
    dump('regs',r);dump('mem',m)
    dump('pc',[p for p,_,_,_ in t]);dump('val',[y for _,_,y,_ in t])
    dump('stores',[(a<<32)|y for _,ins,y,a in t if OPS[ins>>27]=='STORE'] or [0])
    return t
