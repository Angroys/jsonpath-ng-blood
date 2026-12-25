"""Writes src/api.blood from the names of the table in jsonpath_ng_blood/_native.py. Development only."""
import pathlib, re, sys
here = pathlib.Path(__file__).resolve().parent.parent
names = (here / "tools" / "api_names.txt").read_text().split()
out = ["/// The table that _native.py fills. Written by tools/gen_api.py from tools/api_names.txt.", "namespace jpng", "",
 "/// The address of the table: words of 8 bytes, first the functions, then the objects.", "@derive(Copy)", "pub struct Api { at: u64 }", ""]
for i, n in enumerate(names):
    if n == "kinds": out.append(f"/// The expression classes, by kind. The first is the base class.\npub fn Api.kinds(a: Api, kind: u64) -> u64 needs {{ std.Unsafe }} {{ std.ffi.Ptr.from_raw<u64>(a.at).read_at({i} + kind) }}")
    else: out.append(f"pub fn Api.{n}(a: Api) -> u64 needs {{ std.Unsafe }} {{ std.ffi.Ptr.from_raw<u64>(a.at).read_at({i}) }}")
(here / "src" / "api.blood").write_text("\n".join(out) + "\n")
