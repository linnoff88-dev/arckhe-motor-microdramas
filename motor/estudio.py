"""Modo estúdio: versões (takes) de cada plano e de cada fala, escolha, notas do diretor e fila da noite.

Tudo usa os motores que o projeto já tem (Agnes para imagem e vídeo, chatterbox do arckhevox para voz).
Nenhum modelo novo, nada pago: o Kling continua só no `produzir --aprovado`.

Arquivos, em ~/projetos/output/arckhe-motor-microdramas/<hid>/:
  takes/<plano>/img-0.png        a imagem que já existia (guardada antes da primeira versão nova)
  takes/<plano>/img-N.png        versões novas (N = 1, 2, …)
  takes/<plano>/vid-agnes-N.mp4  versões de animação dos planos marcados `animar`
  takes/<fala>/voz-<modo>.wav    a mesma fala em tons diferentes (fala = c07f02)
  estudio.json                   escolhas, notas, aprovações, cenas a renderizar e a fila

Escolher uma versão copia o arquivo para o lugar que o render já lê (imagens/, clipes/, vozes/)
e marca a cena como "a renderizar". O render continua o mesmo.
"""
import shutil, threading
from datetime import datetime

from . import provedores as pv
from . import vozes
from .base import gravar, ler, llm, log, saida
from .memoria import Memoria
from .producao import _prompt_plano, _refs, planos_de

_TRAVA = threading.RLock()

# Tom da fala = parâmetros do chatterbox (o modelo não lê instrução de emoção; muda a expressividade).
MODOS = {
    'neutra':   {'exaggeration': 0.5, 'cfg_weight': 0.5, 'temperature': 0.75},
    'educada':  {'exaggeration': 0.35, 'cfg_weight': 0.6, 'temperature': 0.6},
    'contida':  {'exaggeration': 0.3, 'cfg_weight': 0.3, 'temperature': 0.6},   # segurando o choro, falando devagar
    'intensa':  {'exaggeration': 0.85, 'cfg_weight': 0.35, 'temperature': 0.8},
    'variacao': {'exaggeration': 0.55, 'cfg_weight': 0.5, 'temperature': 1.0},
}
# nota do diretor numa fala → modo (palavras do português do dia a dia)
PALAVRAS_MODO = [
    ('contida', ('choro', 'chorar', 'contid', 'segur', 'triste', 'baixinho', 'devagar', 'sussurr')),
    ('intensa', ('raiva', 'grit', 'intens', 'brava', 'furios', 'forte', 'nervos')),
    ('educada', ('educad', 'gentil', 'calm', 'suave', 'polid', 'doce')),
]


def modo_da_nota(nota):
    n = (nota or '').lower()
    for modo, chaves in PALAVRAS_MODO:
        if any(c in n for c in chaves):
            return modo
    return 'variacao'


# ---------------- estado do estúdio ----------------

def _arq(hid):
    return saida(hid) / 'estudio.json'


def ler_estudio(hid):
    e = ler(_arq(hid), {}) or {}
    e.setdefault('planos', {})
    e.setdefault('falas', {})
    e.setdefault('sujas', [])
    e.setdefault('fila', {})
    return e


def _mexe(hid, fn):
    with _TRAVA:
        e = ler_estudio(hid)
        r = fn(e)
        gravar(_arq(hid), e)
        return r


def _cena_de(alvo):
    return int(alvo[1:3])


def _suja(e, n):
    if n not in e['sujas']:
        e['sujas'].append(n)
        e['sujas'].sort()


# ---------------- takes ----------------

def takes_de(hid, alvo):
    """Lista as versões de um plano (img-*, vid-*) ou de uma fala (voz-*), ordenadas."""
    d = saida(hid) / 'takes' / alvo
    if not d.exists():
        return []
    return sorted(f.name for f in d.iterdir() if f.is_file() and not f.name.startswith('.'))


def _guarda_original(base, pid):
    """Antes da 1ª versão nova, a imagem atual vira img-0 (nada se perde)."""
    atual = base / 'imagens' / f'{pid}.png'
    d = base / 'takes' / pid
    d.mkdir(parents=True, exist_ok=True)
    if atual.exists() and not (d / 'img-0.png').exists():
        shutil.copy2(atual, d / 'img-0.png')
    return d


def _proximo(d, prefixo, ext):
    n = 1
    while (d / f'{prefixo}{n}{ext}').exists():
        n += 1
    return d / f'{prefixo}{n}{ext}'


def _plano(m, pid):
    d = planos_de(m, _cena_de(pid))
    p = next((x for x in (d or {}).get('planos', []) if x['id'] == pid), None)
    if not p:
        raise KeyError(f'plano {pid} não existe')
    return d, p


def takes_imagem(hid, pid, n=2, prompt=None):
    """Gera `n` versões novas da imagem de um plano (Agnes). `prompt` troca o prompt só desta rodada."""
    m = Memoria(hid)
    base = saida(hid)
    d, p = _plano(m, pid)
    pers = {x['id']: x for x in m.ler('personagens', [])}
    cen = {c['id']: c['prompt_visual'] for c in m.ler('universo', {})['cenarios']}
    if prompt:
        p = dict(p, prompt=prompt)
    texto = _prompt_plano(p, pers, cen.get(d['local'], ''))
    pasta = _guarda_original(base, pid)
    novos = []
    for _ in range(n):
        dest = _proximo(pasta, 'img-', '.png')
        if pv.agnes_imagem(dest, texto, _refs(p, base, d['local'])):
            novos.append(dest.name)
        log(f'estúdio: {"versão" if dest.exists() else "FALHOU versão"} {pid}/{dest.name}', hid)
    return novos


def takes_video(hid, pid, n=2, movimento=None):
    """Versões de animação (Agnes, grátis) de um plano marcado `animar`. Kling fica no `produzir --aprovado`."""
    m = Memoria(hid)
    base = saida(hid)
    _, p = _plano(m, pid)
    img = base / 'imagens' / f'{pid}.png'
    if not img.exists():
        raise FileNotFoundError(f'{pid}: sem imagem escolhida ainda')
    mov = movimento or p.get('movimento_video') or 'subtle natural motion, slow camera push-in'
    pasta = base / 'takes' / pid
    pasta.mkdir(parents=True, exist_ok=True)
    novos = []
    for _ in range(n):
        dest = _proximo(pasta, 'vid-agnes-', '.mp4')
        if pv.agnes_video(dest, img, mov, 5):
            novos.append(dest.name)
        log(f'estúdio: {"vídeo" if dest.exists() else "FALHOU vídeo"} {pid}/{dest.name}', hid)
    return novos


def _fala(m, fid):
    n, i = int(fid[1:3]), int(fid[4:6])
    cena = next(c for c in m.ler('cenas') if c['cena'] == n)
    return cena['falas'][i]


def takes_voz(hid, fid, modos=('educada', 'contida')):
    """A mesma fala em tons diferentes (chatterbox). fid = c07f02. Pensamento recebe o mesmo filtro do motor."""
    m = Memoria(hid)
    base = saida(hid)
    f = _fala(m, fid)
    pers = {p['id']: p for p in m.ler('personagens', [])}
    papel = 'narradora' if f['tipo'] == 'narracao' else pers.get(f.get('personagem'), {}).get('voz')
    pasta = base / 'takes' / fid
    pasta.mkdir(parents=True, exist_ok=True)
    atual = base / 'vozes' / f'{fid}.wav'
    if atual.exists() and not (pasta / 'voz-original.wav').exists():
        shutil.copy2(atual, pasta / 'voz-original.wav')
    novos = []
    for modo in modos:
        if modo not in MODOS:
            raise KeyError(f'modo "{modo}" não existe: {", ".join(MODOS)}')
        dest = pasta / f'voz-{modo}.wav'
        if dest.exists():
            dest = _proximo(pasta, f'voz-{modo}-', '.wav')
        bruto = dest.with_suffix('.bruto.wav') if f['tipo'] == 'pensamento' else dest
        if vozes.falar(f['texto'], papel, bruto, ajuste=MODOS[modo]):
            if f['tipo'] == 'pensamento':
                vozes.pensamento(bruto, dest)
                bruto.unlink()
            novos.append(dest.name)
        log(f'estúdio: {"voz" if dest.exists() else "FALHOU voz"} {fid}/{dest.name}', hid)
    return novos


# ---------------- escolha, notas, aprovação ----------------

def escolher(hid, alvo, take):
    """Põe a versão escolhida onde o render lê e marca a cena para renderizar de novo."""
    base = saida(hid)
    src = base / 'takes' / alvo / take
    if not src.exists() or '/' in take or '..' in take:
        raise FileNotFoundError(f'{alvo}/{take} não existe')
    if take.startswith('img-'):
        dest, chave = base / 'imagens' / f'{alvo}.png', 'planos'
    elif take.startswith('vid-agnes-'):
        dest, chave = base / 'clipes' / f'{alvo}.agnes.mp4', 'planos'
    elif take.startswith('voz-'):
        dest, chave = base / 'vozes' / f'{alvo}.wav', 'falas'
    else:
        raise ValueError(f'versão desconhecida: {take}')
    dest.parent.mkdir(parents=True, exist_ok=True)
    if take.startswith('img-'):
        _guarda_original(base, alvo)
    shutil.copy2(src, dest)

    def f(e):
        reg = e[chave].setdefault(alvo, {})
        reg['video' if take.startswith('vid-') else 'escolhido'] = take
        reg['escolhido_em'] = datetime.now().isoformat(timespec='seconds')
        _suja(e, _cena_de(alvo))
    _mexe(hid, f)
    log(f'estúdio: escolhido {alvo} ← {take}', hid)
    return str(dest)


def anotar(hid, alvo, texto):
    """Nota do diretor num plano (c07p03) ou numa fala (c07f02). Texto vazio apaga a nota."""
    chave = 'falas' if alvo[3] == 'f' else 'planos'

    def f(e):
        reg = e[chave].setdefault(alvo, {})
        if texto.strip():
            reg['nota'] = texto.strip()
            reg['nota_status'] = 'aberta'
        else:
            reg.pop('nota', None); reg.pop('nota_status', None)
    _mexe(hid, f)


def aprovar(hid, pid, sim=True):
    _mexe(hid, lambda e: e['planos'].setdefault(pid, {}).__setitem__('aprovado', bool(sim)))


def notas_abertas(hid):
    e = ler_estudio(hid)
    return [(ch, alvo, r['nota']) for ch in ('planos', 'falas') for alvo, r in e[ch].items()
            if r.get('nota') and r.get('nota_status') == 'aberta']


def _prompt_com_nota(prompt, nota):
    """A nota (em português) reescreve o prompt da imagem pela assinatura (claude -p). Sem LLM, acrescenta."""
    try:
        txt = llm('Rewrite this image prompt applying the director note. Keep everything the note does not '
                  'change (characters, place, framing, style). Reply ONLY with the new prompt, in English, '
                  f'one paragraph.\n\nPROMPT:\n{prompt}\n\nDIRECTOR NOTE (Portuguese):\n{nota}', modelo='sonnet')
        txt = txt.strip().strip('"')
        if 20 < len(txt) < 2000:
            return txt
    except Exception as ex:   # sem claude no PATH, timeout…
        log(f'estúdio: nota sem LLM ({str(ex)[:60]}), acrescentando ao prompt')
    return f'{prompt}. Director note: {nota}'


def refazer_notas(hid, n=1):
    """Refaz só o que tem nota aberta: plano → imagem nova com o prompt reescrito; fala → voz no tom da nota."""
    m = Memoria(hid)
    feitos = []
    for chave, alvo, nota in notas_abertas(hid):
        if chave == 'planos':
            _, p = _plano(m, alvo)
            novos = takes_imagem(hid, alvo, n, prompt=_prompt_com_nota(p['prompt'], nota))
        else:
            novos = takes_voz(hid, alvo, [modo_da_nota(nota)])
        if novos:
            def f(e, chave=chave, alvo=alvo, novos=novos):
                r = e[chave][alvo]
                r['nota_status'] = 'feita'
                r['nota_versoes'] = novos
            _mexe(hid, f)
            feitos.append((alvo, novos))
    return feitos


# ---------------- fila da noite ----------------

def pendentes(hid, por_plano=2):
    """O que a fila da noite faria: planos aprovados (ou todos, se ninguém aprovou nada) sem `por_plano`
    versões novas de imagem; planos `animar` sem versões de vídeo; e as notas abertas."""
    m = Memoria(hid)
    e = ler_estudio(hid)
    aprovados = {pid for pid, r in e['planos'].items() if r.get('aprovado')}
    itens = []
    for c in m.ler('cenas', []):
        d = planos_de(m, c['cena'])
        for p in (d or {}).get('planos', []):
            if aprovados and p['id'] not in aprovados:
                continue
            tk = takes_de(hid, p['id'])
            novas = [t for t in tk if t.startswith('img-') and t != 'img-0.png']
            if len(novas) < por_plano:
                itens.append({'tipo': 'imagem', 'alvo': p['id'], 'n': por_plano - len(novas)})
            if p.get('animar') and not any(t.startswith('vid-agnes-') for t in tk):
                itens.append({'tipo': 'video', 'alvo': p['id'], 'n': 2})
    for chave, alvo, nota in notas_abertas(hid):
        itens.append({'tipo': 'nota', 'alvo': alvo, 'nota': nota})
    return itens


def noite(hid, por_plano=2, seco=False):
    """Roda a fila inteira, um item por vez, gravando o progresso no estudio.json (o painel mostra)."""
    itens = pendentes(hid, por_plano)
    if seco:
        return itens
    inicio = datetime.now().isoformat(timespec='seconds')
    _mexe(hid, lambda e: e.__setitem__('fila', {'rodando': True, 'total': len(itens), 'feitos': 0,
                                                 'falhas': [], 'atual': None, 'inicio': inicio}))
    for i, it in enumerate(itens):
        _mexe(hid, lambda e, it=it: e['fila'].__setitem__('atual', f'{it["tipo"]} {it["alvo"]}'))
        try:
            if it['tipo'] == 'imagem':
                ok = takes_imagem(hid, it['alvo'], it['n'])
            elif it['tipo'] == 'video':
                ok = takes_video(hid, it['alvo'], it['n'])
            else:
                ok = True
        except Exception as ex:
            log(f'estúdio: fila falhou em {it["alvo"]}: {str(ex)[:120]}', hid)
            ok = False

        def f(e, i=i, it=it, ok=ok):
            e['fila']['feitos'] = i + 1
            if not ok:
                e['fila']['falhas'].append(it['alvo'])
        _mexe(hid, f)
    if any(it['tipo'] == 'nota' for it in itens):
        refazer_notas(hid)
    _mexe(hid, lambda e: e['fila'].update(rodando=False, atual=None,
                                          fim=datetime.now().isoformat(timespec='seconds')))
    log(f'estúdio: fila da noite terminou ({len(itens)} itens)', hid)
    return itens


def renderizar_sujas(hid, variantes=('camera',)):
    """Renderiza de novo só as cenas que tiveram escolha nova desde o último render."""
    from . import render
    sujas = ler_estudio(hid)['sujas']
    if not sujas:
        return {}
    r = render.renderizar(hid, list(variantes), sujas)
    _mexe(hid, lambda e: e.__setitem__('sujas', [n for n in e['sujas'] if n not in sujas]))
    return r
