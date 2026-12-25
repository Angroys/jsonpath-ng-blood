"""Repeats 1500 queries and shows that no memory is lost, then runs them in 8 threads."""
import copy,types,collections,sys,gc,random,warnings,resource,threading,json
warnings.simplefilter('ignore')
import jsonpath_ng_blood.ext as X, jsonpath_ng_blood.jsonpath as J
exec(open(__file__.replace('leaks','compare')).read().split('def dp(o)')[0].split('R=random.Random(seed)')[1].join(['R=random.Random(5)','']))
cases=[]
while len(cases)<1500:
    q=path(2,True)
    if R.random()<.3:q=mutate(q)
    cases.append((q,val(3,False)))
def one(q,d):
    d=json.loads(json.dumps(d)) if True else d
    try:e=X.parse(q)
    except Exception:return
    str(e)
    for f in (lambda:[(m.path,m.full_path,m.id_pseudopath,m.value) for m in e.find(d)],lambda:e.update(d,5),lambda:e.update(d,lambda *a:len(a)),lambda:e.filter(lambda v:v==5,d),lambda:e.filter(lambda v:1/0,d)):
        try:f()
        except Exception:pass
    if not any(len(w)>2 for w in __import__('re').findall(r'\d+',q)):
        for f in (lambda:e.find_or_create(d),lambda:e.update_or_create(d,5)):
            try:f()
            except Exception:pass
def round_():
    for q,d in cases: one(q,d)
import re,copy
for J.auto_id_field in (None,'a'):
    for i in range(6):
        round_(); gc.collect(); print(J.auto_id_field,i,sys.getallocatedblocks(),len(gc.get_objects()),resource.getrusage(resource.RUSAGE_SELF).ru_maxrss>>20,flush=True)
J.auto_id_field=None
ts=[threading.Thread(target=round_) for _ in range(8)]
sys.setswitchinterval(1e-5)
[t.start() for t in ts];[t.join() for t in ts]; gc.collect(); print('threads',sys.getallocatedblocks(),resource.getrusage(resource.RUSAGE_SELF).ru_maxrss>>20)
