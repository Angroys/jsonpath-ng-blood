# jsonpath-ng-blood

jsonpath-ng 1.18.0 rebuilt in Blood, for Python 3.11 and newer. The modules,
classes, functions, arguments, results, warnings and errors are those of the original, under the
import name `jsonpath_ng_blood`.

```python
from jsonpath_ng_blood.ext import parse

data = {"book": [{"title": "A", "price": 5}, {"title": "B", "price": 20}]}
[m.value for m in parse("$.book[?@.price < 10].title").find(data)]   # ['A']
[str(m.full_path) for m in parse("$..title").find(data)]             # ['book.[0].title', 'book.[1].title']
```

The library in `src/` lexes, parses, evaluates, changes and prints. It works on Python's own objects
through Python's C API. The Python files hold the classes and load the library with `ctypes`.

## Install

Needs a Mac with Apple silicon, macOS 15 or later. No compiler, no Blood and no setup. Download the `.whl` file from the
[latest release](../../releases/latest), then:

```sh
pip install jsonpath_ng_blood-1.18.0-py3-none-macosx_15_0_arm64.whl
```

Your code stays the same: `import jsonpath_ng` now uses this version, whether or not the original is installed.

- `BLOOD_OFF=jsonpath_ng` in the environment uses the original for one run, if it is installed.
- `pip uninstall jsonpath-ng-blood` brings the original back.

The original's own tests, run on the installed package with `import jsonpath_ng` unchanged: 1,598 pass; 4 more check the tables of the PLY parser generator, which is not used here.
In one mixed task with equal results it took 0.822 ms, the original 6.32 ms, with a peak memory of 26 MB against 32 MB
(fastest runs, Python 3.13, M4 Mac). More cases, also slower ones, are under the measurements below.

## Build

    BLOOD=/path/to/blood ./build.sh     # writes jsonpath_ng_blood/libjpng.dylib (or .so)
    pip install .

It has been built and tested on macOS (arm64) with Python 3.12 only. It needs a 64-bit CPython with
the usual lock; free-threaded builds are refused with an `ImportError`.

## Tests

    python tests/run_original.py FOLDER       # the original's own tests, from its source archive
    python tests/compare.py SEED SECONDS      # random queries and data, against the installed original
    python tests/odd.py PACKAGE               # odd uses; compare the output for both packages
    python tests/hostile.py jsonpath_ng_blood # deep data and expressions on small stacks
    python tests/leaks.py                     # memory and threads

1598 of the original's tests pass and 2 are expected failures, as with the original. That includes its
23 benchmarks, run once each. Five groups cannot apply and are left out: PLY, its tables, the
documentation, PyInstaller and type annotations.

## Differences

- There is no PLY inside. `_ply`, `_ply_tables`, the `parser` attribute of parsers and the `t_*` and `p_*`
  methods do not exist. A subclass that defines such rules, `tokens`, `literals` or `precedence` raises
  `NotImplementedError`. Subclasses that change `tokenize`, `parse` or `parse_token_stream` work.
- Private helpers such as `Fields._find_base` or `Index._pad_value` do not exist, and overriding
  `Fields.get_field_datum`, `Fields.reified_fields` or `SortedThis._compare` has no effect.
- `vars()` of a match is a copy.
- An expression that was damaged by hand (an attribute deleted or set to a wrong type) can fail earlier.
- Very deep expressions and paths work where the original reaches Python's recursion limit.
- Creating an element at an index above 2**63 is a `ValueError` instead of running out of memory.

## Speed and memory

Milliseconds of processor time, median of 11 runs in one process, Apple silicon, Python 3.12, on a busy
machine: read them as rough. Small data has 3 books, large data 2000 (`bench.py`).

| Case | Original | Blood |
| --- | ---: | ---: |
| parse `$.store.book[*].title` | 0.226 | 0.0020 |
| the same with one parser object reused | 0.101 | 0.0017 |
| find `$.store.book[*].title`, small | 0.0088 | 0.0014 |
| find `$..price`, small | 0.0392 | 0.0018 |
| find `$.store.book[*].title`, large | 3.55 | 0.60 |
| find `$..price`, large | 24.0 | 0.75 |
| find `$.store.book[?@.price < 10].title`, large | 4.09 | 0.27 |
| find `$..*`, large | 33.8 | 4.24 |
| find and print every full path, large | 13.6 | 4.54 |
| update `$..price`, large | 4.82 | 1.05 |
| filter `$.store.book[?@.price < 50]`, large | 4.41 | 0.63 |

A new parser is made on every `parse()` in both; most of the original's parse time is spent on that.
The path of a match becomes an object when it is read, while the original always makes it.

A process that keeps 180,003 matches of `$..*` peaks at 78 MB (original: 94 MB), and at 102 MB (96 MB)
once every path has been read. The rest of the difference is working memory of the search.

## Credit and licence

A port of [jsonpath-ng](https://github.com/jsonpath-ng/jsonpath-ng) by Tomas Aparicio, Kurt McKee and
contributors. Apache License 2.0, like the original: see `LICENSE` and `NOTICE`.
