#!/bin/sh
# Builds the library. BLOOD is the compiler (default: `blood` on the PATH).
set -e
cd "$(dirname "$0")"
export BLOOD_DB="$PWD/db"
case "$(uname)" in Darwin) ext=dylib ;; *) ext=so ;; esac
"${BLOOD:-blood}" load src
"${BLOOD:-blood}" build jpng --emit cdylib -o "jsonpath_ng_blood/libjpng.$ext"
