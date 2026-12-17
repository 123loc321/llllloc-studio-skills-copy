#!/bin/zsh
# dl.sh <url> <folder> <filename.mp4> : download, make H.264 MP4 if needed, print probe line
url="$1"; d="$2"; n="$3"; mkdir -p "$d"; f="$d/$n"
[[ -f "$f" ]] && { echo "SKIP exists $n"; exit 0; }
tmp="$d/_dl_${n}"; curl -sL --retry 3 -o "$tmp" "$url" || { echo "FAIL dl $n"; exit 1; }
v=$(ffprobe -v error -select_streams v:0 -show_entries stream=codec_name -of csv=p=0 "$tmp" | head -1)
[[ -z "$v" ]] && { echo "FAIL novideo $n"; mv "$tmp" "$d/_FAILED_$n"; exit 1; }
if [[ "$v" == h264 && "${tmp:e:l}" == mp4 ]]; then mv "$tmp" "$f"
else
  ffmpeg -v error -y -i "$tmp" -map 0:v:0 -map '0:a:0?' -c:v libx264 -preset slow -crf 15 -pix_fmt yuv420p -c:a aac -b:a 256k -movflags +faststart "$f" || { echo "FAIL convert $n"; exit 1; }
  mkdir -p "$d/_DELETE/original codec"; mv "$tmp" "$d/_DELETE/original codec/${n:r}_orig_$v"
fi
echo "OK $n $(ffprobe -v error -select_streams v:0 -show_entries stream=codec_name,width,height,r_frame_rate -of csv=p=0 "$f") $(ffprobe -v error -show_entries format=duration -of csv=p=0 "$f")"
