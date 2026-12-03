"""Provedores de imagem e vídeo. Cada armadilha medida mora aqui, nunca no núcleo.

  agnes_imagem(dest, prompt, refs)            agnes-image-2.1-flash (grátis)
  agnes_video(dest, imagem, prompt, seg)      agnes-video-2.5-flash, keyframe (grátis)
  kling_video(dest, imagem, prompt, seg)      Kling pela ASSINATURA (CLI oficial `kling`), gasta crédito

Origem: videoanima-skill/provedores.py e microdrama-diario/ferramentas/kling.py (só Agnes e Kling CLI).
"""
import base64, json, math, os, re, shutil, subprocess, time, urllib.error, urllib.request
from pathlib import Path

NEGATIVO = ('text, captions, letters, watermark, speech bubble, extra fingers, deformed face, '
            'morphing face, flicker, duplicate person')


def _env(caminho, nome):
    try:
        for linha in open(os.path.expanduser(caminho)):
            linha = linha.strip()
            if linha.startswith(nome + '='):
                return linha.split('=', 1)[1].strip().strip('"').strip("'")
    except OSError:
        pass
    return None


def chave_agnes():
    """Ordem: variável de ambiente AGNES_API_KEY → .env na raiz do projeto → .env das máquinas ARCKHÉ AI.
    Chave grátis em https://agnes-ai.com/campaign. Nunca imprime o valor."""
    v = os.environ.get('AGNES_API_KEY')
    if v:
        return v
    raiz = Path(__file__).resolve().parent.parent
    for c in (str(raiz / '.env'), '~/projetos/agnes-nei/.env', '~/projetos/openpcbotv2/.env'):
        v = _env(c, 'AGNES_API_KEY')
        if v:
            return v
    raise RuntimeError('AGNES_API_KEY não encontrada: crie a chave grátis em https://agnes-ai.com/campaign e grave '
                       'AGNES_API_KEY=<sua chave> no arquivo .env na raiz do projeto')


def _post(url, body, headers, timeout=400):
    r = urllib.request.Request(url, data=json.dumps(body).encode())
    for k, v in headers.items():
        r.add_header(k, v)
    r.add_header('Content-Type', 'application/json')
    return json.loads(urllib.request.urlopen(r, timeout=timeout).read())


def _get(url, headers, timeout=120):
    r = urllib.request.Request(url)
    for k, v in headers.items():
        r.add_header(k, v)
    return json.loads(urllib.request.urlopen(r, timeout=timeout).read())


def _baixar(url, dest, timeout=300):
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
    Path(dest).write_bytes(urllib.request.urlopen(req, timeout=timeout).read())
    return dest


def data_uri(png):
    mime = 'image/jpeg' if str(png).lower().endswith(('.jpg', '.jpeg')) else 'image/png'
    return f'data:{mime};base64,' + base64.b64encode(Path(png).read_bytes()).decode()


# ------------------------------------------------------------------ AGNES imagem
def agnes_imagem(dest, prompt, refs=None, size='736x1312', tentativas=6):
    """Medido (agnes-nei/NOTAS-API.md): prompt em INGLÊS (PT cai no filtro → 400); `size` em pixels
    porque `ratio` é ignorado no img2img; no máximo 2 refs; ~34% de 503 → backoff; URL temporária."""
    body = {'model': 'agnes-image-2.1-flash', 'prompt': prompt, 'size': size,
            'extra_body': {'response_format': 'url'}}
    if refs:
        body['extra_body']['image'] = [data_uri(r) if Path(str(r)).exists() else r for r in refs[:2]]
    h = {'Authorization': 'Bearer ' + chave_agnes()}
    for t in range(1, tentativas + 1):
        try:
            d = _post('https://apihub.agnes-ai.com/v1/images/generations', body, h)
            _baixar(d['data'][0]['url'], dest, 180)
            return dest
        except urllib.error.HTTPError as e:
            print(f'    agnes img HTTP {e.code} (tentativa {t})', flush=True)
            time.sleep(70 if e.code == 429 else 5 * t)
        except Exception as e:
            print(f'    agnes img falha {t}: {str(e)[:90]}', flush=True)
            time.sleep(5 * t)
    return None


# ------------------------------------------------------------------ AGNES vídeo
def _seg_agnes(seg):
    return str(int(min(12, max(4, math.ceil(seg - 0.1)))))


def agnes_video(dest, imagem, prompt, seg=5, tentativas=4):
    """agnes-video-2.5-flash: mode keyframe, seconds string 4..12, size 720P; 5 req/min (429) na
    criação E na consulta; 400 na consulta = job morto; 404 logo após o POST = ainda não registrou.
    MEDIDO 30/11/2026: keyframe NÃO aceita mais `aspect_ratio` (400 "output follows the input image").
    O quadro vai em JPEG (PNG de 1,3 MB vira 1,7 MB em base64 à toa)."""
    h = {'Authorization': 'Bearer ' + chave_agnes()}
    jpg = Path(str(dest) + '.kf.jpg')
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', str(imagem), '-q:v', '3', str(jpg)], check=True)
    body = {'model': 'agnes-video-2.5-flash', 'prompt': f'{prompt} Avoid: {NEGATIVO}.',
            'mode': 'keyframe', 'seconds': _seg_agnes(seg), 'n': 1, 'size': '720P',
            'first_frame': data_uri(jpg)}
    vid = None
    for t in range(1, tentativas + 1):
        try:
            d = _post('https://apihub.agnes-ai.com/v1/videos', body, h, timeout=300)
            vid = d.get('id') or d.get('task_id') or d.get('video_id')
            break
        except urllib.error.HTTPError as e:
            corpo = ''
            try:
                corpo = e.read().decode()[:200]
            except Exception:
                pass
            print(f'    agnes vídeo HTTP {e.code} (tentativa {t}) {corpo}', flush=True)
            if e.code == 400 and 'invalid_request' in corpo:
                return None          # pedido errado não melhora tentando de novo
            time.sleep(70 if e.code == 429 else 30 * t)
        except Exception as e:
            print(f'    agnes vídeo: {str(e)[:90]}', flush=True)
            time.sleep(6 * t)
    if not vid:
        return None
    t0 = time.time()
    while time.time() - t0 < 1800:
        time.sleep(15)
        try:
            d = _get('https://apihub.agnes-ai.com/v1/videos/' + vid, h)
        except urllib.error.HTTPError as e:
            if e.code == 400:
                print(f'    agnes job {vid[:12]} morto', flush=True)
                return None
            continue
        except Exception:
            continue
        st = d.get('status')
        if st == 'completed':
            u = (d.get('video_url') or d.get('url') or (d.get('metadata') or {}).get('url')
                 or (d.get('data') or [{}])[0].get('url'))
            return _baixar(u, dest, 600) if u else None
        if st == 'failed':
            return None
    return None


# ------------------------------------------------------------------ KLING (assinatura)
CREDITOS_POR_S = {'720p': 6, '1080p': 10}   # kling-video-v3_0 SEM som: 720p MEDIDO 30/11/2026 (6 clipes de 5 s = 180 créditos); 1080p estimado


def kling_bin():
    novo = Path.home() / '.npm-global' / 'bin' / 'kling'
    return os.environ.get('KLING_BIN') or (str(novo) if novo.exists() else (shutil.which('kling') or 'kling'))


def kling_saldo():
    try:
        r = subprocess.run([kling_bin(), 'account'], capture_output=True, text=True, timeout=60)
        m = re.search(r'"availableRemainCredits":\s*([\d.]+)', r.stdout)
        return float(m[1]) if m else None
    except Exception:
        return None


def kling_video(dest, imagem, prompt, seg=5, modelo='kling-video-v3_0', resolucao='720p', aprovado=None):
    """GASTA CRÉDITO. Só roda com `aprovado` (as palavras do OK do Nei). Guarda a resposta crua ANTES
    de ler: o pedido já foi cobrado e o generation_id não pode se perder."""
    if not aprovado:
        raise PermissionError('Kling gasta crédito: passe --aprovado="<palavras do OK>"')
    seg = max(3, min(15, round(seg)))
    cmd = [kling_bin(), 'image_to_video', '--model', modelo, '--image', str(imagem),
           '--duration', str(seg), '--resolution', resolucao, '--enable_audio', 'false',
           '--poll', '900', f'{prompt} Avoid: {NEGATIVO}.']
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=1100)
    bruto = Path(str(dest) + '.kling.json')
    bruto.write_text(r.stdout + ('\n' + r.stderr if r.stderr else ''))
    urls = (re.findall(r'"url_without_watermark":\s*"([^"]+\.mp4[^"]*)"', r.stdout)
            or re.findall(r'"url":\s*"([^"]+\.mp4[^"]*)"', r.stdout))
    if not urls:
        print(f'    kling sem url (resposta em {bruto})', flush=True)
        return None
    return _baixar(urls[0], dest, 600)
