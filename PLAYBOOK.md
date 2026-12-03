# PLAYBOOK — construir o motor-microdramas do zero

Da pasta vazia a um microdrama de ~5 min em 9:16, cortado em episódios. Este é o manual de construção; a
operação do dia a dia está no [README](README.md#o-processo-do-início-ao-fim).

## 1. O que você vai construir

Um orquestrador em Python que escreve uma história original com **memória narrativa** (arquivos JSON com quem
sabe cada segredo e o que já aconteceu) e produz o filme sem atores. Roda no seu computador, um passo por
comando; cada passo grava em disco e pode ser refeito sozinho.

```
premissas ─► escolher ─► personagens ─► historia ─► cenas ─► verificar ─┐   🤖 claude -p (assinatura)
                                                                         ▼
renderizar ◄── produzir (Agnes imagem · arckhevox voz · Agnes/Kling vídeo) ◄── dirigir ◄── fichas
   │
   ├─► filme-<variante>.mp4 (9:16, legenda, trilha, título)
   └─► episodios/<variante>/epNN.mp4 (cortes do mesmo filme)
```

## 2. Antes de começar

| Precisa | Versão testada | Para quê |
|---|---|---|
| Linux, Python 3.12, `pyyaml`, `pytest` | Ubuntu 24.04, PyYAML 6.0.1 | o motor |
| FFmpeg | 6.x | câmera, montagem, legenda |
| Claude Code logado (`claude -p`) | assinatura | escrever e dirigir (nunca API) |
| `uvx` (uv) | 0.x | rodar o `edge-tts` novo, isolado |
| arckhevox em `config.yaml › vozes.url` (padrão `localhost:8010`) | engine `chatterbox` | vozes clonadas, local, GPU |
| Chave grátis do Agnes ([agnes-ai.com/campaign](https://agnes-ai.com/campaign)) em `AGNES_API_KEY` ou `.env` na raiz (`AGNES_API_KEY=<SUA_CHAVE>`, modelo `.env.exemplo`) | agnes-image-2.1-flash, agnes-video-2.5-flash | imagem e animação, grátis |
| CLI `kling` logada (`kling login`) | kling-video-v3_0 | opcional; gasta crédito |

Custo medido em 30/11/2026: história e direção na assinatura do Claude; Agnes US$ 0; Kling 6 créditos por
segundo em 720p sem som (6 clipes de 5 s = 180 créditos, medido no saldo). Testado num DGX (Linux, GPU NVIDIA).

## 3. A árvore final

```
motor-microdramas/
├── AGENTS.md              o orquestrador: fluxo, portões e regras para o agente
├── CLAUDE.md              regras do repo (autor dos commits, Kling, mídia fora do git)
├── config.yaml            motores, vozes, estilo, duração, teto do Kling
├── motor.py               CLI: um subcomando por passo
├── motor/
│   ├── base.py            config, caminhos, claude -p, JSON robusto, gravação atômica
│   ├── memoria.py         memória narrativa + estado.json + quem_sabe()
│   ├── story.py           StoryEngine: premissas, personagens, arco, cenas
│   ├── verificar.py       controle por regra (segredos, mudo, gancho, virada)
│   ├── diretor.py         SceneEngine: planos de cada cena
│   ├── provedores.py      Agnes (imagem, vídeo) e Kling (CLI oficial)
│   ├── vozes.py           refs Edge → chatterbox (arckhevox), checagem de wav mudo
│   ├── camera.py          movimento de câmera em ffmpeg sobre a imagem
│   ├── producao.py        fichas, imagens, vozes, animação (fases em paralelo)
│   ├── render.py          cena → filme → episódios, legenda ASS, trilha
│   └── pipeline.py        tudo (retomada) e trilha (arckhevox)
├── skills/<10 pastas>/SKILL.md   regras de cada passo; o texto entra no prompt
├── historias/<id>/        memória narrativa (vai para o git)
├── tests/test_motor.py    5 testes sem rede e sem GPU
├── vozes/  logs/          fora do git
└── ~/projetos/output/arckhe-motor-microdramas/<id>/   imagens, vozes, clipes, cenas, filme, episódios
```

## 4. Passos

### Passo 1 — A pasta e a configuração ⚙️
Objetivo: um lugar para tudo e um arquivo só para trocar motores.

```bash
mkdir -p ~/projetos/arckhe-motor-microdramas/{motor,skills,historias,tests} && cd ~/projetos/motor-microdramas
git init && git config user.name linnoff88-dev && git config user.email linnoff88-dev@gmail.com
touch motor/__init__.py
```

Arquivo `config.yaml`: copie do repo. O que importa:

```yaml
llm: {comando: claude, modelo: opus, timeout_s: 900}
historia: {duracao_alvo_s: 300, cenas: 14, episodio_alvo_s: 75}
motores: {imagem: agnes, video: camera, video_chave: agnes, voz: arckhevox}
kling: {modelo: kling-video-v3_0, resolucao: 720p, max_creditos: 320}
```

Conferência: `python3 -c "import yaml;print(yaml.safe_load(open('config.yaml'))['motores'])"` → `{'imagem': 'agnes', ...}`

### Passo 2 — A base e a LLM pela assinatura 🤖
Objetivo: chamar o Claude sem API e sempre receber JSON válido.

Arquivo `motor/base.py` (no repo). O trecho que importa:

```python
def llm(prompt, tentativas=3, modelo=None):
    cmd = ['claude', '-p', '--model', modelo or 'opus', '--output-format', 'text']
    r = subprocess.run(cmd, input=prompt, capture_output=True, text=True, timeout=900)
```

`extrair_json()` aceita resposta com ``` ou texto antes; `gravar()` escreve num `.tmp` e renomeia, para um
processo morto não deixar JSON pela metade.

Prompt para o Claude Code:
> Crie motor/base.py com: cfg() lendo config.yaml; llm(prompt) chamando `claude -p` por subprocess (nunca API),
> com 3 tentativas; llm_json() que pede "somente JSON" e extrai o primeiro objeto ou lista válido mesmo dentro
> de ```; ler()/gravar() com escrita atômica; skill(nome) que devolve skills/<nome>/SKILL.md.

Conferência: `python3 -c "from motor.base import extrair_json;print(extrair_json('ok ```json\n{\"a\":1}\n```'))"` → `{'a': 1}`

### Passo 3 — A memória narrativa ⚙️
Objetivo: um JSON por assunto e a pergunta "quem sabe este segredo antes da cena N?".

Arquivo `motor/memoria.py` (no repo). Arquivos que ela mantém em `historias/<id>/`: `premissa`, `universo`,
`personagens`, `segredos`, `relacionamentos`, `arco`, `conflitos`, `timeline`, `cenas` e `estado.json`.
`quem_sabe(segredo, cena)` junta `sabem_desde_inicio` + `revelado_a` + as revelações da timeline anteriores à cena.

Conferência: passa no passo 9 (`test_segredos_barra_quem_nao_sabe`).

### Passo 4 — As skills (as regras em texto) 🧠
Objetivo: cada regra mora num arquivo só e entra no prompt.

Crie `skills/<nome>/SKILL.md` para: `criar-premissa`, `criar-personagens`, `criar-historia`, `criar-dialogos`,
`dirigir-cenas`, `gerar-imagens`, `gerar-vozes`, `animar-cenas`, `renderizar`, `verificar`. As quatro primeiras e
a `dirigir-cenas` definem o JSON de saída de cada passo (copie do repo). O núcleo da `criar-premissa`:

```
1. Protagonista aparentemente insignificante  2. Vantagem secreta  3. Assimetria de informação
4. Família poderosa  5. Vilão recorrente  6. Recompensa  7. Romance paralelo  8. Humor  9. Novo problema
Ciclo: armadilha → protagonista conhece o perigo → reação → vilão derrotado → recompensa + nova ameaça.
Reproduza a ESTRUTURA, nunca a história, os nomes ou o universo de uma novela existente.
```

Conferência: `ls skills | wc -l` → `10`

### Passo 5 — StoryEngine e o CLI 🤖
Objetivo: premissas → personagens → arco → cenas, uma cena por chamada.

Arquivos `motor/story.py` e `motor.py` (no repo). Em `cenas()`, cada chamada recebe só o resumo da memória e as
6 cenas anteriores, e grava `cenas.json` + `timeline.json` depois de cada cena (uma queda perde só a cena em curso).
`personagens()` redistribui papel de voz repetido.

Prompt para o Claude Code:
> Crie motor/story.py com premissas(n), escolher(pid), personagens(hid), arco(hid) e cenas(hid, so, refazer),
> cada um montando o prompt com skill('<nome>') + a memória, chamando llm_json e gravando pela Memoria. Crie
> motor.py com argparse, um subcomando por passo (veja o docstring do motor.py do repo).

Conferência (chama o Claude, ~1 min):
```bash
python3 motor.py premissas --n 3          # → 3 blocos [id] título / gancho / vantagem
python3 motor.py escolher <id> --id piloto && python3 motor.py personagens piloto
python3 motor.py historia piloto && python3 motor.py cenas piloto   # → "cena N escrita (7 falas)" ×14
```

### Passo 6 — O verificador ⚙️
Objetivo: barrar contradição antes de gastar com imagem.

Arquivo `motor/verificar.py` (no repo). ERRO: local/personagem inexistente, fala de quem não está na cena,
personagem `mudo` falando, segredo usado antes de saber, cena sem gancho. AVISO: segredo revelado e usado na mesma
cena, valência repetida, fala > 18 palavras, nenhuma cena com humor.

Conferência: `python3 motor.py verificar piloto; echo $?` → `0 erros` e `0` (com erro, `1`).

### Passo 7 — Direção (SceneEngine) 🤖
Objetivo: cada fala vira um plano; a reação final das cenas-chave é marcada para animar.

Arquivo `motor/diretor.py` (no repo), 4 cenas em paralelo. Completa sozinho a fala que o diretor esqueceu.

Conferência: `python3 motor.py dirigir piloto` → `cena N: 8–10 planos`; `ls historias/piloto/cenas/*.planos.json | wc -l` → `14`

### Passo 8 — Vozes, provedores, câmera, produção e render ⚙️
Objetivo: do plano ao MP4.

Arquivos `motor/vozes.py`, `motor/provedores.py`, `motor/camera.py`, `motor/producao.py`, `motor/render.py`.
Pontos que valem dinheiro ou tempo:
- Agnes: prompt em inglês (português cai no filtro), `size` em pixels, no máximo 2 referências, backoff em 503/429.
- Kling: só a CLI oficial; `kling_video()` recusa sem `aprovado`; guarda a resposta crua antes de ler.
- Vozes: refs novas pelo Edge (`uvx --from 'edge-tts>=7.4'`), clonadas no chatterbox; todo wav passa por
  `volumedetect` (> −40 dB) porque o chatterbox já gravou silêncio dizendo "ok".
- Produção em fases: todas as imagens; depois vozes em paralelo com Agnes e Kling, cada um na sua fila.

```bash
python3 motor.py vozes                     # → ['edge-andrew.wav', 'edge-antonio-grave.wav', ...]
python3 motor.py fichas piloto             # retratos e cenários: CONFIRA os rostos
python3 motor.py produzir piloto --video kling --seco    # → "Kling: 6 clipes de 5 s em 720p ≈ 180 créditos. Saldo: …"
python3 motor.py produzir piloto --video ambos --aprovado "<as palavras do OK>"
python3 motor.py trilha piloto --busca "suspense piano"
python3 motor.py renderizar piloto --variantes camera,agnes,kling
```

Conferência: `ffprobe -v error -show_entries stream=width,height -of csv=p=0 ~/projetos/output/arckhe-motor-microdramas/piloto/filme-agnes.mp4` → `1080,1920`

### Passo 9 — Os testes ⚙️
Objetivo: provar segredos, regra do mudo, retomada, refazer uma cena só, episódios pensamento ≠ fala e estado.json com várias threads, sem rede.

```bash
python3 -m pytest tests -q        # → 14 passed (7 do motor + 7 do estúdio e da voz)
```

### Passo 10 — Modo estúdio: versões, escolha, notas e fila da noite 🧠 ⚙️
Objetivo: dirigir plano a plano num painel, como num estúdio, sem modelo novo e sem gastar.

Arquivos `motor/estudio.py` (versões em `takes/`, `estudio.json`, notas, fila) e `motor/painel.py` + `motor/painel.html`
(servidor só com a biblioteca padrão, em 127.0.0.1, com manifest para instalar como app).

Prompt para o Claude Code:
> Crie `motor/estudio.py`: para cada plano, gere versões novas da imagem em `takes/<plano>/img-N.png` guardando antes a atual
> como `img-0.png`; para cada fala, a mesma frase em tons diferentes (parâmetros do chatterbox: exaggeration, cfg_weight,
> temperature) em `takes/<fala>/voz-<modo>.wav`. "Escolher" copia a versão para onde o render já lê e marca a cena em
> `estudio.json › sujas`. Notas do diretor por plano ou fala; `refazer_notas` reescreve o prompt pela assinatura (claude -p)
> ou escolhe o tom pela nota. Fila da noite: um item por vez, progresso em `estudio.json › fila`. Depois o painel
> (`motor/painel.py`, http.server) que mostra tudo isso e chama esses comandos. Testes sem rede para cada função e para a API,
> incluindo caminho fora da pasta (403) e POST de outra origem (403).

```bash
python3 motor.py painel                                   # → painel do estúdio: http://127.0.0.1:8790
python3 motor.py estudio piloto takes c01p04 --n 1        # → ['img-1.png']
python3 motor.py estudio piloto vozes c01f02 --modos educada,contida
python3 motor.py estudio piloto noite --seco              # lista o que a fila faria
```

Conferência: `ls ~/projetos/output/arckhe-motor-microdramas/piloto/takes/c01p04/` → `img-0.png img-1.png`; toda fala nova passa
pelo `longa_demais()` (o chatterbox já transformou 8 palavras em 18 s de divagação).

## 5. Agendamento e monitoramento

Não há timer: o motor roda sob demanda. Para lotes longos, em segundo plano e com teto de memória:

```bash
systemd-run --user --scope -q -p MemoryMax=6G timeout 10800 python3 motor.py produzir piloto --video ambos --aprovado "<OK>" > logs/produzir.out 2>&1 &
tail -f logs/motor.log          # uma linha por imagem, voz, clipe e cena
python3 motor.py status piloto  # estado.json
```

Fila da noite do estúdio todo dia às 23:30, na vaga da placa (desligar: `systemctl --user stop microdrama-noite.timer`):

```bash
systemd-run --user --on-calendar='*-*-* 23:30' --unit=microdrama-noite ~/projetos/wifi/scripts/fila-vaga gpu microdrama-noite -- python3 $PWD/motor.py estudio piloto noite
```

Parar: `pgrep -f "motor.py produzir"` e `kill <pid>`. Retomar: o mesmo comando, ou `python3 motor.py tudo piloto`.
Espera de horas (Kling em lote): escreva `CONTINUAR.md` e registre no vigia `continua`.

## 6. Quando der errado

| Sintoma | Correção |
|---|---|
| verificar acusa "segredo sem saber" que é revelação na mesma cena | já tratado: vira aviso; confira a ordem das falas |
| vilão e par romântico com a mesma voz | `personagens()` redistribui; ou edite `voz` em `personagens.json` |
| `edge-tts` 403 | use `uvx --from 'edge-tts>=7.4' edge-tts` |
| trilha não baixa (`FREESOUND_API_KEY not set`) | `pipeline.trilha` exporta o `.env` do arckhevox e usa `--prefer freesound` |
| produção lenta (tudo em série) | fases em paralelo no `producao.produzir` |

Registro completo: [FALHAS.md](FALHAS.md).

## 7. Próximos passos

- Outra história: `python3 motor.py premissas --tema "<seu tema>"`.
- Outro estilo: `visual.estilo` em `config.yaml` (`manhua`, `3d-chines`, `realista`, `3d-estilizado`).
- Mais longo: aumente `historia.cenas` e `duracao_alvo_s`; a memória segura.
- Outro idioma: traduzir `cenas.json` pelo `arckhe-traduz` e refazer só as vozes e o render.
