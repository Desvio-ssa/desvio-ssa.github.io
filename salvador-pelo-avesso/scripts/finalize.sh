#!/usr/bin/env bash
# Montagem final: concatena os blocos, sincroniza o áudio e exporta os entregáveis.
set -euo pipefail
cd "$(dirname "$0")/.."
OUT=entregas
mkdir -p "$OUT/clipes"
printf "file '%s'\n" shot_A.mp4 shot_B.mp4 shot_D.mp4 shot_E.mp4 shot_F.mp4 shot_L.mp4 > build/concat.txt
# master com áudio (H.264 High / AAC 48 kHz, 1080x1920, 30 fps, faststart)
ffmpeg -y -loglevel error -f concat -safe 0 -i build/concat.txt -i build/audio.wav \
  -map 0:v -map 1:a -c:v libx264 -preset slow -crf 18 -profile:v high -level 4.2 -pix_fmt yuv420p \
  -r 30 -g 60 -bf 2 -color_primaries bt709 -color_trc bt709 -colorspace bt709 \
  -c:a aac -b:a 256k -ar 48000 -movflags +faststart -metadata title="Salvador pelo Avesso" \
  -metadata artist="JOVEMRARO" -metadata comment="ALÉM DO QUE SE VÊ" -shortest \
  "$OUT/SALVADOR_PELO_AVESSO_JOVEMRARO_FINAL.mp4"
# versão sem áudio (cópia do vídeo, sem nova compressão)
ffmpeg -y -loglevel error -i "$OUT/SALVADOR_PELO_AVESSO_JOVEMRARO_FINAL.mp4" -map 0:v -c copy -movflags +faststart \
  "$OUT/SALVADOR_PELO_AVESSO_JOVEMRARO_SEM_AUDIO.mp4"
# clipes individuais por cena do roteiro (corte preciso, com áudio)
python3 - <<'PY'
import subprocess, sys
sys.path.insert(0, 'scripts')
import timeline as TL
for name, a, b in TL.SCENES:
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-ss', f'{a}', '-i', 'entregas/SALVADOR_PELO_AVESSO_JOVEMRARO_FINAL.mp4',
                    '-t', f'{b - a}', '-c:v', 'libx264', '-preset', 'slow', '-crf', '18', '-pix_fmt', 'yuv420p',
                    '-c:a', 'aac', '-b:a', '256k', '-movflags', '+faststart', f'entregas/clipes/{name}.mp4'], check=True)
    print('clip', name)
PY
ffprobe -v error -show_entries stream=codec_name,width,height,r_frame_rate,nb_frames,sample_rate,channels:format=duration,size,bit_rate \
  -of default=nw=1 "$OUT/SALVADOR_PELO_AVESSO_JOVEMRARO_FINAL.mp4"
