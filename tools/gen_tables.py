"""Development only: writes src/tables.blood from the parse tables that ship with jsonpath-ng 1.18.0.

The tables are data that PLY generated from the grammar. Using the same tables keeps every
precedence and conflict decision identical. Not needed to build or use the package.
"""
import sys
from jsonpath_ng._ply_tables import ext_parser_table as X, parser_table as B

terms = sorted({t for r in X._lr_action.values() for t in r} | {"~"})
nts = sorted({t for r in X._lr_goto.values() for t in r})
ext = [p[0] for p in X._lr_productions]
out = ["/// LALR(1) tables of jsonpath-ng's two grammars. Written by tools/gen_tables.py; do not edit.",
       "namespace jpng", ""]


def arr(name, ty, xs):
    out.append(f"const {name}: [{ty}; {len(xs)}] = [")
    for i in range(0, len(xs), 24):
        out.append("    " + ", ".join(map(str, xs[i:i + 24])) + ",")
    out.append("]")


for i, t in enumerate(terms):
    nm = {"$": "DOLLAR", "$end": "END", "!": "BANG", "&": "AMP", "(": "LPAR", ")": "RPAR", "*": "STAR", "+": "PLUS",
          ",": "COMMA", "-": "MINUS", ".": "DOT", "/": "SLASH", ":": "COLON", "?": "QUESTION", "@": "AT", "[": "LBRA",
          "]": "RBRA", "|": "BAR", "~": "TILDE"}.get(t, t)
    out.append(f"const T_{nm}: u8 = {i}")
out += [f"const NTERM: u64 = {len(terms)}", f"const NNONT: u64 = {len(nts)}", ""]
for pre, T in (("B", B), ("X", X)):
    n = max(T._lr_action) + 1
    act, dflt, go = [], [], []
    for s in range(n):
        row = T._lr_action.get(s, {})
        act += [32767 if row.get(t) is None else row[t] for t in terms]
        vals = list(row.values())
        dflt.append(vals[0] if len(vals) == 1 and vals[0] is not None and vals[0] < 0 else 0)
        g = T._lr_goto.get(s, {})
        go += [g.get(t, 0) for t in nts]
    arr(pre + "_ACTION", "i16", act)
    arr(pre + "_DEFAULT", "i16", dflt)
    arr(pre + "_GOTO", "i16", go)
    # Rule numbers are those of the extended grammar, which contains the basic one.
    arr(pre + "_RULE", "u8", [ext.index(p[0]) for p in T._lr_productions])
arr("RULE_LEN", "u8", [p[2] for p in X._lr_productions])
arr("RULE_LHS", "u8", [nts.index(p[1]) if p[1] in nts else 0 for p in X._lr_productions])
open(sys.argv[1], "w").write("\n".join(out) + "\n")
print(terms)
