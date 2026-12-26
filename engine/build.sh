#!/bin/bash
# Makes engine/built: a copy of pajupilli/ambient with patch.py applied (room for the speaker, notes for the lights). pajupilli itself is only read.
#   engine/build.sh [FOLDER]      FOLDER: another place for the result
# If pajupilli has changed so much that the patch no longer fits, it stops and the last good copy stays.
set -euo pipefail
HERE=$(dirname "$(readlink -f "$0")") FROM=~/pajupilli OUT=${1:-$HERE/built}
T=$(mktemp -d "${TMPDIR:-/tmp}/engine-XXXXXX"); trap 'rm -rf "$T"' EXIT
mkdir -p "$T/ambient/build"; ln -s "$FROM/src" "$T/src"; cd "$T/ambient"
cp -p "$FROM"/ambient/{engine.cc,registry.cc,registry.h,portability.h,flutenotes_data.h,check.mjs,guide.mjs,build.sh,tones.bin} .
cp -p "$FROM"/ambient/build/*.o build/ 2>/dev/null || true          # what has not changed is not compiled again
cp "$HERE"/{speech,onsets,instruments}.mjs .
python3 "$HERE/patch.py" .
sed -i '/pack.py/d' build.sh                                        # (the web page is not needed)
command -v em++ >/dev/null || . ~/emsdk/emsdk_env.sh >/dev/null 2>&1
nice -n 19 ./build.sh > log.txt 2>&1 || { tail -30 log.txt; exit 1; }
rm -rf "$OUT.new"; mkdir -p "$OUT.new/build"
cp check.mjs guide.mjs speech.mjs onsets.mjs instruments.mjs tones.bin "$OUT.new/"; cp build/engine.wasm "$OUT.new/build/"
rm -rf "$OUT"; mv "$OUT.new" "$OUT"; echo "built $OUT"
