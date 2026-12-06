import random, reedsolo as rs
from pathlib import Path
rs.init_tables(c_exp=9, prim=0x211)
_CODE = Path(__file__).resolve().parent / "te_646_a.txt"
W=[int(l.split()[0],16) for l in open(_CODE) if l.strip()]
C=W[:512]; N,K=32,24; P=N-K
pc=lambda x:bin(x).count('1')
def inner_dec(v):
    ds=sorted((pc(v^w),i) for i,w in enumerate(C))
    (d1,i1),(d2,_)=ds[0],ds[1]
    return (None,d1) if d1==d2 else (i1,d1)
def bits_to_syms(b): return [int(b[i:i+9],2) for i in range(0,len(b),9)]
def encode(msg_bits):
    syms=bits_to_syms(msg_bits); cw=list(rs.rs_encode_msg(syms,P)); return cw,[C[s] for s in cw]
def decode(rx):
    inn=[inner_dec(v) for v in rx]; syms=[s if s is not None else 0 for s,_ in inn]
    er=[i for i,(s,_) in enumerate(inn) if s is None]
    try: out=list(rs.rs_correct_msg(syms,P,erase_pos=er)[0])
    except rs.ReedSolomonError: out=None
    return inn,er,out
def nbr(i):
    return min((pc(C[i]^C[j]),j) for j in range(512) if j!=i)[1]
def push(v,i,k,rng):
    j=nbr(i); diff=[p for p in range(32) if (C[i]^C[j])>>p&1]
    for p in rng.sample(diff,k): v^=1<<p
    return v,j
def rnd(v,k,rng):
    for p in rng.sample(range(32),k): v^=1<<p
    return v
if __name__=='__main__':
    rng=random.Random(2026)
    text=b"Heywood 646 code demo!!!!!!"   # 27 bytes = 216 bits
    assert len(text)==27
    mb=''.join(format(c,'08b') for c in text)
    cw,tx=encode(mb)
    plan={2:('rand',3),5:('rand',5),9:('push',6),14:('push',7),17:('rand',4),21:('push',6),26:('push',7),30:('rand',2)}
    rx=list(tx); note={}
    for i,(t,k) in plan.items():
        if t=='rand': rx[i]=rnd(tx[i],k,rng); note[i]=f'{k} random flips'
        else: rx[i],j=push(tx[i],cw[i],k,rng); note[i]=f'{k} flips toward codeword #{j}'
    inn,er,out=decode(rx)
    flips=sum(pc(a^b) for a,b in zip(tx,rx))
    print('msg syms',cw[:K]); print('parity',cw[K:])
    print('total flips',flips,'erasures',er)
    for i in sorted(plan):
        s,d=inn[i]; print(i, f'{tx[i]:08X}', f'{rx[i]:08X}', note[i], cw[i], s, d, 'erasure' if s is None else ('ok' if s==cw[i] else 'WRONG'))
    rec=''.join(format(s,'09b') for s in out[:K]); print('recovered',bytes(int(rec[i:i+8],2) for i in range(0,216,8)), rec==mb)
    # adversarial checks: 4 wrong + 1 erasure = 34 flips -> fail ; 33-flip worst combos
    def trial(nerr,ners,nrand_extra=0,kerr=7,kers=6):
        m=''.join(rng.choice('01') for _ in range(216)); cw,tx=encode(m); rx=list(tx)
        pos=rng.sample(range(N),nerr+ners)
        for p in pos[:nerr]: rx[p],_=push(tx[p],cw[p],kerr,rng)
        for p in pos[nerr:]: rx[p],_=push(tx[p],cw[p],kers,rng)
        for p in range(N):
            if p not in pos: rx[p]=rnd(tx[p],rng.randint(0,5),rng)
        _,_,o=decode(rx); return o is not None and o[:K]==cw[:K]
    for ne,nf in [(4,0),(3,2),(2,4),(1,6),(0,8),(4,1),(5,0),(0,9)]:
        ok=sum(trial(ne,nf) for _ in range(40)); print('errs',ne,'eras',nf,'raw flips',7*ne+6*nf,'+up to 5/each other','success',ok,'/40')
