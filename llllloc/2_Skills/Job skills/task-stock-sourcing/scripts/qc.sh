#!/bin/zsh
# qc.sh <beat folder> <out folder> : 3 frames (5%, 50%, 95%) of every clip in one labelled sheet, to look for text, logos, bars
here=${0:A:h}; d="$1"; out="$2/${1:t}"; mkdir -p "$out"
for f in "$d"/B*.mp4; do n=${f:t:r}; dur=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$f")
 for p in 0.05 0.5 0.95; do t=$(python3 -c "print($dur*$p)"); ffmpeg -v error -y -ss $t -i "$f" -frames:v 1 -vf scale=480:-2 "$out/${n}_$p.jpg"; printf "%s\t%s\n" "$out/${n}_$p.jpg" "${n:0:40} @$p"; done; done | python3 -P "$here/sheet.py" "$2/QC_${1:t}.jpg" "QC ${1:t}" && sips -Z 1400 "$2/QC_${1:t}.jpg" >/dev/null
