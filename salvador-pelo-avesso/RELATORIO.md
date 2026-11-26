# SALVADOR PELO AVESSO — JOVEMRARO · ALÉM DO QUE SE VÊ
## Relatório de produção

### 1. Limitação declarada antes de tudo

Este ambiente **não tinha nenhum gerador de vídeo por IA, nem motor de CGI ou simulador de fluidos 3D**.

- A Weave (Figma), que daria acesso a modelos como Kling e Veo, aparece como ferramenta, mas a conta **não está vinculada** a ela. Por isso nenhuma geração foi feita e nenhum crédito foi gasto.
- O filme foi produzido de ponta a ponta com o que existe de verdade aqui: Python, NumPy/OpenCV, SciPy e ffmpeg.
- **Imagem:** as imagens anexadas foram animadas por composição 2.5D e efeitos procedurais:
  - simulação real de escoamento quadro a quadro
  - shading de líquido por material
  - parallax de caminhada
  - rotação física
  - morphs líquidos
  - piscar de olhos
  - calor e reflexos em poças
- **Som:** foi inteiramente sintetizado a partir de osciladores e ruído.

O resultado é um filme completo, editado, sonorizado e exportado. Mas ele **não é** CGI fotorrealista gerado por IA. Os quadros-chave ganham vida por deformação, luz e movimento de câmera. Não há geometria 3D nova, e as pessoas nas ruas se movem pouco: passos, oscilação e deslocamento leve.

### 2. Imagens → roteiro

| Imagem anexada | Uso | Tempo |
|---|---|---|
| Corredor da Vitória invertido (pés no topo) | O Privilégio, A Contemplação, O Primeiro Sinal, A Dissolução | 00:00–00:20 |
| Rua derretendo, mãos buscando apoio | A Perda do Chão (exibida girada 180°, coerente com o mundo invertido). Na queda, a câmera gira até a orientação original. | 00:19–00:27 |
| Queda: cidade de cromo acima, favela e Farol da Barra abaixo | A Queda | 00:26–00:30 |
| Mãos na calçada, ônibus amarelo, carrinho de água | A Aterrissagem, levantar até a altura dos olhos | 00:30–00:39 |
| Caminhada: acarajé, Elevador Lacerda, ônibus Integra | O Outro Lado, O Cotidiano, aproximação do ônibus | 00:39–00:47 |
| Ônibus lotado, mão na barra, janela | A Experiência, A Consciência | 00:47–00:55 |
| Storyboard (logo no rodapé) | A Assinatura, usando o recorte original da logo | 00:55–01:00 |

- A palavra "JovemRaro" impressa na base da imagem do ônibus foi coberta de preto. Ela não faz parte da cena e tem outra tipografia.
- Na logo oficial, só o rótulo de minutagem "00:58 – 01:00" foi removido, por inpainting que respeita a borda da fita. A tipografia, a grafia, o cromo e a composição não foram redesenhados.
- A animação da logo usa apenas três coisas:
  - revelação por luz
  - escala uniforme
  - brilhos especulares percorrendo o cromo

  A ondulação orgânica é aplicada **somente à fita**. As letras ficam protegidas por máscara e não deformam.

### 3. Como cada efeito foi feito

- **Câmera POV.** A câmera tem:
  - balanço de passos a 1,9 passo/s
  - mão trêmula procedural
  - giro de cabeça por keyframes
  - avanço de caminhada por "dolly de corredor" (r' = r/(1−k·r)). As bordas se aproximam mais rápido que o fundo, o que é parallax real e não um zoom.

  Corpo, mãos e as pessoas que andam junto ficam fora do avanço, por máscara.
- **Derretimento.** É uma advecção semi-lagrangiana da própria imagem: a matéria escorre quadro a quadro, carregando um campo de líquido e um campo de altura. Desse campo de altura saem a normal da superfície, o especular quente do fim de tarde e o comportamento de cada material:
  - **vidro:** refração e brilho
  - **metal:** cromo reflexivo, mais rápido
  - **concreto:** pastoso e lento
  - **calçada/asfalto:** ondulação instável

  O derretimento começa num ponto da fachada (00:10,6) e se espalha por um campo de distância com ruído. Por isso cresce organicamente, sem "portais" nem explosões.
- **Gravidade coerente.**
  - No mundo invertido, o líquido escorre para o chão, que está no alto da tela.
  - A rua derretida aparece girada 180° pelo mesmo motivo.
  - Na queda, a câmera gira 180° → 0° com borrão de movimento por subquadros, e o mundo volta à orientação normal.
- **Reorganização da matéria.** São morphs líquidos entre quadros: uma frente de metal líquido refrata, escorre o mundo antigo e condensa o novo. É o que faz a cidade de cromo virar janelas, calçada e ônibus.
- **Aterrissagem.** Fechamento involuntário dos olhos, apagão com silêncio absoluto e abertura das pálpebras com desfoque, visão dupla, superexposição do sol e zumbido no ouvido.
- **Cortes invisíveis.**
  - Olhar para o chão e levantar o olhar, com borrão vertical (D → E).
  - Virar o corpo para entrar no ônibus, com chicote horizontal (E → F).
- **Vida nos planos.** Vegetação balançando, ondas de calor sobre o asfalto, brilho em poças, vibração dos motores, passos das pessoas, sol atravessando as árvores e varrendo o interior do ônibus, e a rua passando pela janela.
- **Acabamento.** Grade unificado, halation, vinheta e grão de película. O grão é uniforme, então não há flicker.

### 4. Desenho de som (sem narração, sem música de terceiros)

| Tempo | Camadas sintetizadas |
|---|---|
| 0–10s | Passos em pedra portuguesa sincronizados com o balanço da câmera, pássaros, vento, carros ao longe |
| 10–20s | Os pássaros calam, drone grave dissonante crescente, concreto gemendo, estalos granulares, gotas e massa viscosa, vidro "cantando" |
| 20–30s | Respiração que acelera, arfada, estrondo do chão cedendo, vento de queda com turbulência, passagens de detritos; a cidade popular surge por um filtro que abre |
| 30,6–31,45s | Impacto abafado e silêncio total |
| 31,45–47s | A cidade volta abafada, depois clara: motor diesel, buzinas, murmúrio de vozes formânticas, chamadas de ambulantes, carrinho de água, passos, porta pneumática |
| 47–55s | Interior do ônibus: motor, chocalhos, buraco na via. Redução progressiva de volume e de brilho do som, com um grave mínimo de consciência |
| 55,8–60s | Assinatura: pulso grave, cromo em parciais inarmônicos, varredura líquida, brilho, pulso final, silêncio a partir de 59,45s |

As vozes dos ambulantes são sintetizadas e **não formam palavras inteligíveis**. Este ambiente não tem síntese de fala que soe natural.

### 5. Ferramentas

Python 3.13, NumPy, OpenCV 5.1, SciPy (filtros, convolução, reverbs sintéticos) e ffmpeg/libx264/AAC. Não houve uso de IA generativa nem de bancos de som.

### 6. Entregáveis (pasta `entregas/`)

- `SALVADOR_PELO_AVESSO_JOVEMRARO_FINAL.mp4`: 1080×1920, 9:16, 30 fps, H.264 High (2 passagens, ~9 Mbps), AAC 256 kbps 48 kHz estéreo, exatamente 60,0 s (1800 quadros), sem marca-d'água, 69 MB.
- `SALVADOR_PELO_AVESSO_JOVEMRARO_SEM_AUDIO.mp4`
- `clipes/01…12_*.mp4`: as 12 cenas do roteiro, 5 s cada.
- `contato_qc.jpg`: um quadro de cada cena.
- `../keyframes/`: as imagens usadas e o recorte limpo da logo.
- `../scripts/`: o projeto editável (todo o filme é reproduzível; veja abaixo).

A resolução é 1080×1920, não 2160×3840. As imagens-fonte têm 941×1672: exportar em 4K só ampliaria os pixels, sem ganho real.

### 7. Controle de qualidade (medido no arquivo final)

| Item | Resultado |
|---|---|
| Duração | 1800 quadros = 60,00 s; áudio 60,01 s |
| Formato | 1080×1920, 30 fps, H.264 + AAC 48 kHz estéreo |
| Clipes | 12 × 150 quadros (5,0 s) |
| Apagão (30,7–31,4 s) | imagem preta, áudio −81 dB (silêncio) |
| Final (59,6–60 s) | silêncio absoluto; logo legível de 57,6 s até o último quadro |
| Ordem das imagens | conforme a tabela da seção 2 (folha `contato_qc.jpg`) |
| Grafia | JOVEMRARO / ALÉM DO QUE SE VÊ vêm da imagem oficial, sem retipografia |
| POV | todo o filme narrativo em primeira pessoa; só a assinatura sai do POV |

Limitações que permanecem:
- Animação 2.5D, não CGI fotorrealista.
- Pessoas com movimento sutil.
- Vozes sem palavras.
- Resolução nativa das imagens (941×1672) ampliada para 1080×1920.

### 8. Reproduzir / editar

```
pip install opencv-python-headless numpy scipy
python3 scripts/prep_logo.py          # recorte limpo da logo
python3 scripts/audio.py              # trilha -> build/audio.wav
for s in A B D E F L; do python3 scripts/render.py $s & done; wait
./scripts/finalize.sh                 # master, versão sem áudio, clipes
```

- `scripts/timeline.py`: todos os tempos (cenas, eventos, sincronia som/imagem).
- `scripts/scenes.py`: câmera, máscaras e efeitos de cada bloco.
- `python3 scripts/render.py A --preview 15`: pré-visualização rápida em JPEG.

### 9. Para chegar ao CGI fotorrealista do briefing

Vincule a conta Figma à Weave (app.weavy.ai → Settings → Profile). Com isso é possível gerar cada transição em modelos de vídeo por primeiro/último quadro, usando estes mesmos keyframes e esta mesma linha do tempo. Cada geração consome créditos da conta e precisa da sua aprovação.

Este pipeline continua útil nesse cenário: a montagem, o som, a logo e o acabamento já estão prontos para receber os clipes gerados.
