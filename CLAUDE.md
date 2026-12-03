# CLAUDE.md — motor-microdramas

Leia `AGENTS.md` (o orquestrador). Regras do repo:

- Conta/autor dos commits: `linnoff88-dev <linnoff88-dev@gmail.com>`. Público em `linnoff88-dev/motor-microdramas`; guia em `guia/` (GitHub Pages, raiz do main).
- Kling gasta crédito: nunca gerar sem o OK do Nei no chat; `produzir --video kling` exige `--aprovado`.
- Mídia (imagens, vozes, vídeos) vive em `~/projetos/output/arckhe-motor-microdramas/<id>/`, fora do git. `vozes/` e `.env` também fora.
- README tem a seção "O processo, do início ao fim": mudou o fluxo, atualize no mesmo commit.
- Teste antes de commitar: `python3 -m pytest tests -q` (sem rede, sem GPU).
