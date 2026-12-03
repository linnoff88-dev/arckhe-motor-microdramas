"""Renderização (07): planos → cena (vídeo + voz + legenda) → filme → episódios. Só FFmpeg.

Variante = de onde vêm os clipes animados das cenas-chave: camera (nenhum), agnes ou kling.
Assim o mesmo filme sai em versões comparáveis, diferindo só nesses planos.

Pensamento × fala: o pensamento tem eco/filtro no áudio (vozes.pensamento) e legenda em itálico
amarelo entre parênteses; a fala é branca; a narração é cinza.
"""
import json, os, subprocess
from pathlib import Path

from . import camera
from .base import cfg, gravar, ler, log, saida
from .memoria import Memoria
from .producao import planos_de
from .vozes import dur

FONTE = 'Montserrat ExtraBold'
PAD = 0.35


def _sh(cmd):
    subprocess.run(cmd, check=True)


def _ts(s):
    h, r = divmod(max(0.0, s), 3600)
    mi, se = divmod(r, 60)
    return f'{int(h)}:{int(mi):02d}:{se:05.2f}'


ASS_CAB = """[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 0

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Fala,{f},62,&H00FFFFFF,&H00FFFFFF,&H00000000,&H64000000,1,0,0,0,100,100,0,0,1,5,2,2,70,70,430,1
Style: Pensa,{f},58,&H0015CCFA,&H0015CCFA,&H00000000,&H64000000,1,1,0,0,100,100,0,0,1,5,2,2,70,70,430,1
Style: Narra,{f},54,&H00DDDDDD,&H00DDDDDD,&H00000000,&H64000000,0,1,0,0,100,100,0,0,1,4,2,2,70,70,430,1
Style: Nome,{f},40,&H0015CCFA,&H0015CCFA,&H00000000,&H96000000,1,0,0,0,100,100,2,0,3,3,0,2,70,70,560,1
Style: Titulo,{f},92,&H00FFFFFF,&H00FFFFFF,&H00000000,&H96000000,1,0,0,0,100,100,0,0,1,6,3,8,60,60,260,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""


def _quebra(txt, max_c=26):
    palavras, linhas, atual = txt.split(), [], ''
    for p in palavras:
        if len(atual) + len(p) + 1 > max_c and atual:
            linhas.append(atual); atual = p
        else:
            atual = (atual + ' ' + p).strip()
    linhas.append(atual)
    return '\\N'.join(linhas)


def voz_pronta(wav):
    """Cópia da fala sem silêncio nas pontas e no ritmo do config (cache em vozes/ritmo/). O wav original fica."""
    if not wav or not wav.exists():
        return None
    ritmo = float(cfg()['vozes'].get('ritmo', 1.0))
    dest = wav.parent / 'ritmo' / f'{wav.stem}.r{ritmo:g}.wav'
    if dest.exists() and dest.stat().st_mtime >= wav.stat().st_mtime:
        return dest
    dest.parent.mkdir(exist_ok=True)
    corta = 'silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.05'
    af = f'{corta},areverse,{corta},areverse,atempo={ritmo}'
    _sh(['ffmpeg', '-y', '-v', 'error', '-i', str(wav), '-af', af, str(dest)])
    return dest


def _duracao_plano(p, wav):
    if wav and wav.exists():
        return round(dur(wav) + PAD, 3)
    if p['tipo'] == 'reacao':
        return 4.0 if p.get('animar') else 3.0
    return 2.5


def render_cena(m, n, variante='camera', ja_nomeados=None):
    base = saida(m.hid)
    v = cfg()['visual']
    d = planos_de(m, n)
    cena = next(c for c in m.ler('cenas') if c['cena'] == n)
    pers = {p['id']: p for p in m.ler('personagens', [])}
    pasta = base / 'planos'
    pasta.mkdir(exist_ok=True)
    ja_nomeados = ja_nomeados if ja_nomeados is not None else set()
    partes, eventos, t = [], [], 0.0
    for p in d['planos']:
        img = base / 'imagens' / f'{p["id"]}.png'
        wav = voz_pronta(base / 'vozes' / f'c{n:02d}f{int(p["fala"]):02d}.wav') if p.get('fala') is not None else None
        seg = _duracao_plano(p, wav)
        vid = pasta / f'{p["id"]}.{variante}.v.mp4'
        clipe = base / 'clipes' / f'{p["id"]}.{variante}.mp4'
        if p.get('animar') and variante != 'camera' and clipe.exists():
            camera.ajustar_clipe(clipe, vid, seg, v['largura'], v['altura'], v['fps'])
        else:
            camera.clipe_de_imagem(img, vid, seg, p.get('movimento', 'static-breath'), v['largura'], v['altura'], v['fps'])
        out = pasta / f'{p["id"]}.{variante}.mp4'
        if wav and wav.exists():
            _sh(['ffmpeg', '-y', '-v', 'error', '-i', str(vid), '-i', str(wav), '-filter_complex',
                 f'[1:a]aresample=48000,adelay=120|120,apad[a]', '-map', '0:v', '-map', '[a]', '-t', f'{seg:.3f}',
                 '-c:v', 'copy', '-c:a', 'aac', '-b:a', '160k', '-ac', '2', str(out)])
        else:
            _sh(['ffmpeg', '-y', '-v', 'error', '-i', str(vid), '-f', 'lavfi', '-i', 'anullsrc=r=48000:cl=stereo',
                 '-t', f'{seg:.3f}', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '160k', '-shortest', str(out)])
        vid.unlink()
        partes.append(out)
        if wav:
            f = cena['falas'][int(p['fala'])]
            estilo = {'fala': 'Fala', 'pensamento': 'Pensa', 'narracao': 'Narra'}[f['tipo']]
            texto = _quebra(f['texto'])
            if f['tipo'] == 'pensamento':
                texto = '(' + texto + ')'
            eventos.append(f'Dialogue: 0,{_ts(t + 0.1)},{_ts(t + seg - 0.1)},{estilo},,0,0,0,,{texto}')
            pid = f.get('personagem')
            if pid and pid not in ja_nomeados and f['tipo'] != 'narracao':
                nome = pers[pid]['nome'].split()[0].upper()
                rot = nome + (' · PENSANDO' if f['tipo'] == 'pensamento' else '')
                eventos.append(f'Dialogue: 1,{_ts(t + 0.1)},{_ts(t + min(seg, 2.8))},Nome,,0,0,0,,{rot}')
                ja_nomeados.add(pid)
        t += seg
    lista = pasta / f'c{n:02d}.{variante}.txt'
    lista.write_text(''.join(f"file '{x}'\n" for x in partes))
    junta = pasta / f'c{n:02d}.{variante}.junta.mp4'
    _sh(['ffmpeg', '-y', '-v', 'error', '-f', 'concat', '-safe', '0', '-i', str(lista), '-c', 'copy', str(junta)])
    ass = pasta / f'c{n:02d}.{variante}.ass'
    ass.write_text(ASS_CAB.format(f=FONTE) + '\n'.join(eventos) + '\n')
    dest = base / 'cenas' / f'{n:02d}.{variante}.mp4'
    dest.parent.mkdir(exist_ok=True)
    _sh(['ffmpeg', '-y', '-v', 'error', '-i', str(junta), '-vf', f"ass='{ass}'", '-c:v', 'libx264', '-preset', 'medium',
         '-crf', '20', '-c:a', 'copy', str(dest)])
    junta.unlink()
    for x in partes:
        x.unlink()
    m.estado_cena(n, f'render_{variante}', 'ok', dur=round(t, 2))
    return dest, t


def _concat(arquivos, dest):
    lista = Path(str(dest) + '.txt')
    lista.write_text(''.join(f"file '{x}'\n" for x in arquivos))
    _sh(['ffmpeg', '-y', '-v', 'error', '-f', 'concat', '-safe', '0', '-i', str(lista), '-c', 'copy', str(dest)])
    lista.unlink()
    return dest


def _trilha(base, total):
    """Trilha de fundo baixada pelo arckhevox (musica_v1.py). Opcional: sem ela o filme sai só com vozes."""
    t = sorted((base / 'trilha').glob('*.mp3')) if (base / 'trilha').exists() else []
    return t[0] if t else None


def _acabamento(src, dest, titulo, sub, trilha, cartao_fim=None):
    """Título nos primeiros 3 s, trilha baixa sob as vozes, cartão final congelado."""
    ass = Path(str(dest) + '.ass')
    ev = [f'Dialogue: 0,{_ts(0.2)},{_ts(3.2)},Titulo,,0,0,0,,{_quebra(titulo, 18)}']
    if sub:
        ev.append(f'Dialogue: 0,{_ts(0.2)},{_ts(3.2)},Nome,,0,0,0,,{sub}')
    total = dur(src)
    if cartao_fim:
        ev.append(f'Dialogue: 0,{_ts(total)},{_ts(total + 2.2)},Titulo,,0,0,0,,{cartao_fim}')
    ass.write_text(ASS_CAB.format(f=FONTE).replace('Alignment, MarginL', 'Alignment, MarginL') + '\n'.join(ev) + '\n')
    vf = f"tpad=stop_mode=clone:stop_duration={2.2 if cartao_fim else 0},ass='{ass}'"
    cmd = ['ffmpeg', '-y', '-v', 'error', '-i', str(src)]
    if trilha:
        cmd += ['-stream_loop', '-1', '-i', str(trilha)]
        af = (f'[0:a]apad=pad_dur={2.2 if cartao_fim else 0}[v];[1:a]volume=0.13,afade=t=in:d=1.5[m];'
              f'[v][m]amix=inputs=2:duration=first:dropout_transition=0,loudnorm=I=-16:TP=-1.5[a]')
    else:
        af = f'[0:a]apad=pad_dur={2.2 if cartao_fim else 0},loudnorm=I=-16:TP=-1.5[a]'
    cmd += ['-filter_complex', af, '-vf', vf, '-map', '0:v', '-map', '[a]', '-c:v', 'libx264', '-preset', 'medium',
            '-crf', '20', '-c:a', 'aac', '-b:a', '192k', '-ar', '48000', str(dest)]
    _sh(cmd)
    ass.unlink()
    return dest


def renderizar(hid, variantes=None, so=None):
    m = Memoria(hid)
    base = saida(hid)
    premissa = m.ler('premissa')
    titulo = premissa['titulo']
    variantes = variantes or ['camera']
    cenas = [c['cena'] for c in m.ler('cenas', [])]
    planos = {n: planos_de(m, n) for n in cenas}
    trilha = _trilha(base, 0)
    resultado = {}
    for var in variantes:
        nomeados, arqs, duracoes = set(), [], {}
        for n in cenas:
            dest = base / 'cenas' / f'{n:02d}.{var}.mp4'
            if so and n not in so and dest.exists():
                # cena não pedida: reaproveita, mas marca quem já foi apresentado
                for p in planos[n]['planos']:
                    if p.get('fala') is not None:
                        f = next(c for c in m.ler('cenas') if c['cena'] == n)['falas'][int(p['fala'])]
                        if f.get('personagem'):
                            nomeados.add(f['personagem'])
                arqs.append(dest); duracoes[n] = dur(dest); continue
            d, t = render_cena(m, n, var, nomeados)
            arqs.append(d); duracoes[n] = t
            log(f'cena {n} [{var}] {t:.1f} s', hid)
        bruto = _concat(arqs, base / f'filme.{var}.bruto.mp4')
        filme = _acabamento(bruto, base / f'filme-{var}.mp4', titulo, 'UM MICRODRAMA ORIGINAL', trilha,
                            cartao_fim='CONTINUA…')
        bruto.unlink()
        # episódios: cortes do mesmo filme nas cenas marcadas fim_de_episodio
        eps, atual = [], []
        for n in cenas:
            atual.append(n)
            if planos[n].get('fim_de_episodio') or n == cenas[-1]:
                eps.append(atual); atual = []
        epdir = base / 'episodios' / var
        epdir.mkdir(parents=True, exist_ok=True)
        for f in epdir.glob('*.mp4'):
            f.unlink()
        for i, grupo in enumerate(eps, 1):
            b = _concat([base / 'cenas' / f'{n:02d}.{var}.mp4' for n in grupo], epdir / f'ep{i:02d}.bruto.mp4')
            _acabamento(b, epdir / f'ep{i:02d}.mp4', titulo, f'EPISÓDIO {i}', trilha,
                        cartao_fim='CONTINUA…' if i < len(eps) else 'FIM DA 1ª PARTE')
            b.unlink()
        resultado[var] = {'filme': str(filme), 'duracao': round(dur(filme), 1),
                          'episodios': [{'ep': i, 'cenas': g, 'duracao': round(dur(epdir / f'ep{i:02d}.mp4'), 1)}
                                        for i, g in enumerate(eps, 1)]}
        log(f'filme [{var}] {resultado[var]["duracao"]} s, {len(eps)} episódios', hid)
    gravar(base / 'render.json', resultado)
    m.estado_passo('renderizar', 'ok', variantes=variantes)
    return resultado
