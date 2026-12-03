"""Produção (06): fichas visuais, imagens dos planos, vozes e animação das cenas-chave.

Tudo em ~/projetos/output/arckhe-motor-microdramas/<hid>/. Cada arquivo pronto é pulado na próxima rodada
(retomada sem refazer, sem gastar de novo). `refazer=True` apaga só o que é da cena pedida.
"""
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from . import provedores as pv
from . import vozes
from .base import cfg, gravar, ler, log, saida
from .memoria import Memoria

ESTILOS = {
    'manhua': 'manhua-style digital illustration, semi-realistic webcomic look, soft cel shading, '
              'carckhetic lighting, rich colors, detailed background',
    '3d-chines': 'stylized 3D animated film look, carckhetic lighting, expressive faces, soft global illumination',
    'realista': 'photorealistic carckhetic still, 35mm film look, natural skin texture, shallow depth of field',
    '3d-estilizado': 'stylized 3D render, clean shapes, soft lighting, toy-like but carckhetic',
}
FIM = 'No text, no letters, no captions, no speech bubbles, no watermark.'


def _estilo():
    return ESTILOS[cfg()['visual']['estilo']]


def fichas(m, base):
    """Retrato de referência de cada personagem e prancha de cada cenário (consistência visual)."""
    pers = m.ler('personagens', [])
    cen = m.ler('universo', {})['cenarios']
    tarefas = []
    for p in pers:
        dest = base / 'fichas' / f'{p["id"]}.png'
        prompt = (f'{_estilo()}. Vertical character reference portrait, waist-up, facing camera, neutral '
                  f'plain warm-gray background. {p["prompt_visual"]} {FIM}')
        tarefas.append((dest, prompt, None))
    for c in cen:
        dest = base / 'cenarios' / f'{c["id"]}.png'
        prompt = f'{_estilo()}. Vertical establishing shot, empty of people. {c["prompt_visual"]} {FIM}'
        tarefas.append((dest, prompt, None))
    _imagens(tarefas, m.hid)


def _imagens(tarefas, hid, paralelo=3):
    def faz(t):
        dest, prompt, refs = t
        if dest.exists():
            return
        dest.parent.mkdir(parents=True, exist_ok=True)
        ok = pv.agnes_imagem(dest, prompt, refs)
        log(f'{"imagem" if ok else "FALHOU imagem"} {dest.name}', hid)
    with ThreadPoolExecutor(paralelo) as ex:
        list(ex.map(faz, tarefas))


def _prompt_plano(p, pers, cen_local):
    quem = ' '.join(f'{pers[x]["nome"]}: {pers[x]["prompt_visual"]}' for x in p['personagens'])
    return (f'{_estilo()}. {p["prompt"]}. ' + (f'Characters (keep exactly this look): {quem} ' if quem else '')
            + f'Setting: {cen_local}. {FIM}')


def _refs(p, base, local):
    refs = [base / 'fichas' / f'{x}.png' for x in p['personagens']]
    if len(refs) < 2:
        refs.append(base / 'cenarios' / f'{local}.png')
    return [r for r in refs if r.exists()][:2]


def planos_de(m, n):
    return ler(m.dir / 'cenas' / f'{n:02d}.planos.json')


def imagens_cena(m, n, base):
    d = planos_de(m, n)
    pers = {p['id']: p for p in m.ler('personagens', [])}
    cen = {c['id']: c['prompt_visual'] for c in m.ler('universo', {})['cenarios']}
    tarefas = []
    for p in d['planos']:
        dest = base / 'imagens' / f'{p["id"]}.png'
        tarefas.append((dest, _prompt_plano(p, pers, cen.get(d['local'], '')), _refs(p, base, d['local'])))
    _imagens(tarefas, m.hid)
    faltam = [t[0].name for t in tarefas if not t[0].exists()]
    m.estado_cena(n, 'imagens', 'ok' if not faltam else 'erro', faltam=faltam)
    return not faltam


def vozes_cena(m, n, base):
    cena = next(c for c in m.ler('cenas') if c['cena'] == n)
    pers = {p['id']: p for p in m.ler('personagens', [])}
    falhas = []
    (base / 'vozes').mkdir(parents=True, exist_ok=True)
    for i, f in enumerate(cena['falas']):
        dest = base / 'vozes' / f'c{n:02d}f{i:02d}.wav'
        if vozes.tem_voz(dest):
            continue
        papel = 'narradora' if f['tipo'] == 'narracao' else pers.get(f.get('personagem'), {}).get('voz')
        if not papel:
            falhas.append(i); continue
        bruto = dest.with_suffix('.bruto.wav') if f['tipo'] == 'pensamento' else dest
        if not vozes.falar(f['texto'], papel, bruto):
            falhas.append(i); continue
        if f['tipo'] == 'pensamento':
            vozes.pensamento(bruto, dest)
            bruto.unlink()
    m.estado_cena(n, 'vozes', 'ok' if not falhas else 'erro', falhas=falhas)
    if falhas:
        log(f'cena {n}: vozes falharam {falhas}', m.hid)
    return not falhas


def animar_cena(m, n, base, motores, aprovado=None):
    """Anima o plano marcado `animar` (reação da cena-chave) em cada motor pedido."""
    d = planos_de(m, n)
    ok = True
    for p in d['planos']:
        if not p.get('animar'):
            continue
        img = base / 'imagens' / f'{p["id"]}.png'
        mov = p.get('movimento_video') or 'subtle natural motion, slow camera push-in, hair and fabric move'
        for mot in motores:
            dest = base / 'clipes' / f'{p["id"]}.{mot}.mp4'
            if dest.exists():
                continue
            dest.parent.mkdir(parents=True, exist_ok=True)
            log(f'animando {p["id"]} no {mot}', m.hid)
            if mot == 'agnes':
                r = pv.agnes_video(dest, img, mov, 5)
            elif mot == 'kling':
                k = cfg()['kling']
                r = pv.kling_video(dest, img, mov, 5, k['modelo'], k['resolucao'], aprovado)
                _gasto(base, p['id'], 5 * pv.CREDITOS_POR_S[k['resolucao']], aprovado, bool(r))
            else:
                r = None
            ok = ok and bool(r)
            log(f'{"ok" if r else "FALHOU"} {dest.name}', m.hid)
    m.estado_cena(n, 'animacao', 'ok' if ok else 'erro', motores=motores)
    return ok


def _gasto(base, pid, cred, aprovado, ok):
    g = ler(base / 'gastos.json', [])
    g.append({'plano': pid, 'creditos_estimados': cred, 'aprovado': aprovado, 'ok': ok})
    gravar(base / 'gastos.json', g)


def plano_kling(m, so=None):
    k = cfg()['kling']
    n_anim = 0
    for c in m.ler('cenas', []):
        if so and c['cena'] not in so:
            continue
        d = planos_de(m, c['cena'])
        n_anim += sum(1 for p in (d or {}).get('planos', []) if p.get('animar'))
    cred = n_anim * 5 * pv.CREDITOS_POR_S[k['resolucao']]
    return n_anim, cred


def limpar_cena(base, n):
    pre = f'c{n:02d}'
    for pasta in ('imagens', 'vozes', 'clipes', 'planos'):
        for f in (base / pasta).glob(f'{pre}*') if (base / pasta).exists() else []:
            f.unlink()


def produzir(hid, so=None, video=None, aprovado=None, seco=False, refazer=False):
    m = Memoria(hid)
    base = saida(hid)
    motores = (video or cfg()['motores']['video_chave'])
    motores = ['agnes', 'kling'] if motores == 'ambos' else [motores] if motores != 'camera' else []
    if 'kling' in motores:
        n, cred = plano_kling(m, so)
        saldo = pv.kling_saldo()
        print(f'Kling: {n} clipes de 5 s em {cfg()["kling"]["resolucao"]} ≈ {cred} créditos. Saldo: {saldo}.')
        if seco:
            return 0
        if cred > cfg()['kling']['max_creditos']:
            print(f'acima do teto ({cfg()["kling"]["max_creditos"]}); nada gerado'); return 1
        if not aprovado:
            print('Kling gasta crédito: rode de novo com --aprovado="<palavras do OK>"'); return 1
    elif seco:
        print('nada pago neste plano'); return 0
    fichas(m, base)
    cenas = [c['cena'] for c in m.ler('cenas', []) if not so or c['cena'] in so]
    if refazer:
        for n in cenas:
            limpar_cena(base, n)
    # fase 1: todas as imagens (as animações dependem delas)
    img_ok = {n: imagens_cena(m, n, base) for n in cenas}
    # fase 2: vozes (arckhevox, uma por vez) em paralelo com as animações (Agnes e Kling ao mesmo tempo)
    def todas_vozes():
        return {n: vozes_cena(m, n, base) for n in cenas}

    def anima(par):
        n, mot = par
        return (n, mot), animar_cena(m, n, base, [mot], aprovado)

    pares = [(n, mot) for n in cenas for mot in motores if img_ok[n]]
    with ThreadPoolExecutor(1 + max(1, len(motores))) as ex:
        fv = ex.submit(todas_vozes)
        # um worker por motor: Agnes e Kling andam juntos, cada um na sua fila
        filas = {mot: ex.submit(lambda mot=mot: [anima((n, mot)) for n, mm in pares if mm == mot]) for mot in motores}
        voz_ok = fv.result()
        anim = {k: v for f in filas.values() for k, v in f.result()}
    falhas = [n for n in cenas if not (img_ok[n] and voz_ok[n] and all(anim.get((n, mot), True) for mot in motores))]
    m.estado_passo('produzir', 'ok' if not falhas else 'erro', falhas=falhas)
    log(f'produção: {len(cenas) - len(falhas)}/{len(cenas)} cenas prontas', hid)
    return 1 if falhas else 0
