# SALVADOR PELO AVESSO: geração com IA, cena por cena

São 11 clipes de 5 s gerados por um modelo de **imagem→vídeo**, seguidos da assinatura (12ª cena), que já está pronta.

**Modelos que funcionam bem.** Use um que aceite **quadro inicial + quadro final**:
- Kling 2.x, no modo "Start & End frame"
- Veo 3.1, no Flow, opção "Frames to video"
- Runway Gen-4
- Hailuo

**Regras de geração:**
- **Quadro inicial.** É a imagem indicada ou o **último quadro do clipe anterior**. Isso garante continuidade: o personagem segue andando a partir de onde parou.
- **Quadro final**, quando indicado. Força o clipe a terminar exatamente na próxima imagem aprovada.
- **Prompts em inglês.** Os modelos respondem melhor assim.
- **Pós-produção fica comigo.** Me mande os clipes e eu faço:
  - a inversão de 180° das cenas 1–5
  - o giro durante a queda
  - os cortes invisíveis
  - o som sincronizado
  - a logo oficial
  - a exportação final

**Mundo invertido.** Os modelos erram muito com imagem de cabeça para baixo. Por isso as cenas 1–5 são geradas **na posição normal** e eu inverto na montagem.

- Na cena 1, use `01_privilegio_PARA_GERAR_girada180.png`, que é a imagem 1 já desvirada.
- A imagem da rua derretendo entra **como está** (pernas embaixo, cidade pendurada em cima).

---

### Sufixo para colar no fim de TODOS os prompts
```
Photorealistic cinematic footage, strict first-person POV from the protagonist's own eyes (head-mounted camera), natural head bob, breathing and body weight, golden-hour tropical light, Salvador Bahia Brazil. Same protagonist throughout: brown-skinned hands with forearm tattoos, black wristwatch, dark trousers, white sneakers. Continuous single take feeling.
```
### Prompt negativo (se a ferramenta aceitar)
```
third-person view, drone shot, aerial shot, character visible from outside, extra fingers, deformed hands, morphing faces, warped people, text, subtitles, watermark, logo, cartoon, video game look, plastic materials, excessive particles, neon, flicker, sudden lighting change
```

---

### Cena 1 · O Privilégio (0–5 s)
- **Início:** `01_privilegio_PARA_GERAR_girada180.png`
- **Final:** livre
```
I walk calmly forward along a luxurious tree-lined avenue. With each step my white sneakers alternate on the black-and-white Portuguese stone pavement. Elegant residential towers with glass balconies, a sophisticated lobby entrance with warm lights, imported cars parked by the curb, palm trees gently swaying, glimpses of the ocean at the end of the street. Calm, steady pace, quiet wealthy neighborhood.
```

### Cena 2 · A Contemplação (5–10 s)
- **Início:** último quadro da cena 1
- **Final:** livre
```
I keep walking slowly and turn my head to the right, admiring the glass facade and the elegant marble lobby, then I tilt my gaze up along the tall residential tower, taking in the comfort and wealth around me. Smooth natural head movement.
```

### Cena 3 · O Primeiro Sinal (10–15 s)
- **Início:** último quadro da cena 2
- **Final:** livre
```
I stop walking. A small part of the glass facade starts to melt: slow, thick drops of glass and concrete run down the wall. I look down at my own white sneakers: the Portuguese stone pavement begins to ripple gently like a liquid surface. The effect starts subtle and grows slowly.
```

### Cena 4 · A Dissolução (15–20 s)
- **Início:** último quadro da cena 3
- **Final:** `02_dissolucao.png`
```
The melting spreads across the whole street: facades, the lobby, the parked luxury cars and the street lamps lose their shape. Glass flows translucent and viscous, metal turns into reflective liquid chrome, concrete becomes heavy paste, the asphalt turns dark and unstable. My hands come into frame reaching out for balance.
```

### Cena 5 · A Perda do Chão (20–25 s)
- **Início:** `02_dissolucao.png`
- **Final:** livre
```
I try to touch the wall to hold myself, but the surface melts under my fingers. The liquid street dissolves under my sneakers, my body loses balance, the camera sways, and the ground completely disappears beneath me as I start to fall.
```

### Cena 6 · A Queda (25–30 s)
- **Início:** último quadro da cena 5
- **Final:** `03_queda.png`
```
Free fall in first person, my arms stretched out trying to grab something. Molten glass, concrete and chrome fall together with me. As I fall, the melted materials reorganize in front of my eyes: glass becomes simple windows, concrete becomes sidewalks and small shops, metal becomes bus parts and street furniture. Below me appear a hillside neighborhood, the ocean and the Barra lighthouse. No portals, no explosions.
```
*(o giro de 180° durante a queda é aplicado na montagem)*

### Cena 7 · A Aterrissagem (30–35 s)
- **Início:** `03_queda.png`
- **Final:** `04_aterrissagem.png`
```
I fall fast toward a busy popular street, close my eyes for a brief moment of darkness, then open them: both my hands are pressed on a cracked hot sidewalk, I breathe heavily. Ahead, a fruit vendor under a yellow umbrella, a worker pushing a hand truck of water bottles, a yellow city bus, heat haze over the asphalt.
```

### Cena 8 · O Outro Lado (35–40 s)
- **Início:** `04_aterrissagem.png`
- **Final:** `05_outro_lado.png`
```
I push myself up from the sidewalk, my hands leave the ground, I stand up to normal eye level and start walking along the crowded commercial street. People walk past me, vendors work, buses idle by the curb, the Lacerda Elevator rises ahead. The city sound and movement come back.
```

### Cena 9 · O Cotidiano (40–45 s)
- **Início:** `05_outro_lado.png`
- **Final:** livre
```
I keep walking among pedestrians on the crowded sidewalk, stepping around puddles and broken pavement. The acarajé vendor serves customers at her stall, a worker carries goods, people wait for the bus under the strong sun. Everyone shown with dignity and personality, documentary realism, no stereotypes.
```

### Cena 10 · A Experiência (45–50 s)
- **Início:** último quadro da cena 9
- **Final:** `06_onibus_consciencia.png`
```
I approach the crowded green-and-white city bus, climb the steps through the open door and grab the yellow metal handrail inside. Passengers stand and sit close together, the bus starts moving and everyone sways naturally with it.
```

### Cena 11 · A Consciência (50–55 s)
- **Início:** `06_onibus_consciencia.png`
- **Final:** livre
```
Inside the moving crowded bus, I slowly turn my head and look out of the window. Far away, the luxury high-rise towers stand intact and upright in the golden evening light, across the bay. The bus sways gently, passengers rest, I keep contemplating the view in silence.
```

### Cena 12 · A Assinatura (55–60 s)
Não gere com IA, para não deformar as letras. Eu uso a animação já pronta, feita com a imagem oficial da logo.

---

**Dica de consistência.** Gere 2–3 variações de cada cena e escolha a que mantém as mãos, o relógio e as roupas iguais às anteriores. Para tirar o "último quadro" de um clipe, pause no fim e capture a tela, ou me mande o clipe que eu extraio.
