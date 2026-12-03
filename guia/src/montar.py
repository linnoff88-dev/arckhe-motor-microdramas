#!/usr/bin/env python3
"""Monta guia/index.html (PT) e, se existirem, guia/en/ e guia/es/ a partir de src/:
cabeçalho por idioma + estilo.css + corpo.<lang>.html + scripts.html. Uma fonte de CSS e JS para os três.

  python3 guia/src/montar.py
"""
from pathlib import Path

SRC = Path(__file__).resolve().parent
GUIA = SRC.parent
URL = 'https://linnoff88-dev.github.io/arckhe-motor-microdramas/guia/'

META = {
    'pt': ('pt-BR', 'Motor de microdramas — sua novela vertical, sem atores, com memória narrativa',
           'Kit grátis do ARCKHÉ AI. Você escolhe a premissa; o motor escreve cena por cena lendo a memória narrativa, '
           'confere cada segredo e entrega o filme vertical e os episódios.',
           'Sua novela, sem atores. A memória guarda tudo. O motor faz os episódios.', ''),
    'en': ('en', 'Microdrama engine — your vertical soap opera, no actors, with narrative memory',
           'Free ARCKHÉ AI kit. You pick the premise; the engine writes scene by scene reading the narrative memory, '
           'checks every secret and delivers the vertical film and the episodes.',
           'Your soap, no actors. Memory holds the plot. It makes the episodes.', 'en/'),
    'es': ('es', 'Motor de microdramas — tu telenovela vertical, sin actores, con memoria narrativa',
           'Kit gratuito de ARCKHÉ AI. Eliges la premisa; el motor escribe escena por escena leyendo la memoria narrativa, '
           'revisa cada secreto y entrega la película vertical y los episodios.',
           'Tu novela, sin actores. La memoria guarda todo. El motor hace episodios.', 'es/'),
}


JS_TXT = {
    'en': [("'Tema escuro'", "'Dark theme'"), ("'Tema claro'", "'Light theme'"), ("'Copiado'", "'Copied'"),
           ("'Pedido copiado.'", "'Request copied.'"), ("'Selecione o texto e copie'", "'Select the text and copy'"),
           ("pausar:'Pausar',repetir:'Repetir'", "pausar:'Pause',repetir:'Replay'")],
    'es': [("'Tema escuro'", "'Tema oscuro'"), ("'Tema claro'", "'Tema claro'"), ("'Copiado'", "'Copiado'"),
           ("'Pedido copiado.'", "'Pedido copiado.'"), ("'Selecione o texto e copie'", "'Selecciona el texto y cópialo'"),
           ("pausar:'Pausar',repetir:'Repetir'", "pausar:'Pausar',repetir:'Repetir'")],
}


def cabeca(lang):
    hl, titulo, desc, og, sub = META[lang]
    banner = 'banner.jpg' if lang == 'pt' else f'banner-{lang}.jpg'
    return f'''<!DOCTYPE html>
<!-- Guia ({lang}) do motor-microdramas. Fonte: guia/src/ (montar.py). Não edite o index.html à mão. -->
<html lang="{hl}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{titulo}</title>
<meta name="description" content="{desc}">
<meta property="og:title" content="{titulo}">
<meta property="og:description" content="{og}">
<meta property="og:image" content="{URL}assets/{banner}">
<link rel="alternate" hreflang="pt-BR" href="{URL}">
<link rel="alternate" hreflang="en" href="{URL}en/">
<link rel="alternate" hreflang="es" href="{URL}es/">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Sora:wght@600;800&family=Inter:wght@400;500;600&display=swap" rel="stylesheet">
<style>
'''


def main():
    css = (SRC / 'estilo.css').read_text()
    js = (SRC / 'scripts.html').read_text()
    for lang in META:
        corpo = SRC / f'corpo.{lang}.html'
        if not corpo.exists():
            continue
        js_l = js
        for a, b in JS_TXT.get(lang, []):
            js_l = js_l.replace(a, b)
        html = cabeca(lang) + css + '</style>\n</head>\n' + corpo.read_text() + '\n' + js_l + '\n</body>\n</html>\n'
        dest = GUIA / ('index.html' if lang == 'pt' else f'{lang}/index.html')
        dest.parent.mkdir(exist_ok=True)
        dest.write_text(html)
        print(f'{dest.relative_to(GUIA.parent)}: {len(html)} bytes')


if __name__ == '__main__':
    main()
