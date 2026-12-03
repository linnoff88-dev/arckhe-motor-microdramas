"""SceneEngine (05): cada cena escrita vira planos (imagem + movimento + fala), em cenas/<n>.planos.json."""
import json
from concurrent.futures import ThreadPoolExecutor

from .base import gravar, llm_json, log, skill
from .memoria import Memoria


def _dirigir_uma(m, cena, anterior_local, arco_b):
    pers = {p['id']: p for p in m.ler('personagens', [])}
    cen = {c['id']: c for c in m.ler('universo', {})['cenarios']}
    pedido = (f'Cenário: {json.dumps(cen.get(cena["local"], {}), ensure_ascii=False)}\n'
              f'Local da cena anterior: {anterior_local}\n'
              f'Personagens (aparência fixa, não repita no prompt, só use os ids): '
              f'{json.dumps({k: {"nome": v["nome"], "traco": v.get("traco_marcante")} for k, v in pers.items()}, ensure_ascii=False)}\n'
              f'Cena-chave (o plano de reação vira animação): {bool(arco_b.get("chave"))}\n\n'
              f'CENA:\n{json.dumps(cena, ensure_ascii=False)}')
    d = llm_json(skill('dirigir-cenas') + '\n\n' + pedido)
    planos = d['planos'] if isinstance(d, dict) else d
    n = cena['cena']
    for i, p in enumerate(planos, 1):
        p['id'] = f'c{n:02d}p{i:02d}'
        p['personagens'] = [x for x in p.get('personagens', []) if x in pers][:2]
        if p.get('fala') is not None and not (0 <= int(p['fala']) < len(cena['falas'])):
            p['fala'] = None
    # toda fala precisa de um plano: o motor completa o que o diretor esqueceu
    cobertas = {p['fala'] for p in planos if p.get('fala') is not None}
    for i, f in enumerate(cena['falas']):
        if i not in cobertas:
            log(f'cena {n}: fala {i} sem plano — usando close de quem fala', m.hid)
            planos.append({'id': f'c{n:02d}x{i:02d}', 'tipo': f['tipo'], 'fala': i,
                           'personagens': [f['personagem']] if f.get('personagem') else [],
                           'enquadramento': 'close-up', 'movimento': 'static-breath',
                           'prompt': f'vertical 9:16 carckhetic close-up, {f.get("emocao", "")} expression'})
    ordem = lambda p: (p['fala'] if p.get('fala') is not None else (-1 if p['tipo'] == 'estabelecimento' else 999))
    planos.sort(key=ordem)
    if arco_b.get('chave'):
        for p in planos:
            if p['tipo'] == 'reacao':
                p['animar'] = True
                break
    return {'cena': n, 'local': cena['local'], 'chave': bool(arco_b.get('chave')),
            'fim_de_episodio': bool(arco_b.get('fim_de_episodio')), 'planos': planos}


def dirigir(hid, so=None, refazer=False, paralelo=4):
    m = Memoria(hid)
    cenas = m.ler('cenas', [])
    arco = {b['cena']: b for b in m.ler('arco', [])}
    tarefas = []
    for i, c in enumerate(cenas):
        n = c['cena']
        dest = m.dir / 'cenas' / f'{n:02d}.planos.json'
        if (so and n not in so) or (dest.exists() and not refazer):
            continue
        anterior = cenas[i - 1]['local'] if i else None
        tarefas.append((c, anterior, dest))

    def faz(t):
        c, anterior, dest = t
        d = _dirigir_uma(m, c, anterior, arco.get(c['cena'], {}))
        gravar(dest, d)
        m.estado_cena(c['cena'], 'direcao', 'ok', planos=len(d['planos']))
        log(f'cena {c["cena"]}: {len(d["planos"])} planos', hid)

    with ThreadPoolExecutor(paralelo) as ex:
        list(ex.map(faz, tarefas))
    m.estado_passo('dirigir', 'ok')
