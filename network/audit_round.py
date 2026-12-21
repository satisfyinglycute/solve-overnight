"""Offline audit of a complete 24-trial round, including the first successor."""
import json, sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from research import compare,receipt_id

def require(x,reason):
    if not x:raise ValueError(reason)

def audit(data):
    rows=data['trials']
    require(len(rows)==24,'Incomplete round')
    cores=[list(map(int,(HERE.parent/'research'/'grid75'/f'core{j}.txt').read_text().split())) for j in range(4)]
    gen=rows[0]['generation']
    control=rows[0]['task']['control']
    unique=set()
    for n,r in enumerate(rows+[data['successor']]):
        p=r['task']
        j=n%24
        require(r['slot']==p['slot']==j and r['generation']==p['generation']==gen+n//24,'Round order')
        require(r['root']==p['root']==j%4 and p['core']==cores[j%4],'Wrong core')
        require(r['stage']==p['stage']==('screen' if j<12 else 'validation'),'Stage')
        require(r['id'] not in unique,'Duplicate')
        unique.add(r['id'])
        if n<24:require(p['control']==control,'Control changed')
        if j>=12:require(p['start'] is None,'Validation reused an elite')
        actual=compare(p)
        require(actual==r['answer'] and receipt_id(p,actual)==r['id'],'Replay disagrees')
        require([a['score'] for a in actual]==[r['baseline'],r['challenger']],'Score mismatch')
        require(all(a['minimum']>=13 and (a['checked']==512 or a['score']==0) for a in actual),'Search budget')
    for root in range(4):
        screen=[rows[root+4*k]['task'] for k in range(3)]
        require(all(p['seed']==screen[0]['seed'] and p['start']==screen[0]['start'] for p in screen),'Unmatched starts')
    require(len(set(r['task']['seed'] for r in rows))==16,'Repeated seed')
    candidates=[]
    for ix in range(3):
        sample=rows[4*ix:4*ix+4]
        candidate=sample[0]['task']['challenger']
        require(all(r['task']['challenger']==candidate and r['task']['index']==ix for r in sample),'Screening changed')
        candidates.append((sum(r['challenger'] for r in sample),-sum(r['baseline']>r['challenger'] for r in sample),ix,candidate))
    _,_,index,finalist=min(candidates)
    valid=rows[12:]
    require(all(r['task']['challenger']==finalist and r['task']['index']==index for r in valid),'Wrong finalist')
    deltas=[r['baseline']-r['challenger'] for r in valid]
    wins=sum(x>0 for x in deltas)
    margins=[sum(deltas[j::4]) for j in range(4)]
    promote=wins>=7 and sum(deltas)>0 and sum(d>0 for d in margins)>=3
    base=sum(r['baseline'] for r in valid)
    elites=[min((a['score'],i,k,a['cells']) for i,r in enumerate(rows) if i%4==j for k,a in enumerate(r['answer'])) for j in range(4)]
    expected=dict(generation=gen,control=control,challengerPolicy=finalist,trials=12,baseline=base,
                  challenger=base-sum(deltas),wins=wins,ties=deltas.count(0),losses=sum(x<0 for x in deltas),
                  margin=sum(deltas),byCore=margins,promote=promote,best=[a[0] for a in elites])
    require(expected==data['decision'],'Decision mismatch')
    nxt=data['successor']['task']
    require(nxt['control']==(finalist if promote else control) and nxt['start']==elites[0][-1],'Promotion or carryover mismatch')
    return expected

if __name__=='__main__':
    path=Path(sys.argv[1]) if len(sys.argv)>1 else HERE/'round-1.json'
    print(json.dumps(audit(json.loads(path.read_text())),indent=2))
