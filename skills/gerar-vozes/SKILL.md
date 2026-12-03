---
name: gerar-vozes
description: Produção (06b) — voz de cada personagem pelo arckhevox (chatterbox local), vozes novas criadas a partir do Edge TTS, pensamento com som diferente da fala. Gatilho: "motor.py vozes", "vozes dos personagens".
---

# Gerar vozes (Produção · 06b)

Código: `motor/vozes.py`.

- `python3 motor.py vozes` cria as refs novas (`vozes/edge-*.wav`, 10 s, 24 kHz mono) a partir do Edge TTS:
  Antonio (normal e grave), Andrew e Brian multilíngues falando português, Francisca. O chatterbox do arckhevox
  clona o timbre dessas refs. Nenhuma voz de personagem usa a voz do Nei.
- Papel de voz → ref: `config.yaml › vozes.papeis`. O elenco recebe papéis únicos (`motor/story.py`).
- **Todo wav passa por `tem_voz()`** (volumedetect > −40 dB): o chatterbox já gravou silêncio e disse "ok".
- Pensamento: filtro `vozes.pensamento_filtro` (eco curto + passa-faixa) e legenda em itálico amarela entre parênteses.
- O edge-tts do venv do arckhevox (7.2.7) leva 403 da Microsoft: o motor usa `uvx edge-tts>=7.4`, isolado.
