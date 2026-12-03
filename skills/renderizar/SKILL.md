---
name: renderizar
description: Renderização (07) — monta cada cena (clipes + voz + legenda), o filme 9:16 com título, trilha e cartão final, e corta os episódios do mesmo filme. Uma versão por variante (camera, agnes, kling). Gatilho: "motor.py renderizar".
---

# Renderizar (07)

Código: `motor/render.py`. Só FFmpeg.

`python3 motor.py renderizar <hid> --variantes camera,agnes,kling`

- Cena: cada plano dura a fala + 0,35 s (reação 3–4 s), legenda ASS queimada: fala branca, pensamento amarelo
  itálico entre parênteses, narração cinza; nome do personagem na primeira fala dele (com "· PENSANDO" se for pensamento).
- Filme: `filme-<variante>.mp4`, título nos 3 primeiros segundos, trilha a 13% sob as vozes, loudnorm −16 LUFS,
  cartão "CONTINUA…".
- Episódios: `episodios/<variante>/epNN.mp4`, cortados nas cenas `fim_de_episodio` do arco.
- `--so N` refaz só a cena N e reaproveita as outras (o filme é remontado por concatenação).
- Trilha: `python3 motor.py trilha <hid> --busca "..."` (arckhevox `musica_v1.py`, licença na saída).
