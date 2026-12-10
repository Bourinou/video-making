# usage: sheet.sh out.png cols file...
out=$1; cols=$2; shift 2; i=0; mkdir -p /tmp/sh_$$; for f in "$@"; do cp "$f" /tmp/sh_$$/$(printf %03d $i).png; i=$((i+1)); done
rows=$(( (i + cols - 1) / cols ))
ffmpeg -v error -y -framerate 1 -i /tmp/sh_$$/%03d.png -vf "scale=640:360,tile=${cols}x${rows}" -frames:v 1 "$out"; rm -rf /tmp/sh_$$
