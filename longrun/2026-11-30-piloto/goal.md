# Goal — piloto

- **Início:** 2026-11-30 22:16 · **Agente:** Claude Code (sessão com o Nei)
- **Tetos:** tempo 8 h · Kling: só com preço mostrado e OK · memória: render com `systemd-run --user --scope -p MemoryMax=8G`

## Resultado
Repo `linnoff88-dev/motor-microdramas` com StoryEngine (memória narrativa em JSON) → SceneEngine → DramaEngine
(render plugável agnes | kling | camera), um piloto de ~5 min em 9:16 cortado em episódios, guia em 3
idiomas no portal e vídeo explicativo da ferramenta (9:16 no lives3, 16:9 no guia).

## Ordens do Nei (30/11/2026)
- "c" → filme de ~5 min E episódios da mesma história
- "agnes e kling sim" (Kling: mostrar preço antes de gastar, como no microdrama-diario)
- vozes: arckhevox
- "gera 3 premissas" → ele escolhe
- repo sim, "publica no portal", vídeo sobre como funciona a ferramenta: lives3 9:16, 16:9 no guia

## Critérios de pronto (verificáveis)

**Função**
- [ ] `python3 motor.py premissas --n 3` → `historias/_premissas/premissas.json` com 3 itens, cada um com gancho, vantagem_secreta, assimetria, vilao
- [ ] `python3 motor.py verificar <id>` → sai 0 na história boa; sai 1 no teste `tests/test_segredos.py` (personagem age sobre segredo que não conhece)
- [ ] `python3 -m pytest tests -q` → todos passam (segredos, estado/retomada, refazer cena única, corte de episódios)
- [ ] `python3 motor.py refazer <id> --cena N` → só o hash da cena N muda em `producao/<id>/cenas/` (teste)
- [ ] `ffprobe` do filme → 1080x1920, duração 240–360 s, áudio com volume médio > -35 dB; cada wav de voz passa `volumedetect`
- [ ] episódios em `producao/<id>/episodios/ep*.mp4` ≥ 3, cada um 45–120 s
- [ ] pensamento × fala: pensamento com filtro de voz + legenda em itálico/cor diferente (folha de contato mostra)
- [ ] guia: `curl -s -o /dev/null -w '%{http_code}' https://linnoff88-dev.github.io/arckhe-motor-microdramas/guia/` → 200 (e /en/ /es/)
- [ ] vídeo explicativo: link YouTube lives3 (9:16) + 16:9 no guia

**Regressão / Limite**
- [ ] nada de kie/fal/arckheimg/ElevenLabs no código: `grep -rE 'FAL_KEY|KIE_API|elevenlabs|arckheimg' motor/` → vazio
- [ ] `.env`, vozes e mídia pesada fora do git: `git ls-files | grep -E '\.(wav|mp4|env)$'` → vazio
- [ ] Kling só com `--aprovado`

## Restrições
- só pela assinatura; Agnes e Kling autorizados pelo Nei neste projeto; LLM = `claude -p`
- não mexer em microdrama-diario / videoanima-skill / filme-em-codigo (só copiar trechos)

## Portões humanos
- escolha da premissa (Nei)
- gasto Kling (preço + OK)
