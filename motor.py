#!/usr/bin/env python3
"""motor-microdramas — orquestrador. Um comando por passo; cada passo grava no disco e pode ser
refeito sozinho. A produção e o render não dependem da sessão da LLM.

  python3 motor.py premissas [--n 3] [--tema "..."]      01 StoryEngine: premissas originais
  python3 motor.py escolher <premissa-id> [--id <hid>]     abre a história
  python3 motor.py personagens <hid>                      02 elenco, universo, segredos, relações
  python3 motor.py historia <hid>                         03 arco e conflitos
  python3 motor.py cenas <hid> [--so 3,4] [--refazer]     04 diálogos, pensamentos, reviravoltas
  python3 motor.py verificar <hid>                        08 continuidade + segredos + retenção
  python3 motor.py dirigir <hid>                          05 planos, câmera, prompts visuais
  python3 motor.py produzir <hid> [--so 3] [--video camera|agnes|kling|ambos] [--aprovado "..."]
                                                          06 imagens, vozes, animação
  python3 motor.py renderizar <hid> [--variantes camera,agnes,kling]
                                                          07 filme 9:16 + episódios, uma versão por variante
  python3 motor.py vozes                                  cria as vozes novas (Edge → ref do chatterbox)
  python3 motor.py fichas <hid>                           retratos dos personagens e pranchas dos cenários
  python3 motor.py trilha <hid> [--busca "..."]           trilha de fundo pelo arckhevox
  python3 motor.py refazer <hid> --cena N                 refaz uma cena (direção→produção→render)
  python3 motor.py tudo <hid>                             retoma de onde parou (estado.json)
  python3 motor.py status <hid>

Modo estúdio (versões, escolha, notas, fila da noite; só os motores já em uso, nada pago):
  python3 motor.py painel [--porta 8790]                  painel em http://127.0.0.1:8790 (instala como app)
  python3 motor.py estudio <hid> takes <plano> [--n 2]    versões novas da imagem (Agnes)
  python3 motor.py estudio <hid> video <plano> [--n 2]    versões de animação (Agnes) de um plano `animar`
  python3 motor.py estudio <hid> vozes <fala> [--modos educada,contida]   a mesma fala em tons diferentes
  python3 motor.py estudio <hid> escolher <alvo> <versão> põe a versão no filme (marca a cena para renderizar)
  python3 motor.py estudio <hid> nota <alvo> "texto"      nota do diretor ("" apaga)
  python3 motor.py estudio <hid> aprovar <plano> [--nao]
  python3 motor.py estudio <hid> notas                    refaz só o que tem nota aberta
  python3 motor.py estudio <hid> noite [--seco]           fila da noite: versões + vídeos + notas, uma por vez
  python3 motor.py estudio <hid> render                   renderiza só as cenas com escolha nova
"""
import argparse, json, sys

from motor import story
from motor.base import log


def lista(s):
    return [int(x) for x in s.split(',')] if s else None


def main(argv=None):
    ap = argparse.ArgumentParser(description='motor-microdramas')
    sub = ap.add_subparsers(dest='cmd', required=True)
    p = sub.add_parser('premissas'); p.add_argument('--n', type=int, default=3); p.add_argument('--tema')
    p = sub.add_parser('escolher'); p.add_argument('pid'); p.add_argument('--id')
    p = sub.add_parser('vozes')
    p = sub.add_parser('trilha'); p.add_argument('hid'); p.add_argument('--busca', default='suspense drama piano tension')
    p = sub.add_parser('fichas'); p.add_argument('hid')
    p = sub.add_parser('renderizar'); p.add_argument('hid'); p.add_argument('--variantes', default='camera')
    p.add_argument('--so')
    for nome in ('personagens', 'historia', 'verificar', 'dirigir', 'tudo', 'status'):
        p = sub.add_parser(nome); p.add_argument('hid')
    p = sub.add_parser('cenas'); p.add_argument('hid'); p.add_argument('--so'); p.add_argument('--refazer', action='store_true')
    p = sub.add_parser('produzir'); p.add_argument('hid'); p.add_argument('--so'); p.add_argument('--video')
    p.add_argument('--aprovado'); p.add_argument('--seco', action='store_true')
    p = sub.add_parser('refazer'); p.add_argument('hid'); p.add_argument('--cena', type=int, required=True)
    p.add_argument('--video'); p.add_argument('--aprovado')
    p = sub.add_parser('painel'); p.add_argument('--porta', type=int, default=8790)
    p = sub.add_parser('estudio'); p.add_argument('hid')
    p.add_argument('acao', choices=['takes', 'video', 'vozes', 'escolher', 'nota', 'aprovar', 'notas', 'noite', 'render',
                                    'pendentes'])
    p.add_argument('args', nargs='*'); p.add_argument('--n', type=int, default=2)
    p.add_argument('--modos', default='educada,contida'); p.add_argument('--seco', action='store_true')
    p.add_argument('--nao', action='store_true'); p.add_argument('--variantes', default='camera')
    a = ap.parse_args(argv)

    if a.cmd == 'painel':
        from motor import painel
        painel.servir(a.porta); return 0
    if a.cmd == 'estudio':
        from motor import estudio as e
        x = a.args
        if a.acao == 'takes':
            print(e.takes_imagem(a.hid, x[0], a.n))
        elif a.acao == 'video':
            print(e.takes_video(a.hid, x[0], a.n))
        elif a.acao == 'vozes':
            print(e.takes_voz(a.hid, x[0], a.modos.split(',')))
        elif a.acao == 'escolher':
            print(e.escolher(a.hid, x[0], x[1]))
        elif a.acao == 'nota':
            e.anotar(a.hid, x[0], x[1] if len(x) > 1 else '')
        elif a.acao == 'aprovar':
            e.aprovar(a.hid, x[0], not a.nao)
        elif a.acao == 'notas':
            print(e.refazer_notas(a.hid))
        elif a.acao in ('noite', 'pendentes'):
            r = e.noite(a.hid, a.n, seco=a.seco or a.acao == 'pendentes')
            print(json.dumps(r, ensure_ascii=False, indent=1))
        elif a.acao == 'render':
            print(json.dumps(e.renderizar_sujas(a.hid, a.variantes.split(',')), ensure_ascii=False, indent=1))
        return 0

    if a.cmd == 'premissas':
        for x in story.premissas(a.n, a.tema):
            print(f'\n[{x["id"]}] {x["titulo"]}\n  gancho: {x["gancho"]}\n  vantagem: {x["vantagem_secreta"]}')
        return 0
    if a.cmd == 'escolher':
        m = story.escolher(a.pid, a.id); print(f'história aberta: {m.dir}'); return 0
    if a.cmd == 'personagens':
        story.personagens(a.hid); return 0
    if a.cmd == 'historia':
        story.arco(a.hid); return 0
    if a.cmd == 'cenas':
        story.cenas(a.hid, lista(a.so), a.refazer); return 0
    if a.cmd == 'verificar':
        from motor import verificar
        return verificar.rodar(a.hid)
    if a.cmd == 'dirigir':
        from motor import diretor
        diretor.dirigir(a.hid); return 0
    if a.cmd == 'produzir':
        from motor import producao
        return producao.produzir(a.hid, lista(a.so), a.video, a.aprovado, a.seco)
    if a.cmd == 'renderizar':
        from motor import render
        r = render.renderizar(a.hid, a.variantes.split(','), lista(a.so))
        print(json.dumps(r, ensure_ascii=False, indent=1)); return 0
    if a.cmd == 'vozes':
        from motor import vozes
        print(vozes.criar_refs()); return 0
    if a.cmd == 'fichas':
        from motor import producao
        from motor.memoria import Memoria
        from motor.base import saida
        producao.fichas(Memoria(a.hid), saida(a.hid)); return 0
    if a.cmd == 'trilha':
        from motor import pipeline
        print(pipeline.trilha(a.hid, a.busca)); return 0
    if a.cmd == 'refazer':
        from motor import diretor, producao, render
        diretor.dirigir(a.hid, so=[a.cena], refazer=True)
        rc = producao.produzir(a.hid, [a.cena], a.video, a.aprovado, refazer=True)
        if rc == 0:
            render.renderizar(a.hid, (a.video or 'camera').replace('ambos', 'agnes,kling').split(','), [a.cena])
        return rc
    if a.cmd == 'tudo':
        from motor import pipeline
        return pipeline.tudo(a.hid)
    if a.cmd == 'status':
        from motor.memoria import Memoria
        print(json.dumps(Memoria(a.hid).estado(), ensure_ascii=False, indent=1)); return 0


if __name__ == '__main__':
    sys.exit(main())
