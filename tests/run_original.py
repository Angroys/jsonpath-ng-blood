"""Runs the tests of jsonpath-ng against this package.

Usage: run_original.py FOLDER, the extracted source archive of jsonpath-ng 1.18.0.
It needs pytest and hypothesis. The tests are copied to a temporary folder with the package renamed.
Left out are the tests of PLY, its tables, the documentation, PyInstaller and type annotations.
"""
import os, pathlib, re, shutil, subprocess, sys, tempfile

source = pathlib.Path(sys.argv[1]) / "tests"
here = pathlib.Path(__file__).resolve().parent.parent
SKIP = ("pyinstaller", "test_type_annotations", "test_ply_cache.py", "test_ply_tables_current.py", "test_docs_security.py", "test_check_v2_deprecation_ids.py")
FIXTURE = '''
import pytest
@pytest.fixture
def benchmark():
    """Runs the benchmarks once, as tests."""
    class Once:
        def __call__(self, f, *a, **k): return f(*a, **k)
        def pedantic(self, f, args=(), kwargs=None, setup=None, **_):
            args, kwargs = (setup and setup()) or (args, kwargs)
            return f(*args, **(kwargs or {}))
    return Once()
'''
with tempfile.TemporaryDirectory() as folder:
    tests = pathlib.Path(folder) / "tests"
    shutil.copytree(source, tests, ignore=lambda _, names: [n for n in names if n in SKIP])
    for file in tests.rglob("*.py"):
        file.write_text(re.sub(r"\bjsonpath_ng\b", "jsonpath_ng_blood", file.read_text()))
    (pathlib.Path(folder) / "once.py").write_text(FIXTURE)
    path = os.pathsep.join([str(here), folder])
    sys.exit(subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "-p", "once", "tests"], cwd=folder, env=os.environ | {"PYTHONPATH": path}).returncode)
