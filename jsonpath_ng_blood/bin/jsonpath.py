#!/usr/bin/python
"""The command line tool."""

from __future__ import annotations

import argparse
import glob
import json
import sys

from jsonpath_ng_blood.parser import parse

_HELP = """
        Quick JSONPath reference
        (see more at https://github.com/jsonpath-ng/jsonpath-ng/)

        atomics:
            $              - root object
            `this`         - current object

        operators:
            path1.path2    - same as xpath /
            path1|path2    - union
            path1..path2   - somewhere in between

        fields:
            fieldname       - field with name
            *               - any field
            [_start_?:_end_?] - array slice
            [*]             - any array index
    """


def main() -> None:
    cli = argparse.ArgumentParser(
        description="Search JSON files (or stdin) according to a JSONPath expression.",
        formatter_class=argparse.RawTextHelpFormatter,
        epilog=_HELP,
    )
    cli.add_argument("expression", help="A JSONPath expression.")
    cli.add_argument("files", metavar="file", nargs="*", help="Files to search (if none, searches stdin)")
    args = cli.parse_args(sys.argv[1:])
    expression = parse(args.expression)

    def search(file):
        for match in expression.find(json.load(file)):
            print(json.dumps(match.value))

    if not args.files:
        search(sys.stdin)
    for pattern in args.files:
        for name in glob.glob(pattern):
            with open(name) as file:
                search(file)


if __name__ == "__main__":
    main()
