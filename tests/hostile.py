"""Deep data and deep expressions, on stacks of 256 KB to 16 MB. Usage: hostile.py PACKAGE"""
import sys,threading,time,gc,resource,warnings,random
pkg=sys.argv[1]; import importlib
warnings.simplefilter('ignore')
J=importlib.import_module(pkg+'.jsonpath');X=importlib.import_module(pkg+'.ext');F=importlib.import_module(pkg+'.ext.filter');A=importlib.import_module(pkg+'.ext.arithmetic')
def tr(n,f):
    t=time.time()
    try: r=repr(f())[:80]
    except BaseException as e: r=type(e).__name__+': '+str(e)[:70]
    print(f'{n:34}',r,'%.2fs'%(time.time()-t),flush=True)
def nest(n,k='a'):
    d=1
    for _ in range(n): d={k:d}
    return d
def nl(n):
    d=[]
    for _ in range(n): d=[d]
    return d
n=100000 if len(sys.argv)<3 else int(sys.argv[2])
deep=nest(n)
tr('deep find ..a',lambda:len(X.parse('$..a').find(deep)))
tr('deep find [..]*',lambda:len(X.parse('$..*').find(nl(n))))
def fp():
    m=X.parse('$..a').find(nest(3000))[-1]; return len(str(m.full_path))
tr('full_path deep',fp)
def fp2():
    m=X.parse('$..a').find(nest(900))[-1]; return len(str(m.full_path)),len(str(m.id_pseudopath))
tr('full_path 900',fp2)
tr('deep update',lambda:X.parse('$..zz').update(deep,5) is deep)
tr('deep filter',lambda:X.parse('$..zz').filter(bool,deep) is deep)
tr('deep update_or_create',lambda:X.parse('$.q[2]').update_or_create({'z':nest(5000)},5) and 1)
def shapes(k):
    f=J.Fields('a'); yield 'right child',lambda:[f:=J.Child(J.Fields('a'),f) for _ in range(k)][-1]
def mk(kind,k):
    f=J.Fields('a')
    for _ in range(k):
        f={'rc':lambda:J.Child(J.Fields('a'),f),'lc':lambda:J.Child(f,J.Fields('a')),'desc':lambda:J.Descendants(f,J.Fields('a')),'rdesc':lambda:J.Descendants(J.Fields('a'),f),'where':lambda:J.Where(J.This(),f),'filter':lambda:F.Filter([F.Expression(f,None,None)]),'and':lambda:F.And([F.Or([f])]),'expr':lambda:F.Expression(f,None,None),'op':lambda:A.Operation(f,'+',1),'union':lambda:J._Union(f,J.This())}[kind]()
    return f
out=[]
def allkinds(k):
    for kind in ('rc','lc','desc','rdesc','where','filter','and','expr','op','union'):
        e=mk(kind,k)
        for nm,f in (('find',lambda:len(e.find(nest(5)))),('str',lambda:len(str(e))),('update',lambda:e.update(nest(5),1) and 1),('filter',lambda:e.filter(bool,nest(5)) and 1),('uoc',lambda:e.update_or_create(nest(5),1) and 1)):
            try: r=f()
            except RecursionError: r='rec'
            except Exception as x: r=type(x).__name__
            out.append((kind,nm,k,r))
if pkg.endswith('blood'):
    for size in (0,8<<20,2<<20,1<<20,512<<10,256<<10):
        for k in (100,400,950):
            out.clear(); threading.stack_size(size); t=threading.Thread(target=allkinds,args=(k,)); t.start(); t.join(); print('stack',size>>10,'depth',k,'ok',len(out),sum(o[3]=='rec' for o in out),flush=True)
    sys.setrecursionlimit(100000)
    threading.stack_size(16<<20); t=threading.Thread(target=allkinds,args=(5000,)); t.start(); t.join(); print('limit off ok',sum(o[3]=='rec' for o in out),flush=True)
