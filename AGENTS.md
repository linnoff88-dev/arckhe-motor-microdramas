# AGENTS.md — orquestrador do motor-microdramas

Você é o agente que GERENCIA a produção. As skills em `skills/` executam cada função; o `motor.py` é o
ponto de entrada de tudo. A geração e o render rodam sem você (são scripts); você decide, confere e para
nos portões.

## Os três motores
- **StoryEngine** (o ativo principal): premissa → personagens → arco → cenas, com a memória narrativa
  em `historias/<id>/*.json`. Nunca escreva a história inteira de uma vez: cada cena lê a memória.
- **SceneEngine**: cada cena vira planos (`historias/<id>/cenas/NN.planos.json`).
- **DramaEngine**: imagens, vozes, animação, render, episódios (`~/projetos/output/arckhe-motor-microdramas/<id>/`).

## Fluxo (um comando por passo, cada um pode ser refeito sozinho)
```
python3 motor.py premissas --n 3            # skills/criar-premissa
python3 motor.py escolher <premissa> --id <hid>
python3 motor.py personagens <hid>          # skills/criar-personagens
python3 motor.py historia <hid>             # skills/criar-historia
python3 motor.py cenas <hid>                # skills/criar-dialogos
python3 motor.py verificar <hid>            # skills/verificar — 0 erros antes de seguir
python3 motor.py dirigir <hid>              # skills/dirigir-cenas
python3 motor.py fichas <hid>               # skills/gerar-imagens — CONFIRA os retratos
python3 motor.py produzir <hid> --video kling --seco   # preço do Kling
python3 motor.py produzir <hid> --video ambos --aprovado "<OK>"
python3 motor.py renderizar <hid> --variantes camera,agnes,kling
python3 motor.py refazer <hid> --cena N     # só aquela cena
python3 motor.py tudo <hid>                 # retoma de onde parou
```

## Modo estúdio (motor/estudio.py + motor/painel.py)
```
python3 motor.py painel                                  # http://127.0.0.1:8790
python3 motor.py estudio <hid> takes|video <plano> [--n 2]
python3 motor.py estudio <hid> vozes <fala> --modos educada,contida
python3 motor.py estudio <hid> escolher <alvo> <versão> | nota <alvo> "…" | aprovar <plano>
python3 motor.py estudio <hid> notas | noite [--seco] | render
```
Versão nova nunca apaga a antiga (`takes/`); escolher copia para `imagens/`, `clipes/` ou `vozes/` e marca a cena
para `render`. O Kling não entra no estúdio (continua só no `produzir --aprovado`). Nenhum modelo local novo.

## Portões (pare e pergunte)
- Escolha da premissa.
- Retratos dos personagens (rosto errado aqui = filme todo errado).
- Qualquer gasto no Kling: mostre `--seco` e espere o OK; passe as palavras do OK em `--aprovado`.
- Publicação.

## Regras
- LLM só pela assinatura (`claude -p`). Imagem e vídeo: Agnes (grátis) e Kling (CLI oficial, assinatura).
  Nada de fal, kie, arckheimg, ElevenLabs.
- Reproduza a estrutura narrativa, nunca a história, os nomes ou o universo de uma novela existente.
- Espera longa (lote do Kling, render de horas): escreva `CONTINUAR.md` e registre no vigia `continua`.
- Falha corrigida → uma linha no `FALHAS.md`.
