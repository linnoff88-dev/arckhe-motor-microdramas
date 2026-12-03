"""Vozes pelo arckhevox (local): refs novas criadas pelo Edge TTS + clonagem de timbre no chatterbox.

- `criar_refs()` gera, para cada voz `edge-*` do config, uma ref de 10 s (WAV 24 kHz mono, loudnorm).
- `falar()` manda texto + ref ao arckhevox (/api/jobs/tts/upload, engine chatterbox) e baixa o wav.
- Todo wav passa pelo `tem_voz()`: o chatterbox já gravou SILÊNCIO e disse "ok" (bug de 2026-07).
"""
import json, os, re, subprocess, time, urllib.request, uuid
from pathlib import Path

from .base import RAIZ, cfg, log

VOX = cfg().get('vozes', {}).get('url', 'http://localhost:8010')   # arckhevox (TTS local da ARCKHÉ AI)
# o edge-tts 7.2.7 do venv do arckhevox leva 403 da Microsoft (30/11/2026); o uvx usa o mais novo, isolado
EDGE = ['uvx', '--from', 'edge-tts>=7.4', 'edge-tts']
REFS_PADRAO = Path(os.path.expanduser('~/projetos/timesmkt3/media/voice-refs'))
REFS_NOVAS = RAIZ / 'vozes'        # fora do git
AMOSTRA = ('Olha, eu sei exatamente o que aconteceu naquela noite. Ninguém nesta casa vai me enganar '
           'de novo. A verdade sempre aparece, mais cedo ou mais tarde, e quando aparece, cobra caro.')

try:   # revisão de dicção (números por extenso etc.), se o videos-agnes existir
    import sys
    sys.path.insert(0, os.path.expanduser('~/projetos/videos-agnes'))
    from revisao import revisar
except Exception:
    def revisar(t):
        return t, []


def dur(p):
    r = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', str(p)],
                       capture_output=True, text=True)
    try:
        return float(r.stdout.strip())
    except ValueError:
        return 0.0


def volume_medio(p):
    r = subprocess.run(['ffmpeg', '-hide_banner', '-i', str(p), '-af', 'volumedetect', '-f', 'null', '-'],
                       capture_output=True, text=True)
    m = re.search(r'mean_volume:\s*(-?[\d.]+) dB', r.stderr)
    return float(m[1]) if m else -99.0


def tem_voz(p, limite=-40.0):
    return Path(p).exists() and dur(p) > 0.3 and volume_medio(p) > limite


def longa_demais(p, texto):
    """O chatterbox às vezes repete a frase e inventa palavras (medido 02/12/2026: 8 palavras viraram 18 s).
    Ele fala ~1,7 palavra/s; acima de 1,1 s por palavra + 2,5 s é divagação."""
    return dur(p) > 2.5 + 1.1 * len(texto.split())


def ref_de(nome):
    for d in (REFS_NOVAS, REFS_PADRAO):
        if (d / f'{nome}.wav').exists():
            return d / f'{nome}.wav'
    return None


def criar_refs(forcar=False):
    REFS_NOVAS.mkdir(exist_ok=True)
    for nome, e in cfg()['vozes']['edge'].items():
        dest = REFS_NOVAS / f'{nome}.wav'
        if dest.exists() and not forcar:
            continue
        mp3 = REFS_NOVAS / f'{nome}.mp3'
        for t in range(3):   # o serviço do Edge falha de vez em quando (medido 01/12/2026): tenta de novo
            r = subprocess.run(EDGE + ['--voice', e['voz'], f'--pitch={e["pitch"]}', f'--rate={e["rate"]}',
                                       '--text', AMOSTRA, '--write-media', str(mp3)], capture_output=True)
            if r.returncode == 0 and mp3.exists():
                break
            time.sleep(5 * (t + 1))
        else:
            raise RuntimeError(f'edge-tts falhou 3 vezes para {nome}: {r.stderr.decode()[-200:]}')
        subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', str(mp3), '-t', '10', '-ac', '1', '-ar', '24000',
                        '-af', 'loudnorm=I=-20:TP=-2', str(dest)], check=True)
        mp3.unlink()
        log(f'ref nova {dest.name} ({e["voz"]} {e["pitch"]})')
    return sorted(p.name for p in REFS_NOVAS.glob('*.wav'))


def papel_para_ref(papel):
    return cfg()['vozes']['papeis'].get(papel, papel)


def falar(texto, papel, dest, tentativas=3, ajuste=None):
    """Gera a fala com a voz do papel. Devolve a duração ou None. Nunca aceita wav mudo.
    `ajuste`: parâmetros do chatterbox para o tom (exaggeration, cfg_weight, temperature); ver estudio.MODOS."""
    nome = papel_para_ref(papel)
    ref = ref_de(nome)
    if not ref:
        raise FileNotFoundError(f'ref de voz "{nome}" não existe (rode: motor.py vozes)')
    texto, _ = revisar(texto)
    for t in range(tentativas):
        try:
            _job(texto, nome, ref, dest, ajuste)
            if tem_voz(dest) and not longa_demais(dest, texto):
                return dur(dest)
            log(f'wav mudo/curto ou longo demais ({dest}, {dur(dest):.1f} s), tentativa {t + 1}')
        except Exception as e:
            log(f'arckhevox falhou ({str(e)[:80]}), tentativa {t + 1}')
        time.sleep(5)
    return None


def _job(texto, nome, ref, dest, ajuste=None):
    c = {'text': texto, 'engine': 'chatterbox', 'voice': nome, 'lang': 'pt', **(ajuste or {})}
    b = '----motor' + uuid.uuid4().hex
    corpo = b''.join([
        f'--{b}\r\nContent-Disposition: form-data; name="config_json"\r\n\r\n{json.dumps(c)}\r\n'.encode(),
        f'--{b}\r\nContent-Disposition: form-data; name="file"; filename="{nome}.wav"\r\n'
        f'Content-Type: audio/wav\r\n\r\n'.encode() + Path(ref).read_bytes() + b'\r\n',
        f'--{b}--\r\n'.encode()])
    r = urllib.request.Request(f'{VOX}/api/jobs/tts/upload', data=corpo)
    r.add_header('Content-Type', f'multipart/form-data; boundary={b}')
    j = json.loads(urllib.request.urlopen(r, timeout=120).read())
    jid = j.get('job_id') or j.get('id')
    t0 = time.time()
    while time.time() - t0 < 900:
        d = json.loads(urllib.request.urlopen(f'{VOX}/api/jobs/{jid}', timeout=30).read())
        st = d.get('status')
        if st in ('completed', 'done', 'finished'):
            Path(dest).parent.mkdir(parents=True, exist_ok=True)
            Path(dest).write_bytes(urllib.request.urlopen(f'{VOX}/api/jobs/{jid}/audio', timeout=180).read())
            return
        if st in ('failed', 'error'):
            raise RuntimeError(f'job {jid} falhou: {str(d)[:200]}')
        time.sleep(4)
    raise TimeoutError(f'job {jid} passou de 15 min')


def pensamento(src, dest):
    """Pensamento soa diferente da fala: eco curto + filtro. A legenda também muda (render)."""
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', str(src), '-af', cfg()['vozes']['pensamento_filtro'],
                    str(dest)], check=True)
