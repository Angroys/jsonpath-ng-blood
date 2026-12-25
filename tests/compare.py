"""Compare jsonpath-ng-blood with the original on random input. Usage: fuzz.py [seed] [seconds]"""
import faulthandler; faulthandler.dump_traceback_later(int(__import__("os").environ.get("LIM","45")),exit=True)
import collections, copy, random, sys, time, types, warnings
import jsonpath_ng.ext as OE, jsonpath_ng as O, jsonpath_ng.jsonpath as OJ, jsonpath_ng.lexer as OL, jsonpath_ng.ext.parser as OP
import jsonpath_ng_blood.ext as BE, jsonpath_ng_blood as B, jsonpath_ng_blood.jsonpath as BJ, jsonpath_ng_blood.lexer as BL, jsonpath_ng_blood.ext.parser as BP
seed=int(sys.argv[1]) if len(sys.argv)>1 else 1; secs=float(sys.argv[2]) if len(sys.argv)>2 else 20
R=random.Random(seed)
NAMES=['a','b','c','d','id','a','b','*','é','名','😀','x-y','@t','true','null','where','0','','a b',"q'","\\",'a.b','A\n']
def name():
    n=R.choice(NAMES)
    r=R.random()
    if r<.75: return R.choice('abcd')
    if r<.85: return "'"+n.replace('\\','\\\\').replace("'","\\'")+"'"
    if r<.95: return '"'+n+'"'
    return n
def num(): return str(R.choice([0,1,2,3,-1,-2,-3,5,70,-70,10**20,2**63,-2**63]) if R.random()<.15 else R.choice([0,1,2,-1,0,1]))
def lit():
    return R.choice([lambda:num(),lambda:num()+'.5',lambda:"'"+R.choice(['x','a','1','^a','[','yy','é'])+"'",lambda:'"x"',lambda:'true',lambda:'false',lambda:'null',lambda:'word',lambda:'@.'+R.choice('abcd'),lambda:'$.'+R.choice('abcd'),lambda:'$.a[0]'])()
def sq(): return R.choice(['@','@','@.a','@.b','@.c.d','$.a','@[0]',"@['a']",'a','b','$','@.a..b','*','@.*'])
def expr(d):
    r=R.random()
    if r<.55: return sq()+' '*R.randint(0,1)+R.choice(['==','=','!=','<','<=','>','>=','=~'])+' '*R.randint(0,1)+lit()
    if r<.65: return sq()
    if r<.75: return '!'+sq()
    if d<=0: return sq()
    if r<.95: return expr(d-1)+R.choice([' && ',' || ',' & '])+expr(d-1)
    return '('+expr(d-1)+')'
def seg(d,ext):
    c=[lambda:'.'+name()]*6+[lambda:'['+num()+']']*3+[lambda:'[*]',lambda:'.*',lambda:'..'+name(),lambda:'..*',lambda:'..['+num()+']',lambda:'['+num()+','+num()+']',
      lambda:'['+R.choice(['',num()])+':'+R.choice(['',num()])+R.choice(['',':'+num(),':'])+']',lambda:"['a','b']",lambda:'.a,b',lambda:'.`this`',lambda:'.`parent`',lambda:' where '+name(),lambda:' wherenot '+name(),lambda:'.$',lambda:'.('+path(d-1,ext)+')' if d>0 else '.a',lambda:' | '+name(),lambda:' & a']
    if ext: c+=[lambda:'[?'+expr(d)+']']*5+[lambda:'[?('+expr(d)+')]',lambda:'..[?'+expr(1)+']',lambda:'.`len`',lambda:'.`keys`',lambda:'.`path`',lambda:'.`sorted`',lambda:'[/'+name()+']',lambda:'[\\'+name()+',/'+name()+']',lambda:'.`str()`',
      lambda:'.`split('+R.choice(["',', 0, -1","'x',*,1",", ,0, 1","  , 1, 2","'  ',*,-1","a,0,5","''',*,2","',',99,1","'é', -1, -1","x"])+')`',lambda:'.`sub(/'+R.choice(["a/, b","(.)/, \\1\\1","x+/,  ","[/, a","a/,b","/, z","a/, b), c"])+')`',
      lambda:R.choice([' + ','+',' - ','*',' / '])+R.choice([num(),name(),'$.a','$.b[*]','1.5'])]
    return R.choice(c)()
def path(d,ext): return R.choice(['$','$','$','a','*','','@' if ext else '$','`this`','[0]'])+''.join(seg(d,ext) for _ in range(R.randint(0,4)))
def mutate(s):
    s=list(s)
    for _ in range(R.randint(1,3)):
        i=R.randint(0,len(s)); r=R.random(); ch=R.choice(list("$.[]()*,:|&~?@!=<>'\"`\\ \t\n0-1aé名😀\x00\ud800/+٣\u2003#{}"))
        if r<.5: s.insert(i,ch)
        elif s and r<.8: del s[min(i,len(s)-1)]
        elif s: s[min(i,len(s)-1)]=ch
    return ''.join(s)
class L(list): pass
class DD(dict): pass
class Get:
    def __init__(s,d): s.d=d
    def get(s,k,x=None): return s.d.get(k,x)
    def __repr__(s): return 'Get(%r)'%s.d
    def __eq__(s,o): return isinstance(o,Get) and s.d==o.d
class S(str): pass
class I(int): pass
def val(d,odd):
    r=R.random()
    if d<=0 or r<.3:
        return R.choice([0,1,2,-1,1.5,'x','a','a,b','xaax','1','',None,True,False,float('inf'),10**30,'é','  a  b'])if not odd or R.random()<.8 else R.choice([b'x',(1,2),{1,2} and frozenset({1}),S('a'),I(3),1j,range(3),L([1,2]),DD(a=1),collections.OrderedDict(b=2),collections.UserDict(a=1),types.MappingProxyType({'a':1}),Get({'a':1}),collections.defaultdict(list,{'a':1}),(({'a':1}),2),object])
    if r<.7: return {R.choice('abcd') if R.random()<.85 else R.choice(NAMES+([1,None,(1,2),True] if odd else [])):val(d-1,odd) for _ in range(R.randint(0,4))}
    return [val(d-1,odd) for _ in range(R.randint(0,5))]
copy._deepcopy_dispatch[types.MappingProxyType]=lambda o,m: types.MappingProxyType(copy.deepcopy(dict(o),m))
def dp(o):
    try: return copy.deepcopy(o)
    except ZeroDivisionError: return o
def norm(x): return __import__('re').sub(r' at 0x[0-9a-f]+','',repr(x).replace('jsonpath_ng_blood','jsonpath_ng'))
def shape(x,J,D,depth=0):
    if isinstance(x,J.AutoIdForDatum): return ('auto',x.value,x.id_field,shape(x.datum,J,D))
    if isinstance(x,J.DatumInContext):
        return ('d',type(x.value).__name__,D(x.value),D(x.path),str(x.path),str(x.full_path),shape(x.context,J,D) if depth<30 else 0)
    if isinstance(x,list): return [shape(i,J,D,depth+1) for i in x]
    return D(x)
def call(f):
    with warnings.catch_warnings(record=True) as w:
        warnings.simplefilter('always')
        try: r=('ok',f())
        except RecursionError: r=('rec',)
        except Exception as e: r=('err',type(e).__name__,norm(e).split(' object')[0] if 'object at' in norm(e) else norm(e))
    return r,[str(x.message)+x.category.__name__ for x in w]
st=collections.Counter(); bad=0
def report(what,q,data,a,b):
    global bad; bad+=1
    if bad<=12: print("DIFF",what,ascii(q),'\n  data',ascii(norm(data))[:400],'\n  orig ',ascii(a)[:700],'\n  blood',ascii(b)[:700])
end=time.time()+secs
class TL: pass
while time.time()<end:
    ext=R.random()<.75; q=path(2,ext)
    if R.random()<.3: q=mutate(q)
    if R.random()<.002: q=R.choice([None,5,b'$.a',['a'],('a',),S('$.a.b'),'',' ','a'*5000,'$'+'.a'*400,'['*200])
    LAST=q
    a=call(lambda:(OE if ext else O).parse(q)); b=call(lambda:(BE if ext else B).parse(q)); st['parse']+=1
    fa=(a[0][0],norm(a[0][1]),str(a[0][1])) if a[0][0]=='ok' else a[0]; fb=(b[0][0],norm(b[0][1]),str(b[0][1])) if b[0][0]=='ok' else b[0]
    if fa!=fb or a[1]!=b[1]: report('parse',q,None,(fa,a[1]),(fb,b[1])); continue
    if isinstance(q,str) and R.random()<.3:
        tk=lambda L,x:[(t.type,t.value,t.lineno,t.lexpos,t.col,getattr(t,'quoted',0),repr(t)) for t in (x if ext else L).tokenize(q)]
        t1=call(lambda:tk(OL.JsonPathLexer(),OP.ExtendedJsonPathLexer())); t2=call(lambda:tk(BL.JsonPathLexer(),BP.ExtendedJsonPathLexer())); st['lex']+=1
        if norm(t1)!=norm(t2): report('lex',q,None,t1,t2)
        # tokens that pass through Python
        class Own(BP.ExtendedJsonPathLexer if ext else BL.JsonPathLexer):
            def tokenize(self,s): yield from super().tokenize(s)
        c=call(lambda:(BP.ExtendedJsonPathParser if ext else B.parser.JsonPathParser)(lexer_class=Own).parse(q)); st['token stream']+=1
        fc=(c[0][0],norm(c[0][1]),str(c[0][1])) if c[0][0]=='ok' else c[0]
        if fc!=fa: report('stream',q,None,fa,fc)
    if a[0][0]!='ok': st['parse errors']+=1; continue
    x,y=a[0][1],b[0][1]
    auto=R.choice([None]*6+['id','a']); OJ.auto_id_field=BJ.auto_id_field=auto
    odd=R.random()<.3
    for _ in range(2):
        data=val(R.randint(0,4),odd); start=R.random()
        def wrapd(J,d):
            if start<.85: return d
            if start<.95: return J.DatumInContext(d,context=J.DatumInContext({'a':d,'b':[1]}),path=J.Fields('a'))
            return J.AutoIdForDatum(J.DatumInContext(d))
        op=R.choice(['find','find','find','find_or_create','update','update_or_create','filter','update_fn','setvalue'])
        if op in('find_or_create','update_or_create') and isinstance(q,str) and any(c.isdigit() and int(c)>200 for c in __import__('re').findall(r'\d+',q)): op='find'
        deep=isinstance(q,str) and '..' in q; v=R.choice([42,None,'z',7,8] if deep else [42,None,'z',[1,2,3],{'n':1}]); v1,v2=dp(v),dp(v); mod=R.randint(1,3)
        def go(e,J,d,v):
            seen=[]
            def fn(old,cont,key): seen.append(norm((old,key))); return None if len(seen)%4==3 else (len(seen) if deep else [old,key])
            def pred(z): seen.append(norm(z)); return len(seen)%mod==0
            if op=='find': r=e.find(wrapd(J,d))
            elif op=='find_or_create': r=e.find_or_create(wrapd(J,d))
            elif op=='update': r=e.update(d,v)
            elif op=='update_or_create': r=e.update_or_create(d,v)
            elif op=='filter': r=e.filter(pred,d)
            elif op=='update_fn': r=e.update(d,fn)
            else:
                r=e.find(d)
                for m in r[:3]: m.value=9
            return shape(r,J,norm),seen
        d1,d2=dp(data),dp(data)
        p=call(lambda:go(x,OJ,d1,v1)); s=call(lambda:go(y,BJ,d2,v2)); st[op]+=1
        st['matches']+= len(p[0][1][0]) if p[0][0]=='ok' and op=='find' else 0
        if p[0]==('rec',) and s[0]==('rec',): st['both recursion']+=1; continue
        if p[0][0]=='err': st['op errors']+=1
        p=(p[0],p[1],norm(d1),norm(v1)); s=(s[0],s[1],norm(d2),norm(v2))
        if p!=s: report(op+' auto=%s'%auto,q,data,p,s)
print(seed,dict(st),'DIFFERENCES',bad)
