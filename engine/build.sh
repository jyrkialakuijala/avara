#!/bin/bash
# Makes engine/built: a copy of pajupilli/ambient with patch.py applied (room for the speaker, notes for the lights, percussion for the pictures). pajupilli itself is only read.
#   engine/build.sh [FOLDER]      FOLDER: another place for the result; a folder with something else in it is left alone
# If pajupilli has changed so much that the patch no longer fits, it stops and the last good copy stays.
set -euo pipefail
HERE=$(dirname "$(readlink -f "$0")") FROM=~/pajupilli OUT=$(realpath -m "${1:-$HERE/built}") NEW=
if [ -e "$OUT" ] && ! { [ -f "$OUT/check.mjs" ] && [ -f "$OUT/build/engine.wasm" ]; } && [ -n "$(ls -A "$OUT")" ]; then
  echo "$OUT is there already and is no engine: nothing done" >&2; exit 1
fi
STAMP=$(cd "$HERE" && cat patch.py percussion.py {speech,onsets,instruments,strikes}.mjs | sha256sum | cut -d' ' -f1)      # (music.py compares it)
T=$(mktemp -d "${TMPDIR:-/tmp}/engine-XXXXXX"); trap 'rm -rf "$T" ${NEW:+"$NEW"}' EXIT
mkdir -p "$T/ambient/build"; ln -s "$FROM/src" "$T/src"; cd "$T/ambient"
cp -p "$FROM"/ambient/{engine.cc,registry.cc,registry.h,portability.h,flutenotes_data.h,check.mjs,guide.mjs,build.sh,tones.bin} .
cp -p "$FROM"/ambient/build/*.o build/ 2>/dev/null || true          # what has not changed is not compiled again
cp "$HERE"/{speech,onsets,instruments,strikes}.mjs .
python3 "$HERE/patch.py" .
sed -i '/pack.py/d' build.sh                                        # (the web page is not needed)
sed -i 's|find \.\./src \.|find ../src/ .|' build.sh; grep -q 'find ../src/ \.' build.sh || { echo "ambient/build.sh looks for changed headers in another way now: see to it that it follows the link src" >&2; exit 1; }      # (src is a link here, and find goes into it only with the slash: else old objects are kept that do not fit the new headers)
command -v em++ >/dev/null || . ~/emsdk/emsdk_env.sh >/dev/null 2>&1
nice -n 19 ./build.sh > log.txt 2>&1 || { tail -30 log.txt; exit 1; }
mkdir -p "$(dirname "$OUT")"; NEW=$(mktemp -d "$OUT.new-XXXXXX"); chmod 755 "$NEW"; mkdir "$NEW/build"
nice -n 19 python3 "$HERE/percussion.py" "$NEW"
cp check.mjs guide.mjs speech.mjs onsets.mjs instruments.mjs strikes.mjs tones.bin "$NEW/"; cp build/engine.wasm "$NEW/build/"; echo "$STAMP" > "$NEW/stamp"
node "$NEW/check.mjs" -wav="$T/try.wav" -secs=1 > log.txt 2>&1 || { echo "the new engine does not run, the old one stays:" >&2; head -c 600 log.txt >&2; exit 1; }
rm -rf "$OUT"; mv "$NEW" "$OUT"; NEW=; echo "built $OUT"
