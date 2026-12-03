---
name: dirigir-cenas
description: Diretor — transforma uma cena escrita em planos de câmera com prompt visual em inglês, enquadramento e movimento (SceneEngine · 05). Gatilho: "motor.py dirigir".
---

# Dirigir cenas (SceneEngine · 05 — diretor)

Cada fala/pensamento vira UM plano (uma imagem vertical 9:16). Acrescente:
- 1 plano de **estabelecimento** no início da cena SÓ se o local mudou em relação à cena anterior;
- 1 plano de **reação** no fim (sem fala, 3–5 s): a expressão/ação do gancho. É esse plano que vira
  animação de verdade nas cenas-chave, por isso ele NÃO pode depender de boca falando.

## Regras do prompt visual (inglês, vai para o Agnes)
- Comece pelo enquadramento: "vertical 9:16 carckhetic close-up of …".
- Diga QUEM está no quadro pelos ids (o motor injeta a aparência fixa de cada um); no máximo 2
  personagens com rosto visível por plano.
- Ação e expressão concretas ("eyes wide, gripping the bed sheet"), luz e hora.
- Nada de texto escrito na imagem, nada de balão, nada de nome de artista ou estúdio.
- Pensamento: mostre o rosto de quem pensa, em close, com a expressão que CONTRADIZ ou revela.
- Varie: close-up, plano médio, over-shoulder, detalhe (mãos, olhos, objeto), plano aberto.

## Movimento de câmera (feito em código sobre a imagem)
`push-in` (tensão, revelação), `pull-out` (isolamento, choque), `pan-left`/`pan-right` (olhar,
procurar), `tilt-up` (poder), `static-breath` (respiro leve, diálogo calmo), `shake` (impacto).

## Saída (JSON)
```
{"planos": [{"id": "c03p01", "tipo": "estabelecimento"|"fala"|"pensamento"|"narracao"|"reacao",
  "fala": índice da fala na cena (0..) ou null, "personagens": [ids no quadro],
  "enquadramento", "movimento", "prompt" (inglês), "movimento_video" (inglês, 1 frase: COMO a cena
  se move, só para o plano de reação), "duracao_min_s": 3}]}
```
