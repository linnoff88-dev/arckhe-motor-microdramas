# motor-microdramas

[![Motor de microdramas: sua novela vertical, sem atores e sem câmera](capa/capa.png)](https://linnoff88-dev.github.io/arckhe-motor-microdramas/guia/)

**🇧🇷 [Português](README.md) · 🇺🇸 [English](README.en.md) · 🇪🇸 [Español](README.es.md)**

## O que é

Você quer publicar microdrama, aquela novela curta e viciante, sem atores, sem câmera e sem
reescrever tudo a cada episódio. O **motor-microdramas** escreve uma história original com a
fórmula da retenção, guarda tudo numa **memória narrativa** (quem sabe cada segredo, o que já
aconteceu) e produz o filme vertical e os episódios: imagens com o mesmo rosto em todas as cenas,
uma voz para cada personagem, pensamentos que o público ouve e a família não, legendas e trilha.

O método tem nome: **memória narrativa**. A IA nunca escreve a história inteira de uma vez. Cada
cena lê a memória, e um verificador barra o personagem que age sobre um segredo que ainda não
conhece. Por isso dá para refazer uma cena sem estragar as outras e crescer de 5 para 60 minutos.

## 📖 Guia de uso

**https://linnoff88-dev.github.io/arckhe-motor-microdramas/guia/**

🛠️ Construir do zero: **[PLAYBOOK.md](PLAYBOOK.md)** (da pasta vazia ao filme, com comandos, prompts e conferências).

## Como começar (sem programar)

Abra o Claude Code numa pasta nova e cole:

> Leia o repositório https://github.com/linnoff88-dev/arckhe-motor-microdramas (o README e o AGENTS.md). Depois me pergunte que tipo de novela curta eu quero (tema, época, tom) e confira o que eu já tenho: Claude Code, chave do Agnes, um gerador de voz local, conta do Kling. Em linguagem simples, diga o que falta e o que custa. Não instale nem gaste nada antes do meu sim. Com o meu sim: prepare o motor, gere três premissas e espere eu escolher; depois faça o elenco e me mostre os retratos antes de produzir as cenas. Para o Kling, mostre antes o número de clipes, os créditos e o meu saldo, e só gere depois do meu OK.

O piloto "O Patriarca Pisca" (8 min, 4 episódios, versões Agnes e Kling) está no guia.

**O que se mexe no piloto.** Em cerca de 116 dos 128 planos, a imagem do Agnes fica parada e um programa move a câmera (aproxima, afasta, panorâmica, tremor): grátis e o rosto não muda. Vídeo de IA de verdade só nas 6 cenas-chave, no plano de reação sem fala (5 s cada): 6 clipes no Agnes (grátis) e os mesmos 6 no Kling (180 créditos). Só nas reações porque as falas são dubladas e uma boca animada não bateria com a voz. O mesmo filme sai em três versões: só câmera, Agnes e Kling.

---

## Baseado em

O projeto nasceu do documento de arquitetura **[Motor de microdramas (PDF)](guia/assets/motor_microdrama.pdf)**: a fórmula narrativa do microdrama, os 8 passos do motor (premissa → controle), a memória narrativa em arquivos e a cena como unidade de produção.

## O processo, do início ao fim

🧠 sessão com o Nei · ⚙️ script · 🤖 `claude -p` (assinatura)

| # | Passo | Comando | Quem |
|---|---|---|---|
| 1 | Gerar 3 premissas originais com a fórmula (protagonista subestimada, vantagem secreta, assimetria de informação, vilão que escala) | `python3 motor.py premissas --n 3` | 🤖 |
| 2 | Escolher uma premissa | `python3 motor.py escolher <premissa> --id <hid>` | 🧠 |
| 3 | Elenco, universo, regras, segredos e relações → memória narrativa | `python3 motor.py personagens <hid>` | 🤖 |
| 4 | Arco em N cenas: ciclos armadilha → reação → recompensa + nova ameaça, cenas-chave e fins de episódio | `python3 motor.py historia <hid>` | 🤖 |
| 5 | Diálogos e pensamentos, uma cena por vez, lendo a memória | `python3 motor.py cenas <hid>` | 🤖 |
| 6 | Verificar continuidade, segredos, regras do universo e retenção (0 erros para seguir) | `python3 motor.py verificar <hid>` | ⚙️ |
| 7 | Direção: cada cena vira planos com enquadramento, movimento e prompt visual | `python3 motor.py dirigir <hid>` | 🤖 |
| 8 | Vozes novas (Edge → ref do chatterbox) e retratos/cenários de referência; conferir os rostos | `python3 motor.py vozes` · `python3 motor.py fichas <hid>` | ⚙️ 🧠 |
| 9 | Preço do Kling e OK | `python3 motor.py produzir <hid> --video kling --seco` | 🧠 |
| 10 | Produção: imagens (Agnes), vozes (arckhevox), animação das cenas-chave (Agnes e/ou Kling) | `python3 motor.py produzir <hid> --video ambos --aprovado "<OK>"` | ⚙️ |
| 11 | Trilha de fundo (arckhevox) | `python3 motor.py trilha <hid> --busca "suspense piano"` | ⚙️ |
| 12 | Render: filme 9:16 + episódios, uma versão por motor para comparar | `python3 motor.py renderizar <hid> --variantes camera,agnes,kling` | ⚙️ |
| 13 | Refazer só uma cena, se precisar | `python3 motor.py refazer <hid> --cena N` | ⚙️ |
| 14 | Publicar (yt-pubx; espanhol pela fila do canal ES) | `yt-pubx publicar …` | 🧠 |

Retomada: `python3 motor.py tudo <hid>` continua do primeiro passo pendente (`historias/<hid>/estado.json`);
tudo o que já existe é pulado, então uma queda custa só o item em andamento.

### Modo estúdio (depois do passo 12): escolher, anotar e refazer só o que precisa

Painel local para dirigir a história plano a plano. Usa só os motores acima (Agnes, chatterbox local): nada pago, nenhum modelo novo.

| # | Passo | Comando | Quem |
|---|---|---|---|
| 15 | Abrir o painel: histórias, episódios, elenco, cada plano com as versões, falas com os tons, fila, placa e memória (instala como app pelo navegador) | `python3 motor.py painel` → http://127.0.0.1:8790 | 🧠 |
| 16 | Versões: +2 imagens de um plano, +2 animações de um plano que anima, a mesma fala em 2 tons (educada, contida, intensa…) | botões do painel, ou `motor.py estudio <hid> takes c07p03` · `video c07p03` · `vozes c07f02 --modos educada,contida` | ⚙️ |
| 17 | Escolher a versão (a antiga fica guardada em `takes/`), aprovar o plano, escrever a nota do diretor ("mais escuro", "segurando o choro") | clique no painel, ou `motor.py estudio <hid> escolher c07p03 img-2.png` · `nota c07p03 "…"` · `aprovar c07p03` | 🧠 |
| 18 | Refazer só o que tem nota (a nota reescreve o prompt pela assinatura; na fala vira o tom) | `motor.py estudio <hid> notas` | ⚙️ |
| 19 | Fila da noite: versões dos planos aprovados (ou de todos), animações e notas, um item por vez, progresso no painel | `motor.py estudio <hid> noite` (veja antes com `--seco`) | ⚙️ |
| 20 | Renderizar só as cenas que tiveram escolha nova | `motor.py estudio <hid> render` | ⚙️ |

Arquivos do estúdio, em `~/projetos/output/arckhe-motor-microdramas/<hid>/`: `takes/<plano|fala>/` (versões; `img-0.png` e `voz-original.wav` são as que já existiam) e `estudio.json` (escolhas, notas, aprovações, cenas a renderizar, fila).
Na máquina ARCKHÉ AI, a fila da noite entra na vaga da placa: `~/projetos/wifi/scripts/fila-vaga gpu microdrama-noite -- python3 motor.py estudio <hid> noite`.

## Arquitetura

```
StoryEngine  01 premissa → 02 personagens → 03 arco → 04 diálogos        (historias/<id>/*.json)
SceneEngine  05 direção: planos, câmera, prompt visual                    (historias/<id>/cenas/)
DramaEngine  06 imagens · vozes · animação → 07 render → 08 verificação    (~/projetos/output/arckhe-motor-microdramas/<id>/)
```

| Memória (`historias/<id>/`) | Conteúdo |
|---|---|
| `universo.json` | regras do universo e cenários |
| `personagens.json` | aparência, roupa, prompt visual, voz, `mudo` |
| `segredos.json` | quem sabe cada informação desde o início |
| `relacionamentos.json` | evolução das relações |
| `arco.json` / `conflitos.json` | batidas, cenas-chave, fins de episódio; problemas abertos e resolvidos |
| `timeline.json` | o que aconteceu e o que foi revelado a quem, cena a cena |
| `cenas.json` | falas, pensamentos, `usa_segredos`, `revela`, gancho |
| `estado.json` | passo a passo da produção (retomada) |

Os motores são trocáveis em `config.yaml` sem mexer na história: imagem `agnes`; vídeo `camera`
(movimento em código sobre a imagem, grátis), `agnes` (agnes-video-2.5-flash, grátis) ou `kling`
(CLI oficial pela assinatura, gasta crédito); voz `arckhevox` (chatterbox local).

## Instalação técnica

Requer Python 3.12 com `pyyaml` e `pytest`, FFmpeg, `uvx`, o Claude Code logado (`claude -p`), o
arckhevox (TTS local da ARCKHÉ AI, placa NVIDIA) no endereço de `config.yaml › vozes.url` (padrão `localhost:8010`), a chave grátis do Agnes ([agnes-ai.com/campaign](https://agnes-ai.com/campaign)) na variável `AGNES_API_KEY` ou num `.env` na raiz (modelo: `.env.exemplo`) e, para o Kling,
a CLI `kling` logada (`kling login`). Esta versão roda no ambiente ARCKHÉ AI; ajuste caminhos para outra máquina.

```bash
python3 -m pytest tests -q          # 14 testes, sem rede e sem GPU
python3 motor.py premissas --n 3
```

## Roadmap

- Piloto de 5 min (feito) → 15, 30 e 60 min com a mesma memória.
- Modo estúdio (feito, 02/12/2026): painel, versões, notas, fila da noite.
- Lip-sync nos closes com fala e rosto treinado: só com modelo local aprovado e proteção de memória (o LongCat-Avatar já passou de 110 GB nesta máquina).
- Outros idiomas pelo tradutor central (`arckhe-traduz`) e a fila do canal espanhol.
- Elenco com LoRA própria para o rosto não variar nem em plano aberto.
- Autonomia AL4/AL5: o motor produz sozinho, você verifica; retentativas, quarentena depois de mudança e
  proposta semanal de melhoria.
- Animação completa (todos os planos), conforme custo.

## Licença

MIT. Histórias e personagens gerados aqui são originais; o motor reproduz a estrutura narrativa
do gênero, não uma novela existente.
