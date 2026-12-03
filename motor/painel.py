"""Painel do estúdio: um servidor local (só a biblioteca padrão do Python) que mostra e controla as histórias.

  python3 motor.py painel [--porta 8790]      abre em http://127.0.0.1:8790

O que mostra: histórias, episódios, elenco (fichas e vozes), cada plano com as versões, a escolhida,
a nota e a aprovação; cada fala com os tons gravados; a fila da noite; a placa de vídeo e a memória.
O que faz: escolher versão, anotar, aprovar, e disparar (um por vez) versões novas, refazer as notas,
a fila da noite e o render das cenas alteradas. Escuta só no 127.0.0.1. Instala como app (manifest).
"""
import json, mimetypes, subprocess, sys, threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlparse

from . import estudio
from .base import HIST, RAIZ, ler, saida
from .memoria import Memoria
from .producao import planos_de

HTML = Path(__file__).with_name('painel.html')
_TAREFA = {'proc': None, 'desc': None, 'hid': None}
_TRAVA = threading.Lock()


def historias():
    out = []
    for d in sorted(HIST.iterdir()) if HIST.exists() else []:
        if d.is_dir() and not d.name.startswith('_') and (d / 'premissa.json').exists():
            p = ler(d / 'premissa.json', {})
            out.append({'hid': d.name, 'titulo': p.get('titulo', d.name), 'gancho': p.get('gancho', '')})
    return out


def _url(hid, rel):
    return f'/midia/{hid}/{rel}'


def historia(hid):
    m = Memoria(hid)
    base = saida(hid)
    e = estudio.ler_estudio(hid)
    pers = m.ler('personagens', [])
    cenas = m.ler('cenas', [])
    out_cenas, episodios, atual = [], [], []
    for c in cenas:
        n = c['cena']
        d = planos_de(m, n) or {'planos': []}
        planos = []
        for p in d['planos']:
            pid = p['id']
            reg = e['planos'].get(pid, {})
            fala = None
            if p.get('fala') is not None and int(p['fala']) < len(c['falas']):
                f = c['falas'][int(p['fala'])]
                fid = f'c{n:02d}f{int(p["fala"]):02d}'
                rf = e['falas'].get(fid, {})
                fala = {'id': fid, 'tipo': f['tipo'], 'quem': f.get('personagem'), 'texto': f['texto'],
                        'atual': _url(hid, f'vozes/{fid}.wav') if (base / 'vozes' / f'{fid}.wav').exists() else None,
                        'takes': [{'nome': t, 'url': _url(hid, f'takes/{fid}/{t}')} for t in estudio.takes_de(hid, fid)],
                        'escolhido': rf.get('escolhido'), 'nota': rf.get('nota', ''), 'nota_status': rf.get('nota_status')}
            img = base / 'imagens' / f'{pid}.png'
            planos.append({
                'id': pid, 'tipo': p['tipo'], 'enquadramento': p.get('enquadramento', ''), 'prompt': p.get('prompt', ''),
                'animar': bool(p.get('animar')),
                'imagem': _url(hid, f'imagens/{pid}.png') if img.exists() else None,
                'takes': [{'nome': t, 'url': _url(hid, f'takes/{pid}/{t}')} for t in estudio.takes_de(hid, pid)],
                'escolhido': reg.get('escolhido'), 'video': reg.get('video'), 'aprovado': bool(reg.get('aprovado')),
                'nota': reg.get('nota', ''), 'nota_status': reg.get('nota_status'), 'fala': fala})
        out_cenas.append({'cena': n, 'local': c.get('local'), 'objetivo': c.get('objetivo', ''),
                          'chave': bool(d.get('chave')), 'fim_de_episodio': bool(d.get('fim_de_episodio')),
                          'suja': n in e['sujas'], 'planos': planos})
        atual.append(n)
        if d.get('fim_de_episodio') or c is cenas[-1]:
            episodios.append(atual); atual = []
    render = ler(base / 'render.json', {}) or {}
    filmes = {v: {'filme': _url(hid, Path(r['filme']).name), 'duracao': r.get('duracao'),
                  'episodios': [{'ep': x['ep'], 'url': _url(hid, f'episodios/{v}/ep{x["ep"]:02d}.mp4'),
                                 'duracao': x.get('duracao')} for x in r.get('episodios', [])]}
              for v, r in render.items() if isinstance(r, dict) and 'filme' in r}
    return {
        'hid': hid, 'premissa': m.ler('premissa', {}),
        'personagens': [{'id': p['id'], 'nome': p['nome'], 'voz': p.get('voz'), 'mudo': p.get('mudo', False),
                         'ficha': _url(hid, f'fichas/{p["id"]}.png') if (base / 'fichas' / f'{p["id"]}.png').exists() else None}
                        for p in pers],
        'cenarios': [{'id': c['id'], 'nome': c.get('nome', c['id']),
                      'img': _url(hid, f'cenarios/{c["id"]}.png') if (base / 'cenarios' / f'{c["id"]}.png').exists() else None}
                     for c in (m.ler('universo', {}) or {}).get('cenarios', [])],
        'episodios': episodios, 'cenas': out_cenas, 'filmes': filmes,
        'fila': e['fila'], 'sujas': e['sujas'], 'pendentes': len(estudio.pendentes(hid)),
        'notas_abertas': len(estudio.notas_abertas(hid)), 'modos': list(estudio.MODOS),
        'gastos': ler(base / 'gastos.json', []), 'estado': m.estado()['passos'],
    }


def maquina():
    """Placa de vídeo (nvidia-smi) e memória (/proc/meminfo). Sem placa NVIDIA, só a memória."""
    out = {'gpu': None, 'mem': None, 'tarefa': tarefa()}
    try:
        r = subprocess.run(['nvidia-smi', '--query-gpu=name,utilization.gpu,temperature.gpu,memory.used,memory.total',
                            '--format=csv,noheader,nounits'], capture_output=True, text=True, timeout=5)
        if r.returncode == 0 and r.stdout.strip():
            nome, uso, temp, usada, total = [x.strip() for x in r.stdout.strip().splitlines()[0].split(',')]
            out['gpu'] = {'nome': nome, 'uso': uso, 'temp': temp, 'usada': usada, 'total': total}
    except (OSError, subprocess.TimeoutExpired):
        pass
    try:
        mi = {l.split(':')[0]: int(l.split()[1]) for l in open('/proc/meminfo') if l.split()[1].isdigit()}
        out['mem'] = {'total_gb': round(mi['MemTotal'] / 1048576, 1), 'livre_gb': round(mi['MemAvailable'] / 1048576, 1)}
    except (OSError, KeyError):
        pass
    return out


# ---------------- tarefas em segundo plano (uma por vez) ----------------

ACOES = {
    'takes':  lambda hid, a: ['estudio', hid, 'takes', a['alvo']] + (['--n', str(a['n'])] if a.get('n') else []),
    'video':  lambda hid, a: ['estudio', hid, 'video', a['alvo']],
    'vozes':  lambda hid, a: ['estudio', hid, 'vozes', a['alvo'], '--modos', ','.join(a.get('modos') or ['educada', 'contida'])],
    'notas':  lambda hid, a: ['estudio', hid, 'notas'],
    'noite':  lambda hid, a: ['estudio', hid, 'noite'],
    'render': lambda hid, a: ['estudio', hid, 'render'],
}


def tarefa():
    p = _TAREFA['proc']
    if p is None:
        return None
    return {'desc': _TAREFA['desc'], 'hid': _TAREFA['hid'], 'rodando': p.poll() is None, 'rc': p.poll()}


def disparar(hid, acao, args):
    if acao not in ACOES:
        raise ValueError(f'ação desconhecida: {acao}')
    with _TRAVA:
        p = _TAREFA['proc']
        if p is not None and p.poll() is None:
            raise RuntimeError(f'já tem uma tarefa rodando: {_TAREFA["desc"]}')
        cmd = [sys.executable, str(RAIZ / 'motor.py')] + ACOES[acao](hid, args)
        logf = open(saida(hid) / 'estudio.log', 'a')
        _TAREFA.update(proc=subprocess.Popen(cmd, cwd=RAIZ, stdout=logf, stderr=subprocess.STDOUT),
                       desc=' '.join(cmd[2:]), hid=hid)
        return _TAREFA['desc']


# ---------------- servidor ----------------

def _valido(hid):
    return any(h['hid'] == hid for h in historias())


class Painel(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _json(self, dados, cod=200):
        corpo = json.dumps(dados, ensure_ascii=False).encode()
        self.send_response(cod)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Content-Length', str(len(corpo)))
        self.end_headers()
        self.wfile.write(corpo)

    def _arquivo(self, p, tipo=None):
        if not p.is_file():
            return self._json({'erro': 'não achei'}, 404)
        tam = p.stat().st_size
        tipo = tipo or mimetypes.guess_type(p.name)[0] or 'application/octet-stream'
        faixa = self.headers.get('Range')
        ini, fim = 0, tam - 1
        if faixa and faixa.startswith('bytes='):          # o <video> pede pedaços
            a, _, b = faixa[6:].partition('-')
            ini = int(a or 0); fim = min(int(b) if b else tam - 1, tam - 1)
            self.send_response(206)
            self.send_header('Content-Range', f'bytes {ini}-{fim}/{tam}')
        else:
            self.send_response(200)
        self.send_header('Content-Type', tipo)
        self.send_header('Accept-Ranges', 'bytes')
        self.send_header('Content-Length', str(fim - ini + 1))
        self.send_header('Cache-Control', 'no-cache')
        self.end_headers()
        with open(p, 'rb') as f:
            f.seek(ini)
            resto = fim - ini + 1
            while resto > 0:
                bloco = f.read(min(1 << 20, resto))
                if not bloco:
                    break
                try:
                    self.wfile.write(bloco)
                except (BrokenPipeError, ConnectionResetError):
                    return
                resto -= len(bloco)

    def do_GET(self):
        u = urlparse(self.path)
        partes = [unquote(x) for x in u.path.strip('/').split('/') if x]
        try:
            if not partes:
                return self._arquivo(HTML, 'text/html; charset=utf-8')
            if partes == ['manifest.webmanifest']:
                return self._json({'name': 'Estúdio de microdramas', 'short_name': 'Estúdio', 'start_url': '/',
                                   'display': 'standalone', 'background_color': '#0a0a14', 'theme_color': '#0a0a14',
                                   'icons': [{'src': '/icone.svg', 'sizes': 'any', 'type': 'image/svg+xml'}]})
            if partes == ['icone.svg']:
                svg = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><rect width="64" height="64" rx="14" '
                       'fill="#0a0a14"/><rect x="18" y="10" width="28" height="44" rx="5" fill="none" stroke="#FACC15" '
                       'stroke-width="4"/><path d="M28 24l12 8-12 8z" fill="#FACC15"/></svg>').encode()
                self.send_response(200); self.send_header('Content-Type', 'image/svg+xml')
                self.send_header('Content-Length', str(len(svg))); self.end_headers(); self.wfile.write(svg); return
            if partes == ['api', 'historias']:
                return self._json(historias())
            if partes == ['api', 'maquina']:
                return self._json(maquina())
            if len(partes) == 3 and partes[:2] == ['api', 'h'] and _valido(partes[2]):
                return self._json(historia(partes[2]))
            if len(partes) >= 3 and partes[0] == 'midia' and _valido(partes[1]):
                raiz = saida(partes[1]).resolve()
                p = (raiz / '/'.join(partes[2:])).resolve()
                if raiz not in p.parents:                    # nada fora da pasta da história
                    return self._json({'erro': 'caminho fora da história'}, 403)
                return self._arquivo(p)
            return self._json({'erro': 'não achei'}, 404)
        except Exception as ex:
            return self._json({'erro': str(ex)[:300]}, 500)

    def do_POST(self):
        partes = [x for x in urlparse(self.path).path.strip('/').split('/') if x]
        if self.headers.get('Origin') not in (None, f'http://{self.headers.get("Host")}'):
            return self._json({'erro': 'origem recusada'}, 403)       # outra página do navegador não manda aqui
        try:
            n = int(self.headers.get('Content-Length') or 0)
            a = json.loads(self.rfile.read(n) or b'{}')
            if len(partes) != 4 or partes[:2] != ['api', 'h'] or not _valido(partes[2]):
                return self._json({'erro': 'não achei'}, 404)
            hid, acao = partes[2], partes[3]
            if acao == 'escolher':
                return self._json({'ok': estudio.escolher(hid, a['alvo'], a['take'])})
            if acao == 'nota':
                estudio.anotar(hid, a['alvo'], a.get('texto', '')); return self._json({'ok': True})
            if acao == 'aprovar':
                estudio.aprovar(hid, a['alvo'], a.get('sim', True)); return self._json({'ok': True})
            if acao == 'rodar':
                return self._json({'ok': disparar(hid, a['acao'], a)})
            return self._json({'erro': 'ação desconhecida'}, 404)
        except (KeyError, ValueError, FileNotFoundError) as ex:
            return self._json({'erro': str(ex)[:300]}, 400)
        except RuntimeError as ex:
            return self._json({'erro': str(ex)[:300]}, 409)


def servir(porta=8790, host='127.0.0.1'):
    srv = ThreadingHTTPServer((host, porta), Painel)
    print(f'painel do estúdio: http://{host}:{porta}  (Ctrl+C para fechar)', flush=True)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    return srv
