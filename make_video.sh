#!/bin/bash
# avara: makes a narrated film with music about a topic. (README.md)
#   ./make_video.sh TEXT.txt NAME [--mood "..."] [--colors SCHEME] [--series NAME] [--minutes 3] [--writer 'COMMAND']
#        TEXT.txt: anything written about the topic. The story is written to films/NAME/story.json, unless it is there already: edit it and run again.
#        SCHEME: a name from colors.py, a JSON file of roles, or background,main,accent as RRGGBB. Without it the series, the creator's
#        preferences or the subject decides (color_world.py)
#   options for the picture:   --draft (640 x 360, 12 per second)   --height 1080 (default)   --fps 30 (default)
#   --now   does not wait for alasin's work (else: two free looks, 60 s apart), and draws only 2 pieces at a time
# The full-size picture is drawn in pieces by the job queue batchli, or, where batchli is not installed, by this script itself.
# The result: films/NAME/NAME.mp4 (or NAME-draft.mp4), with subtitles.
set -euo pipefail
cd "$(dirname "$(readlink -f "$0")")"
[ $# -ge 2 ] || { sed -n '2,9p' "$0"; exit 2; }
SOURCE=$1 NAME=$2; shift 2
HEIGHT=1080 FPS=30 DRAFT= NOW= TOGETHER=4 WRITE=()
while [ $# -gt 0 ]; do
  case $1 in
    --draft) DRAFT=1; shift ;;
    --now) NOW=1 TOGETHER=2; shift ;;
    --height) HEIGHT=$2; shift 2 ;;
    --fps) FPS=$2; shift 2 ;;
    --mood|--colors|--series|--audience|--minutes|--writer) WRITE+=("$1" "$2"); shift 2 ;;
    *) echo "There is no option $1"; exit 2 ;;
  esac
done
[[ $NAME =~ ^[a-z0-9-]+$ ]] || { echo "NAME: small letters, digits and -"; exit 2; }
F=films/$NAME W=films/$NAME/work
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 PYTHONWARNINGS=ignore
QUEUE=; ! command -v batchli >/dev/null || QUEUE=1          # only a missing batchli is replaced: if it is there but does not answer, say so
free() {
  local queue=
  [ -z "$QUEUE" ] || queue=$(timeout 60 batchli status) || return 2   # no answer from the queue: not free
  ! grep -q 'project=/home/jyrki/alasin[^ ]* state=\(running\|waiting\)' <<< "$queue" && ! ps -eo pcpu,comm,args | awk '$1 > 20 && $2 !~ /tmux|claude|node|bash/ && /\/home\/jyrki\/alasin/ { f = 1 } END { exit !f }'       # alasin and its sister projects
}
wait_for_alasin() {
  local seen=0 looks=0 silent=0 state
  [ -z "$NOW" ] || return 0
  while [ $seen -lt 2 ]; do
    state=0; free || state=$?
    if [ $state = 0 ]; then seen=$((seen + 1)); else seen=0; fi
    if [ $state = 2 ]; then silent=$((silent + 1)); else silent=0; fi
    if [ $silent -ge 3 ]; then
      echo "batchli does not answer, so nobody knows if alasin is at work. See: systemctl --user status batchlid. With --now the film is made without waiting." >&2; exit 1
    fi
    looks=$((looks + 1))
    [ $((looks % 10)) -ne 1 ] || echo "$(date +%T) waiting for alasin's work, free looks: $seen"
    [ $seen -ge 2 ] || sleep 60
  done
}
draw_here() {                                              # the pieces without batchli: START... ; $COPY/pieces/START.mp4
  local all=$# most ticker began=$SECONDS bad=0
  most=$(awk -v cores="$(env -u OMP_NUM_THREADS nproc)" -v most=$TOGETHER '/^MemAvailable/ { m = int($2 / 1048576 / 2); n = int(cores / 2)      # a piece: 2 cores, 0.7 GiB
    if (m < n) n = m; if (most < n) n = most; print (n < 1 ? 1 : n) }' /proc/meminfo)
  mkdir -p "$COPY/pieces"
  echo "$(date +%T) batchli is not installed: drawing $all pieces here, $most at a time"
  while sleep 60 && kill -0 $$ 2>/dev/null; do echo "$(date +%T) $(find "$COPY/pieces" -name '[0-9]*.mp4' ! -name '*.part*' | wc -l) of $all pieces drawn, $((SECONDS - began)) s"; done &
  ticker=$!
  printf '%s\n' "$@" | COPY=$COPY HEIGHT=$HEIGHT FPS=$FPS PIECE=$PIECE xargs -P "$most" -I{} bash -c '
    draw() { nice -n 19 python3 "$COPY/film.py" "$COPY/film" --final --height "$HEIGHT" --fps "$FPS" --from "$1" --to $(($1 + PIECE)) \
      --out "$COPY/pieces/$1.mp4" > "$COPY/pieces/$1.txt" 2>&1; }
    draw {} || draw {} || { echo "The piece from {} s failed:"; tail -5 "$COPY/pieces/{}.txt"; exit 1; }' || bad=1
  kill $ticker 2>/dev/null || true; wait $ticker 2>/dev/null || true
  [ $bad = 0 ] || { echo "Not all pieces could be drawn. What they said: $COPY/pieces/*.txt"; return 1; }
  echo "$(date +%T) $all pieces drawn, $((SECONDS - began)) s"
}
mkdir -p "$W"
if [ -f "$F/story.json" ]; then
  [ ${#WRITE[@]} -eq 0 ] || echo "$F/story.json is there already: ${WRITE[*]} not used. Remove it to have a new one written."
else
  python3 write_story.py "$SOURCE" "$F" "${WRITE[@]}"      # (the local model runs on another machine)
fi
python3 story.py "$F"
nice -n 19 python3 photos.py "$F"                        # (the depth of the photographs in films/NAME/photos, once)
python3 maps.py "$F"                                       # (from OpenStreetMap, once; only if there is a map in the story)
wait_for_alasin
nice -n 19 ~/kokoro/kokoro/.venv/bin/python narrate.py "$F"
nice -n 19 python3 judge.py "$F" words
nice -n 19 python3 music.py "$F"
nice -n 19 python3 judge.py "$F" levels speech || echo "(the film is made all the same)"
total=$(python3 -c "import json; print(json.load(open('$W/timeline.json'))['total'])")
if [ -n "$DRAFT" ]; then
  OUT=$F/$NAME-draft.mp4
  nice -n 19 python3 film.py "$F" --to "$total" --out "$W/picture.mp4"
else                                                       # in pieces of 15 s, from a copy: later edits do not get into it
  OUT=$F/$NAME.mp4 COPY=$PWD/$W/final PIECE=15
  rm -rf "$COPY"; mkdir -p "$COPY/film/work"
  cp ./*.py "$COPY/"; cp "$F"/story.json "$COPY/film/"; cp "$W/timeline.json" "$W/flashes.json" "$COPY/film/work/"
  [ ! -f "$W/heard.npz" ] || cp "$W/heard.npz" "$COPY/film/work/"     # (voice and music, for the pictures that show the sound)
  cp -r data "$COPY/"; [ ! -d "$F/maps" ] || cp -r "$F/maps" "$COPY/film/"
  [ ! -d "$F/photos" ] || cp -r "$F/photos" "$COPY/film/"
  [ ! -d neural ] || cp -r neural "$COPY/"
  [ ! -f "$F/pictures_more.py" ] || cp "$F/pictures_more.py" "$COPY/film/"
  starts=$(python3 -c "import math; print(*range(0, math.ceil($total), $PIECE))")
  if [ -n "$QUEUE" ]; then
    RUN=film-$NAME-$(date +%m%d-%H%M%S)
    batchli run --name "$RUN" -j $TOGETHER --cpus 1 "nice -n 19 python3 $COPY/film.py $COPY/film --final --height $HEIGHT --fps $FPS --from {} --to \$(({} + $PIECE)) --out \$BATCHLI_OUTPUT_DIR/piece.mp4" ::: $starts || true
    until batchli wait "$RUN" --timeout 9m; do batchli status | grep -q "run=$RUN " || break; done
    for s in $starts; do
      p=$(ls -t ~/.local/state/batchli/projects/*/"$RUN"/g*/"$s"/a*/output/piece.mp4 2>/dev/null | head -1) || true
      [ -n "$p" ] || { echo "The piece from $s s is missing. See: batchli logs $RUN, or systemctl --user status batchlid" >&2; exit 1; }
      echo "file '$p'"
    done > "$W/pieces.txt"
  else
    draw_here $starts
    for s in $starts; do echo "file '$COPY/pieces/$s.mp4'"; done > "$W/pieces.txt"
  fi
  ffmpeg -v error -y -f concat -safe 0 -i "$W/pieces.txt" -c copy "$W/picture.mp4"
fi
title=$(python3 -c "import json; print(json.load(open('$F/story.json'))['title'])")
ffmpeg -v error -y -i "$W/picture.mp4" -i "$W/mix.wav" -i "$W/narration.srt" -map 0:v -map 1:a -map 2:s -c:v copy -c:a aac -b:a 192k -c:s mov_text \
  -metadata:s:a:0 language=eng -metadata:s:s:0 language=eng -metadata title="$title" -movflags +faststart "$W/joined.mp4"
mv "$W/joined.mp4" "$OUT"
ls -l "$PWD/$OUT"
