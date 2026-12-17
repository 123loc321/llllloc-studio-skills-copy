#!/bin/zsh
# yt.sh <url> <folder> <filename.mp4> <start-end e.g. 0:10-0:40>
url="$1"; d="$2"; n="$3"; r="$4"; mkdir -p "$d"; f="$d/$n"; [[ -f "$f" ]] && { echo "SKIP $n"; exit 0; }
t="$d/_yt_${n:r}"
yt-dlp -q --no-warnings -f "bv*[height<=2160]" -S "res,fps" --download-sections "*$r" -o "$t.%(ext)s" "$url" || { echo "FAIL yt $n"; exit 1; }
src=$(ls "$t".* | head -1)
ffmpeg -v error -y -i "$src" -map 0:v:0 -an -c:v libx264 -preset slow -crf 15 -pix_fmt yuv420p -movflags +faststart "$f" || { echo "FAIL conv $n"; exit 1; }
mkdir -p "$d/_DELETE/web codec originals"; mv "$src" "$d/_DELETE/web codec originals/"
echo "OK $n $(ffprobe -v error -select_streams v:0 -show_entries stream=codec_name,width,height,r_frame_rate -of csv=p=0 "$f") $(ffprobe -v error -show_entries format=duration -of csv=p=0 "$f")"
