#!/usr/bin/env bash
# Montagem final: concatena os blocos, sincroniza o áudio e exporta os entregáveis.
set -euo pipefail
cd "$(dirname "$0")/.."
OUT=entregas
mkdir -p "$OUT/clipes"
printf "file '%s'\n" shot_A.mp4 shot_B.mp4 shot_D.mp4 shot_E.mp4 shot_F.mp4 shot_L.mp4 > build/concat.txt
# intermediário de alta qualidade (vídeo copiado dos blocos CRF 11 + áudio PCM)
ffmpeg -y -loglevel error -f concat -safe 0 -i build/concat.txt -i build/audio.wav -map 0:v -map 1:a \
  -c:v copy -c:a pcm_s16le build/master_hq.mkv
# master final: H.264 High 2 passagens ~9 Mbps (grão de película preservado, arquivo publicável)
V="-c:v libx264 -preset slow -b:v 9M -maxrate 14M -bufsize 18M -profile:v high -level 4.2 -pix_fmt yuv420p \
  -r 30 -g 60 -bf 2 -color_primaries bt709 -color_trc bt709 -colorspace bt709"
ffmpeg -y -loglevel error -i build/master_hq.mkv -map 0:v $V -pass 1 -passlogfile build/x264 -an -f null /dev/null
ffmpeg -y -loglevel error -i build/master_hq.mkv -map 0:v -map 0:a $V -pass 2 -passlogfile build/x264 \
  -c:a aac -b:a 256k -ar 48000 -movflags +faststart -metadata title="Salvador pelo Avesso" \
  -metadata artist="JOVEMRARO" -metadata comment="ALÉM DO QUE SE VÊ" \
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
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-ss', f'{a}', '-i', 'build/master_hq.mkv',
                    '-t', f'{b - a}', '-c:v', 'libx264', '-preset', 'slow', '-crf', '20', '-pix_fmt', 'yuv420p',
                    '-c:a', 'aac', '-b:a', '256k', '-movflags', '+faststart', f'entregas/clipes/{name}.mp4'], check=True)
    print('clip', name)
PY
ffprobe -v error -show_entries stream=codec_name,width,height,r_frame_rate,nb_frames,sample_rate,channels:format=duration,size,bit_rate \
  -of default=nw=1 "$OUT/SALVADOR_PELO_AVESSO_JOVEMRARO_FINAL.mp4"
