"""Orquestração: `tudo` retoma do primeiro passo que não está ok no estado.json. Cada passo é
idempotente (pula o que já existe), então uma queda no meio custa só o item em andamento."""
import subprocess
from pathlib import Path

from . import diretor, producao, render, story, verificar
from .base import cfg, log, saida
from .memoria import Memoria



def trilha(hid, busca):
    """Música pelo arckhevox (regra do Nei). O musica_v1.py não lê o .env sozinho: quem chama exporta.
    Sem chave do Pixabay nesta máquina → --prefer freesound."""
    import os
    ARCKHÉ AIVOX = Path(cfg().get('trilha', {}).get('arckhevox_dir', '~/projetos/arckhevox')).expanduser()
    if not (ARCKHÉ AIVOX / 'musica_v1.py').exists():
        log(f'trilha: {ARCKHÉ AIVOX}/musica_v1.py não existe; ponha um .mp3 em {saida(hid) / "trilha"} ou siga sem trilha', hid)
        return []
    dest = saida(hid) / 'trilha'
    dest.mkdir(exist_ok=True)
    env = dict(os.environ)
    for linha in (ARCKHÉ AIVOX / '.env').read_text().splitlines():
        if '=' in linha and not linha.strip().startswith('#'):
            k, v = linha.split('=', 1)
            env[k.strip()] = v.strip().strip('"').strip("'")
    r = subprocess.run([str(ARCKHÉ AIVOX / 'venv/bin/python'), 'musica_v1.py', '--query', busca, '--prefer', 'freesound',
                        '--min-duration', '60', '--max-duration', '400', '--outdir', str(dest)],
                       cwd=ARCKHÉ AIVOX, capture_output=True, text=True, timeout=900, env=env)
    log(f'trilha: {r.stdout.strip().splitlines()[-1] if r.stdout.strip() else r.stderr[-200:]}', hid)
    return sorted(p.name for p in dest.glob('*.mp3'))


def tudo(hid):
    m = Memoria(hid)
    passos = m.estado()['passos']
    feito = lambda p: passos.get(p, {}).get('status') == 'ok'
    if not feito('personagens'):
        story.personagens(hid)
    if not feito('arco'):
        story.arco(hid)
    story.cenas(hid)                       # pula as já escritas
    if verificar.rodar(hid):
        log('verificação com ERRO: corrija as cenas (motor.py cenas --so N --refazer) antes de produzir', hid)
        return 1
    diretor.dirigir(hid)                   # pula as já dirigidas
    rc = producao.produzir(hid, video=cfg()['motores']['video_chave'])
    if rc:
        return rc
    var = ['camera'] + ([cfg()['motores']['video_chave']] if cfg()['motores']['video_chave'] != 'camera' else [])
    render.renderizar(hid, var)
    return 0
