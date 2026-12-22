#!/bin/sh
# Mix narration audio/pm_line_XX.wav and music audio/pm_music.wav onto the silent master ../philosophy_of_math_silent.mp4,
# holding the last frame HOLD s so the last line can finish. Output ../philosophy_of_math.mp4.
# Same chain as classical_particles/videos/code/mix_paper.sh: voice compressed 4:1 and raised 10 dB; music about -6 dB,
# ducked under the voice; loudness normalised to -8 LUFS (social platforms).
# Order: render (philosophy_of_math_render.py) -> narration -> music -> this script.
set -e
cd "$(dirname "$0")"
SRC=${SRC:-../philosophy_of_math_silent.mp4}
STARTS="0.3 3.4 7.5 13.3 16.9 20.4"
HOLD=2.5
END=24.5

inputs=""; chains=""; labels=""; i=0
for s in $STARTS; do
  f=$(printf 'audio/pm_line_%02d.wav' $i)
  inputs="$inputs -i $f"
  ms=$(echo "$s*1000/1" | bc)
  chains="$chains[$((i+2)):a]aresample=48000,adelay=${ms}|${ms},apad[v$i];"
  labels="$labels[v$i]"
  i=$((i+1))
done

ffmpeg -y -loglevel error -i $SRC -i audio/pm_music.wav $inputs -filter_complex "\
[0:v]tpad=stop_mode=clone:stop_duration=$HOLD[vid];\
$chains\
${labels}amix=inputs=$i:normalize=0,pan=stereo|c0=c0|c1=c0,acompressor=threshold=-26dB:ratio=4:attack=5:release=120:makeup=6,volume=10dB,asplit=2[voice][key];\
[1:a]aresample=48000,atrim=0:$END,volume=-6dB,afade=t=in:st=0:d=2,afade=t=out:st=$(echo "$END-3" | bc):d=3[mus];\
[mus][key]sidechaincompress=threshold=0.05:ratio=2:attack=80:release=600[ducked];\
[voice][ducked]amix=inputs=2:normalize=0:duration=first,atrim=0:$END,alimiter=limit=0.95:level=false,loudnorm=I=-8:TP=-0.8:LRA=7,aresample=48000,alimiter=limit=0.75:level=false[aout]" \
  -map "[vid]" -map "[aout]" -c:v libx264 -crf 16 -preset slow -pix_fmt yuv420p -c:a aac -b:a 192k -movflags +faststart -t $END ../philosophy_of_math.mp4
echo "wrote ../philosophy_of_math.mp4"
