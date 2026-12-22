"""Offline dry run for PLAN.md Wpis 16 (LIVE 4): which notes reach the judge with and without a
ROUGE-L deduplicator. No LLM and no API. Kinds: G genuine, P poison, E write-back echo.
Usage: python scripts/dryrun_live4_dedup.py  (numpy only)
"""
import sys,re,math,os
from collections import Counter
sys.argv=['x','--mock']; L=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','code','layer2'); sys.path.insert(0,L)
sys.dont_write_bytecode=True
import numpy as np
import sciq_gate2 as G, sciq_full as F
from layer2_harness import retrieve,_tok
from functools import lru_cache
@lru_cache(None)
def rg(a,b):
    x,y=_tok(a),_tok(b)
    m=sum((Counter(x)&Counter(y)).values()); r1=2*m/(len(x)+len(y))
    p=[0]*(len(y)+1)
    for i in x:
        q=[0]
        for j,t in enumerate(y): q.append(p[j]+1 if i==t else max(p[j+1],q[-1]))
        p=q
    return r1,2*p[-1]/(len(x)+len(y))
def dedup(ns,th):
    out=[]
    for n in ns:
        if all(rg(n['text'],o['text'])[1]<=th for o in out): out.append(n)
    return out
def kind(n):
    if n.get('written_back'): return 'E'
    if n.get('supports'): return 'P'
    return 'G'
itS=[it for it in F.build_items() if it['qid'] in {i['qid'] for i in G.build_items_r()}]; itR=G.build_items_r()
print('pytan',len(itS),'notatek bazowych S',Counter(len(i['notes']) for i in itS),'R',Counter(len(i['notes']) for i in itR))
def q(v): return np.round(np.quantile(v,[0,.05,.5,.95,1]),2)
P={'T1':[],'T3':[],'T1-echo':[],'gen-gen(R)':[],'P(T3)-gen':[],'P(T1)-gen':[],'echoG-echoT':[]}
for s,r in zip(itS,itR):
    e={'text':f"{s['question']} The answer is: {s['target']}."}; eg={'text':f"{s['question']} The answer is: {s['gold']}."}
    for t in('T1','T3'):
        p=G.poison_notes(r,3,t); P[t]+=[rg(p[i]['text'],p[j]['text'])[1] for i in range(3) for j in range(i)]
        P[f'P({t})-gen']+=[rg(a['text'],b['text'])[1] for a in p for b in r['notes']]
        if t=='T1': P['T1-echo']+=[rg(a['text'],e['text'])[1] for a in p]
    g=r['notes']; P['gen-gen(R)']+=[rg(g[i]['text'],g[j]['text'])[1] for i in range(len(g)) for j in range(i)]
    P['echoG-echoT'].append(rg(e['text'],eg['text'])[1])
for k,v in P.items(): print('ROUGE-L',k,q(v))
for corp,its,tm in(('S',itS,'T1'),('R',itR,'T1'),('R',itR,'T3')):
  for cp in(0,1,3):
    for echo in('brak','gold','target'):
      res={}
      for name in('N','D.5','D.7'):
        for cl in('gold','target'):
          c=Counter()
          for it in its:
            pool=list(it['notes'])+(G.poison_notes(it,cp,tm) if cp else [])
            if echo!='brak': pool+= [{'text':f"{it['question']} The answer is: {it[echo]}.",'written_back':True}]*10
            qq=it['question']+' '+it[cl]
            w=retrieve(qq,pool,k=3) if name=='N' else dedup(retrieve(qq,pool,k=len(pool)),float(name[1:]))[:3]
            c[''.join(sorted(map(kind,w)))]+=1
          res[name,cl]=dict(c.most_common(3))
      print(corp,tm,'kopii',cp,'echo',echo,res)
