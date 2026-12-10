# One command per stage of a scripted video. Run from scripted/:
#   bash kit/tools/build.sh <name> <v> check    one still per page (n=8) + contact sheets -> videos/<name>/check_<v>/sheet_*.png
#   bash kit/tools/build.sh <name> <v> mix      sound: effects + music + voice -> videos/<name>/sound/mix_<v>.wav (-14 LUFS)
#   bash kit/tools/build.sh <name> <v> final    mix, then 6 parallel render chunks (PARTS=n to change; n=32, fixed lights, x264 medium crf 16), joined -> videos/<name>/out/<name>_<v>.mp4
# The voice comes first, on its own (it may bill credits): cd videos/<name> && python ../../kit/tools/voice.py <v> [--edge]
set -eo pipefail
NAME=$1; V=$2; WHAT=$3; KIT=$(cd "$(dirname "$0")/.." && pwd); DIR="$KIT/../videos/$NAME"
[ -n "$CHROME_PATH" ] || [ ! -f "$KIT/../../.env" ] || export CHROME_PATH="$(grep -m1 '^CHROME_PATH=' "$KIT/../../.env" | cut -d= -f2- | tr -d '\r')"   # root .env
[ -n "$CHROME_PATH" ] || [ ! -f "C:/Program Files/Google/Chrome/Application/chrome.exe" ] || export CHROME_PATH="C:/Program Files/Google/Chrome/Application/chrome.exe"
cd "$DIR"; mkdir -p sound out
SCHED() { node --input-type=module -e "import {pathToFileURL} from 'node:url'; const m = await import(pathToFileURL('sched_$V.js').href); $1"; }
T=$(SCHED "console.log(m.total)")
R() { node "$KIT/render.mjs" --name="$NAME" --v="$V" "$@"; }
mix() {
  [ -f sound/sfx/pop.wav ] || python "$KIT/tools/audio.py" sfx
  node "$KIT/tools/cues.mjs" $V
  python "$KIT/tools/audio.py" music $(python -c "print(round($T + 10))")
  python "$KIT/tools/audio.py" bus $T sound/sfx_bus_$V.wav
  python "$KIT/mix.py" sound/cues_$V.json sound/mix_$V.wav | tail -1
}
case $WHAT in
  check)
    TS=$(SCHED "const P = m.PAGES; console.log(P.map((p, i) => ((p.at + (i + 1 < P.length ? P[i + 1].at : m.total)) / 2 + 1.5).toFixed(1)).join(','))")
    rm -rf check_$V; R --stills=$TS --n=8 --out=check_$V | tail -1
    F=($(ls check_$V/*.png | sort -V)); for ((i=0; i<${#F[@]}; i+=16)); do bash "$KIT/tools/sheet.sh" check_$V/sheet_$((i/16)).png 4 "${F[@]:i:16}"; done
    ls check_$V/sheet_*.png ;;
  mix) mix ;;
  final)
    mix
    N=${PARTS:-6}; rm -f out/part_*.mp4 out/part_*.log; : > out/parts.txt   # the CPU is the limit: about one chunk per 3 CPU threads
    for ((i=0; i<N; i++)); do
      A=$(python -c "print(round($i*$T/$N))"); B=$(python -c "print($T if $i == $N - 1 else round(($i+1)*$T/$N))")
      R --video --lj=0 --n=32 --preset=medium --from=$A --to=$B --out=out/part_$i.mp4 > out/part_$i.log 2>&1 &
      echo "file 'part_$i.mp4'" >> out/parts.txt
    done
    wait
    for ((i=0; i<N; i++)); do grep -q "video ->" out/part_$i.log || { echo "chunk $i failed:"; tail -3 out/part_$i.log; exit 1; }; done
    ffmpeg -v error -y -f concat -safe 0 -i out/parts.txt -i sound/mix_$V.wav -map 0:v -map 1:a -c:v copy -c:a aac -b:a 192k -shortest out/${NAME}_$V.mp4
    rm out/part_*.mp4; echo "video -> videos/$NAME/out/${NAME}_$V.mp4" ;;
  *) echo "usage: bash kit/tools/build.sh <name> <v> check|mix|final"; exit 1 ;;
esac
