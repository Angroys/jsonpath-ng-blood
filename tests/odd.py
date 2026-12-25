"""Odd uses of the API, run with one package or the other. Prints one line per case."""
import copy, importlib, pickle, re, sys, warnings, collections, inspect
pkg = sys.argv[1]
J = importlib.import_module(pkg + ".jsonpath"); X = importlib.import_module(pkg + ".ext"); T = importlib.import_module(pkg)
F = importlib.import_module(pkg + ".ext.filter"); A = importlib.import_module(pkg + ".ext.arithmetic")
I = importlib.import_module(pkg + ".ext.iterable"); S = importlib.import_module(pkg + ".ext.string"); L = importlib.import_module(pkg + ".lexer"); P=importlib.import_module(pkg + ".parser"); XP=importlib.import_module(pkg + ".ext.parser")
warnings.simplefilter("ignore")
def show(x):
    if isinstance(x, list): return "[" + ", ".join(map(show, x)) + "]"
    return repr(x)
n = 0
def t(f):
    global n; n += 1
    try: r = show(f())
    except RecursionError: r = "RecursionError"
    except BaseException as e: r = f"{type(e).__name__}: {e}"
    print(n, re.sub(r" at 0x\w+", "", r).replace("jsonpath_ng_blood", "jsonpath_ng").encode("ascii", "backslashreplace").decode())
Fi, Ix, C, D = J.Fields, J.Index, J.Child, J.DatumInContext
class Up(J.JSONPath):
    def find(self, data):
        d = D.wrap(data); return [D(str(d.value).upper(), path=self, context=d)]
    def __str__(self): return "UP"
    def __repr__(self): return "Up()"
class Raw(J.JSONPath):
    def find(self, data): return [type(data).__name__, 5, {"a": 1}]
class Bad(J.JSONPath):
    def find(self, data): raise KeyError("no")
class NotList(J.JSONPath):
    def find(self, data): return 5
class MyChild(C): pass
class MyFields(Fi):
    def find(self, datum): return super().find(datum)[:1]
class MyWhere(J.Where):
    def find(self, data): return super().find(data)[:1]
class MyFilter(F.Filter):
    def find(self, datum): return super().find(datum)[:1]
class MySlice(J.Slice):
    def find(self, datum): return super().find(datum)[:1]
class Upd(J.JSONPath):
    def find(self, d): return [D.wrap(d)]
    def update(self, d, v): d["u"] = v; return d
    def filter(self, fn, d): d["f"] = fn(d); return d
class Dm(D): pass
data = {"a": [1, 2, 3], "b": {"c": "x", "d": None}, "e": "text"}
d = lambda: copy.deepcopy(data)
exprs = [Up(), Raw(), Bad(), NotList(), MyChild(Fi("a"), Ix(0)), MyFields("a", "b"), MyWhere(J.Root(), Fi("a")), MySlice(0, 2), Upd(),
 MyFilter([F.Expression(J.This(), ">", 1)]), F.Filter([Up()]), F.Filter([]), F.And([]), F.Or([]), F.And([F.And([J.This()]), Fi("a")]), I.SortedThis([(Up(), True)]), I.SortedThis([]), I.SortedThis([(Bad(), 1)]), I.SortedThis([(J.This(), 0), (Fi("a"), 1)]),
 Fi(), Fi(1), Fi(None), Fi("*"), Fi("*", "a"), Fi("a", "a"), Fi(["x"]), Ix(), Ix("a"), Ix(None), Ix(1.0), Ix(0.5), Ix(True), Ix(10**30), Ix(-(10**30)), Ix(0, 0, -3), J.Slice(), J.Slice(None, None, 0), J.Slice("a"), J.Slice(1.5), J.Slice(step=-1), J.Slice(step=-(10**30)), J.Slice(10**30, 0, -1), J.Slice(True, None),
 J._Union(Fi("a"), Fi("e")), J._Intersect(Fi("a"), Fi("e")), J.Wildcard(), J.Parent(), J.This(), J.Root(), J.JSONPath(), I.Len(), I.Keys(), I.Path(), S.Str("str()"), S.Sub("sub(/x/, y)"), S.Split("split(x, *, -1)"),
 F.Expression(Fi("a"), "??", 1), F.Expression(Fi("a"), "", 1), F.Expression(Fi("a"), 5, 1), F.Expression(Fi("a"), "==", None), F.Expression(Fi("a"), "??", None), F.Expression(Fi("e"), "=~", "("), F.Expression(Fi("e"), "=~", 5), F.Expression(Fi("e"), "=~", "te"), F.Expression(Fi("a"), "=~", Fi("a")), F.Expression(Fi("a"), None, Fi("zz")), F.Expression(Fi("zz"), "=~", None), F.Expression(Fi("a"), "!", 3), F.Expression(Fi("a"), "=", [1, 2, 3]), F.Expression(Fi("a"), "=", [1, 2, 3.0]), F.Expression(Fi("a"), "=", [True, 2, 3]),
 A.Operation(1, "+", 2), A.Operation("a", "+", 2), A.Operation(Fi("e"), "*", 2), A.Operation(1, "/", 0), A.Operation(Fi("a"), "+", Fi("a")), A.Operation([1], "+", [2]),
 C(None, Fi("a")), C(Fi("a"), None), C(5, 6), J.Descendants(Fi("a"), 5), J.Where(Fi("b"), None), C(Up(), Up()), C(C(Fi("b"), Up()), J.Parent()), C(Fi("b"), Upd()), C(Raw(), I.Len()), C(Raw(), Fi("a")), J.Descendants(J.Root(), Upd()), J.Descendants(J.Root(), MyFields("c")), J.Descendants(Raw(), Fi("a")), C(Fi("a"), MyFilter([F.Expression(J.This(), ">", 1)])), C(Fi("a"), MySlice(0,2)), J._Union(J.This(), J.This()), J._Union(Raw(), Up()), F.Expression(J._Union(J.This(), Fi("a")), None, None)]
exprs[27:27] = []
del_attr = Fi("a"); del del_attr.fields; exprs.append(del_attr)
c2 = C(Fi("a"), Ix(0)); c2.left = c2; exprs.append(c2)
lf = Fi("a"); lf.fields = ["a", "b"]; exprs.append(lf)
ff = F.Filter([J.This()]); ff.expressions = (J.This(),); exprs.append(ff)
ff = F.Filter([J.This()]); ff.expressions = 5; exprs.append(ff)
s5 = S.Split("split(x, *, -1)"); s5.segment = "q"; exprs.append(s5)
s5 = S.Sub("sub(/x/, y)"); s5.regex = re.compile("(t)"); s5.repl = lambda m: "<" + m[1] + ">"; exprs.append(s5)
for e in exprs:
    for x in ({}, d(), d()["a"], "text", None, (1, 2), D(d(), path=Fi("k"), context={"k": 1}), Dm(d()), J.AutoIdForDatum(D(d()))):
        t(lambda: e.find(x))
        t(lambda: [(m.value, str(m.path), str(m.full_path), m.context) for m in e.find(x)])
        if not isinstance(x, D):
            v = d if False else 9
            y = copy.deepcopy(x)
            t(lambda: (e.update(y, 9), y)); y = copy.deepcopy(x)
            t(lambda: (e.update(y, lambda o, c, k: (o, k)), y)); y = copy.deepcopy(x)
            t(lambda: (e.update(y, [7, 8]), y)); y = copy.deepcopy(x)
            t(lambda: (e.filter(lambda v: v != 2, y), y)); y = copy.deepcopy(x)
            if e.__class__ is not Ix or max(e.indices, default=0, key=lambda q: q if type(q) in (int, float, bool) else 0) != 10**30:
                t(lambda: (e.update_or_create(y, 9), y)); y = copy.deepcopy(x)
                t(lambda: (e.find_or_create(y), y))
    t(lambda: str(e)); t(lambda: repr(e)); t(lambda: hash(e) == hash(copy.copy(e))); t(lambda: e == copy.deepcopy(e)); t(lambda: e.child(Fi("z"))); t(lambda: Fi("z").child(e)); t(lambda: pickle.loads(pickle.dumps(e)) == e)
for i, a in enumerate(exprs):
    if a is c2: continue
    t(lambda: [a == b for b in exprs if b is not c2])
# matches
m = X.parse("$.a[1]").find(d())[0]
t(lambda: m); t(lambda: vars(m)); t(lambda: sorted(m.__dict__)); t(lambda: copy.copy(m) == m); t(lambda: copy.deepcopy(m) == m); t(lambda: pickle.loads(pickle.dumps(m)) == m)
m.note = 5; t(lambda: m.note); t(lambda: pickle.loads(pickle.dumps(m)).note); t(lambda: m.nothing); t(lambda: hash(m)); t(lambda: m == 5); t(lambda: m != m)
def ch(): m.path = Ix(2); m.value = "new"; return m.context.value, m.full_path
t(ch)
def ch2(): m.context = None; m.value = 3; return m, m.full_path, m.id_pseudopath
t(ch2)
def ch3(): m.context = "zz"; return m.context
t(ch3); t(lambda: m.full_path)
def ch4(): m.path = "zz"; m.context = None; return m, m.path, m.full_path
t(ch4)
t(lambda: D(1).in_context({"q": 1}, Fi("q"))); t(lambda: D(1, Fi("a"), {"a": 1}).in_context({"q": 1}, Fi("q")).full_path); t(lambda: D()); t(lambda: D(1, 0)); t(lambda: D(1, path="p")); t(lambda: D(1, context=5)); t(lambda: D.wrap(D.wrap(5)))
t(lambda: Dm.wrap(D(5))); t(lambda: J.JSONPath().make_datum(5)); t(lambda: Fi.get_field_datum(D({"a": 1}), "a", False)); t(lambda: Fi.get_field_datum(D({}), "a", True)); t(lambda: Fi.get_field_datum(D(5), "a", True)); t(lambda: Fi("*").reified_fields(D({"a": 1}))); t(lambda: Fi("*").reified_fields(D(5)))
for auto in ("id", "x"):
    J.auto_id_field = auto
    q = {"id": "top", "k": [{"id": 3, "x": 1}, {"x": {"id": None}}, {"x": [1]}], "id2": {"id": "a.b"}}
    for p in ("$..id", "$.k[*].x.id", "$..x", "*", "$.id2.id", "$.k.id", "$.k[0].id.x", "id", "$..*", "$.k[?@.x].id", "$.k.`len`.id", "id.`parent`"):
        t(lambda: X.parse(p).find(q)); t(lambda: [(m.value, m.path, m.context, str(m.full_path)) for m in X.parse(p).find(q)]); t(lambda: [str(m.id_pseudopath) for m in X.parse(p).find(q)])
        t(lambda: X.parse(p).find_or_create(copy.deepcopy(q))); w = copy.deepcopy(q); t(lambda: (X.parse(p).update(w, 1), w)); w = copy.deepcopy(q); t(lambda: (X.parse(p).update_or_create(w, 1), w)); w = copy.deepcopy(q); t(lambda: (X.parse(p).filter(lambda v: True, w), w))
    t(lambda: Fi("*").reified_fields(D({"a": 1}))); a = J.AutoIdForDatum(D({"id": 5}, Fi("a"), 7)); t(lambda: a); t(lambda: (a.value, a.path, a.context)); t(lambda: a == J.AutoIdForDatum(D({"id": 5}, Fi("a"), 7))); t(lambda: a.in_context(1, Fi("z"))); t(lambda: setattr(a, "value", 1)); t(lambda: J.AutoIdForDatum(5)); t(lambda: J.AutoIdForDatum(D(1), "zz").path); t(lambda: vars(a)); t(lambda: copy.deepcopy(a) == a); t(lambda: pickle.loads(pickle.dumps(a)) == a); t(lambda: hash(a))
J.auto_id_field = None
# errors raised by the data and the callbacks
class Evil(dict):
    def __init__(s, *a, w=""): super().__init__(*a); s.w = w
    def items(s): raise ValueError("items") if s.w == "items" else None
    def keys(s): raise OSError("keys")
    def get(s, *a): raise {"t": TypeError, "a": AttributeError}.get(s.w, OSError)("get")
class Ev2(dict):
    def items(s): return [(1, 2), (3,)]
class Num:
    def __eq__(s, o): raise ValueError("eq")
    __hash__ = None
    def __lt__(s, o): raise ValueError("lt")
    def __str__(s): raise ValueError("str")
    def __repr__(s): return "Num"
for q in ("$.a", "$.*", "$..a", "$[?@.a]", "$[?@ == 1]", "$.`keys`", "$.`len`", "$.`sorted`", "$.`str()`", "$[/a]", "$[?@ > 1]", "$.`split(a, 0, 1)`", "$.`sub(/a/, b)`", "$ + 1", "$..*", "$.a where b"):
    for v in (Evil({"a": 1}), Evil({"a": 1}, w="t"), Evil({"a": 1}, w="a"), Evil({"a": 1}, w="items"), Ev2(a=1), Num(), [Num()], [Num(), Num()], {"a": Num()}, [{"a": Num()}, {"a": Num()}], [1, "a"], {1: 1, "a": 1}, [{"a": 1}, {"a": "x"}, {"a": None}], [{"a": 2}, {}, {"a": 1}, {"a": [1]}], collections.UserDict(a=1), collections.UserList([1, 2]), b"abc", {"a", "b"} and {"a"}, float("nan"), [float("nan"), 1]):
        t(lambda: X.parse(q).find(v)); t(lambda: [str(m.full_path) for m in X.parse(q).find(v)])
        t(lambda: X.parse(q).update(copy.copy(v), 1)); t(lambda: X.parse(q).filter(lambda x: 1 / 0, copy.copy(v))); t(lambda: X.parse(q).update(copy.copy(v), lambda a, b, c: 1 / 0))
t(lambda: X.parse("$.a").filter(None, {"a": 1})); t(lambda: X.parse("$.a").filter(5, {})); t(lambda: X.parse("$[*]").filter(lambda x: Num() == 1, [1]))
def shrink(o, c, k): c.clear(); return 5
for q in ("$[*]", "$.*", "$[0,1,2]", "$[0:3]", "$[?@]", "$..*", "a,b", "$..a", "$[?@.a]"):
    for v in ([1, 2, 3], {"a": 1, "b": 2}, [[1], [2]], {"a": {"a": 1, "b": [1]}}): t(lambda: (lambda w: (X.parse(q).update(w, shrink), w))(copy.deepcopy(v)))
    for v in ([1, 2, 3], {"a": 1, "b": 2}, [[1], [2]], {"a": {"a": 1, "b": [1]}}):
        def g():
            w = copy.deepcopy(v); X.parse(q).filter(lambda x: w.clear() or True, w); return w
        t(g)
# parser classes
class Lx(L.JsonPathLexer):
    def tokenize(self, s): return super().tokenize(s.replace("%", "."))
t(lambda: P.JsonPathParser(lexer_class=Lx).parse("a%b")); t(lambda: P.JsonPathParser().parse("a%b", lexer=Lx())); t(lambda: XP.ExtendedJsonPathParser().parse("a[?b>1]", lexer=L.JsonPathLexer())); t(lambda: P.JsonPathParser().parse("a[?b>1]", lexer=XP.ExtendedJsonPathLexer())); t(lambda: P.JsonPathParser().parse("a.b", XP.ExtendedJsonPathLexer()))
class Pp(XP.ExtendedJsonPathParser):
    def parse_token_stream(self, it): return super().parse_token_stream(iter(list(it)[:3]))
t(lambda: Pp().parse("a.b.c")); t(lambda: P.JsonPathParser().parse_token_stream(iter([]))); t(lambda: P.JsonPathParser().parse_token_stream(iter([5]))); t(lambda: P.parse()); t(lambda: X.parse("$", debug=True)); t(lambda: P.JsonPathParser(True).parse("$")); t(lambda: next(L.JsonPathLexer().tokenize("a #"))); t(lambda: T.__version__); t(lambda: T.Union); t(lambda: XP.ExtentedJsonPathParser); t(lambda: T.nothing); t(lambda: J.nothing); t(lambda: XP.nothing)
for w in ("a" * 100000, "$" + ".a" * 900, "(" * 5000, "$.a" + "[0]" * 900, "1" * 5000, "-" + "9" * 4300, "$[?" + "(" * 300 + "@.a" + ")" * 300 + "]", "$[?" + " || ".join(["@.a"] * 3000) + "]", "'" + "\\" * 9999, "$.'" + "\\'" * 5000 + "'"):
    t(lambda: len(str(X.parse(w)))); t(lambda: X.parse(w).find({"a": {"a": 1}}))
