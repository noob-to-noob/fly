#!/bin/bash
# Full build: render -> sound -> captions and compound eye -> mp4
set -e
cd "$(dirname "$0")"
python3 render.py
python3 snd.py
ffmpeg -v error -y -i snd.wav -af "aresample=192000,alimiter=limit=0.84:attack=2:release=40:level=false,aresample=48000" snd2.wav
python3 comp.py S1 FZ S2 S3 S4 S5
printf "file '%s.mp4'\n" S1 FZ S2 S3 S4 S5 > c/l.txt
ffmpeg -v error -y -f concat -i c/l.txt -c copy c/v.mp4
ffmpeg -v error -y -i c/v.mp4 -i snd2.wav -map 0:v -map 1:a -c:v copy -c:a aac -b:a 256k -shortest -movflags +faststart "What a fly sees.mp4"
echo "Done: What a fly sees.mp4"
