"""Times this package against the original in one process, or measures the memory of one of them.

    bench.py            medians of 11 runs, in milliseconds of processor time (other programs slow it less)
    bench.py memory PKG peak memory of a process that keeps the matches of `$..*` in the large data
"""
import copy, gc, importlib, resource, statistics, sys, time

def data(n):
    return {"store": {"book": [{"id": i, "title": f"Title {i}", "price": i % 100 + 0.5, "author": {"name": f"A{i}", "tags": ["x", "y"]}} for i in range(n)], "open": True}}

def memory(pkg):
    peak = lambda: resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / (1 << 20 if sys.platform == "darwin" else 1 << 10)
    d = data(20000)
    if pkg == "none":
        return print(f"data only: {peak():.1f} MB")
    parse = importlib.import_module(pkg + ".ext").parse
    e = parse("$..*"); before = peak()
    found = e.find(d); after = peak()
    paths = [m.path for m in found]
    print(f"{pkg}: {before:.1f} MB before, {after:.1f} MB with {len(found)} matches, {peak():.1f} MB with their paths read")

def main():
    import jsonpath_ng.ext as original, jsonpath_ng_blood.ext as blood
    import jsonpath_ng.ext.parser, jsonpath_ng_blood.ext.parser
    def once(f, n, setup):
        args = [setup() for _ in range(n)] if setup else [None] * n
        gc.collect()
        t = time.thread_time()
        for a in args: f(a)
        return (time.thread_time() - t) / n * 1e3
    def row(name, f, n, setup=None):
        # `f` makes the function for one package. The two take turns.
        a, b = f(original), f(blood)
        x = setup() if setup else None; y = copy.deepcopy(x)
        assert a(x) == b(y) and x == y, name
        runs = [(once(a, n, setup), once(b, n * 5, setup)) for _ in range(11)]
        o, m = (statistics.median(r) for r in zip(*runs))
        print(f"{name:86} {o:10.4f} {m:10.4f} {o / m:7.1f}x", flush=True)
    small, large = data(3), data(2000)
    group = sys.argv[1] if len(sys.argv) > 1 else "all"
    if group in ("all", "parse"):
        for q in ("$.store.book[*].title", "$.store.book[?@.price < 10 && @.author.name == 'A1'].title"):
            row(f"parse {q}", lambda m: lambda _: str(m.parse(q)), 30)
            row(f"parse, one parser reused: {q}", lambda m: (lambda p: lambda _: str(p.parse(q)))(m.parser.ExtendedJsonPathParser()), 30)
    for size, d, n in ("small", small, 200), ("large", large, 1):
        if group not in ("all", size): continue
        for q in ("$.store.book[0].title", "$.store.book[*].title", "$..price", "$.store.book[?@.price < 10].title", "$..*"):
            row(f"find, read value, {size}: {q}", lambda m: (lambda e: lambda _: [x.value for x in e.find(d)])(m.parse(q)), 200 if "[0]" in q else n)
        q = "$.store.book[*].title"
        row(f"find, read value and full_path as text, {size}: {q}", lambda m: (lambda e: lambda _: [(x.value, str(x.full_path)) for x in e.find(d)])(m.parse(q)), n)
        row(f"update, {size}: $..price", lambda m: (lambda e: lambda x: e.update(x, 1) and None)(m.parse("$..price")), n, lambda: copy.deepcopy(d))
        row(f"filter, {size}: $.store.book[?@.price < 50]", lambda m: (lambda e: lambda x: e.filter(lambda v: True, x) and None)(m.parse("$.store.book[?@.price < 50]")), n, lambda: copy.deepcopy(d))

if __name__ == "__main__":
    memory(sys.argv[2]) if sys.argv[1:2] == ["memory"] else main()
