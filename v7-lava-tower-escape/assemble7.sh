#!/bin/bash
# version 2: effects frames (1080x1920 jpg) + captions + new mix
OUT=$1; SF=${2:-1}; NFR=${3:-1080}
SS=$(python3 -c "print(($SF-1)/24)")
DUR=$(python3 -c "print($NFR/24)")
ffmpeg -v error -y -framerate 24 -start_number $SF -i /home/user/render/frames_vfx7/f%04d.jpg \
  -f concat -safe 0 -i /home/user/render/caps7/list.txt \
  -ss $SS -t $DUR -i /home/user/audio7/mix7.wav \
  -filter_complex "[0:v]format=gbrp,split[a][b];[b]curves=all='0/0 0.64/0 1/1',gblur=sigma=28[g];[a][g]blend=all_mode=screen:all_opacity=0.45,unsharp=5:5:0.35,vignette=angle=0.45,noise=alls=5:allf=t,format=yuv420p[base];[1:v]trim=start=$SS:duration=$DUR,setpts=PTS-STARTPTS,fps=24,format=rgba[cap];[base][cap]overlay=0:0:format=auto,format=yuv420p[v];[2:a]loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000,alimiter=limit=0.82:attack=2:release=60:level=disabled[aud]" \
  -map "[v]" -map "[aud]" -t $DUR -c:v libx264 -preset slow -crf 21 -maxrate 16M -bufsize 32M -tune grain -profile:v high -pix_fmt yuv420p -r 24 \
  -c:a aac -b:a 256k -ar 48000 -movflags +faststart "$OUT"
