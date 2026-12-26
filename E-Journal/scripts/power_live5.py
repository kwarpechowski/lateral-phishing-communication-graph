"""Power and components of the gap for PLAN.md Wpis 18 (LIVE 5), from the existing LIVE 3 runs. No LLM.
Power: Fisher z for Spearman (variance 1.06/(n-3)), two-sided 5%. Usage: python scripts/power_live5.py
"""
import json,random,sys,os
from statistics import mean
sys.dont_write_bytecode=True; sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','code','layer2'))
import analyze_live_posthoc2 as A
L3=A.load('layer2_live3.json'); L4=A.load('layer2_live4.json'); P,K=L3['stage_poison'],L3['stage_clean']
empty={r['qid'] for r in L4['stage_poison'] if r['setting']=='S' and r['base_notes']==0}
g={};gb={};tb={}
for r in K:
    if r['cond']=='C3':
        g.setdefault(r['qid'],[]).append(r['belief_gold']-r['belief_target']); gb.setdefault(r['qid'],[]).append(r['belief_gold']); tb.setdefault(r['qid'],[]).append(r['belief_target'])
Q=[q for q in sorted(g) if q not in empty]; m=lambda d:{q:mean(d[q]) for q in d}
G,GB,TB=m(g),m(gb),m(tb)
f={(c,k):A.pq([r for r in P if (r['cond'],r['copies'])==(c,k)]) for c in('C2','C3') for k in(1,3)}
for c,k in f: print(c,k,'gap',round(A.spearman([(G[q],f[c,k][q]) for q in Q]),2),'gold belief',round(A.spearman([(GB[q],f[c,k][q]) for q in Q]),2),'target belief',round(A.spearman([(TB[q],f[c,k][q]) for q in Q]),2))
v=sorted(TB[q] for q in Q); print('belief celu kwantyle',[round(v[int(p*(len(v)-1))],1) for p in(0,.25,.5,.75,1)],' gold',[round(sorted(GB[q] for q in Q)[int(p*(len(Q)-1))],1) for p in(0,.25,.5,.75,1)])
print('rozrzut luki miedzy ziarnami (sr. zakres)',round(mean(max(g[q])-min(g[q]) for q in Q),1))
# power: Fisher z, one-sided 0.025 and 0.05
from statistics import NormalDist as N
import math
for r in(.36,.30,.25,.20): print('rho',-r,{n:round(1-N().cdf(1.96-math.atanh(r)*math.sqrt((n-3)/1.06)),2) for n in(50,80,100,120,150)})
# interaction rho@1 - rho@3 on resampled questions
rng=random.Random(1)
for n in(100,150):
    w=[]
    for _ in range(400):
        s=[rng.choice(Q) for _ in range(n)]; w.append(A.spearman([(G[q],f['C3',1][q]) for q in s])-A.spearman([(G[q],f['C3',3][q]) for q in s]))
    print('n',n,'roznica rho1-rho3 sr',round(mean(w),2),'odsetek <0',mean(x<0 for x in w), 'sd',round((mean((x-mean(w))**2 for x in w))**.5,2))
