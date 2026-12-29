"""Build the web version of the notebooks (web/notebook*.html), served by GitHub Pages.

Usage: python scripts/build_html.py
Adds a navigation bar, a table of contents and a button that hides the code.
Also writes index.html, which shows the slides under the same bar.
"""
import html
import re
from pathlib import Path

from nbconvert import HTMLExporter

ROOT = Path(__file__).resolve().parent.parent
REPO = 'https://github.com/bader28-lab/music-streaming-trends-forecasting'
PAGES = [('01_analyse_catalogue', 'notebook-1.html', '1. Analyse du catalogue'),
         ('02_prevision_series_temporelles', 'notebook-2.html', '2. Prévision des tendances')]

CSS = """<style>
:root { --accent: #ff3300; --ink: #111; --line: #e4e4e4; --bar: 52px; --side: 290px; }
html { scroll-behavior: smooth; scroll-padding-top: calc(var(--bar) + 16px); }
body.jp-Notebook { margin: 0; padding: calc(var(--bar) + 24px) 32px 80px calc(var(--side) + 32px) !important; background: #fff; }
body.jp-Notebook > main { max-width: 1080px; margin: 0 auto; }
.nb-bar { position: fixed; inset: 0 0 auto 0; height: var(--bar); z-index: 50; display: flex; align-items: center; gap: 22px; padding: 0 24px;
  background: #fff; border-bottom: 1px solid var(--line); font: 500 14px/1 -apple-system, "Segoe UI", Roboto, sans-serif; white-space: nowrap; overflow-x: auto; }
.nb-bar a { color: var(--ink) !important; text-decoration: none; padding: 19px 0 16px; border-bottom: 3px solid transparent; }
.nb-bar .nom { font-weight: 800; }
.nb-bar a:hover, .nb-bar a.on { border-color: var(--accent); }
.nb-bar button { margin-left: auto; font: inherit; padding: 8px 14px; border: 1px solid var(--ink); background: #fff; color: var(--ink); cursor: pointer; }
.nb-bar button:hover { background: var(--ink); color: #fff; }
.nb-toc { position: fixed; top: var(--bar); left: 0; bottom: 0; width: var(--side); box-sizing: border-box; overflow-y: auto; padding: 20px 16px 40px 24px;
  border-right: 1px solid var(--line); background: #fafafa; font: 13px/1.4 -apple-system, "Segoe UI", Roboto, sans-serif; }
.nb-toc a { display: block; color: #444 !important; text-decoration: none; padding: 4px 8px; border-left: 2px solid transparent; }
.nb-toc a.h2 { font-weight: 600; color: var(--ink) !important; margin-top: 8px; }
.nb-toc a.h3 { padding-left: 20px; }
.nb-toc a:hover, .nb-toc a.on { border-color: var(--accent); background: #fff; }
.no-code .jp-CodeCell .jp-Cell-inputWrapper { display: none; }
.jp-OutputArea-output { overflow-x: auto; }
@media (max-width: 1000px) { .nb-toc { display: none; } body.jp-Notebook { padding: calc(var(--bar) + 16px) 12px 60px !important; } }
@media print { .nb-bar, .nb-toc { display: none; } body.jp-Notebook { padding: 0 !important; } }
</style>
<link rel="stylesheet" href="/menu.css"><script src="/menu.js"></script>"""

JS = """<script>
const bouton = document.getElementById('nb-code');
bouton.onclick = () => {
  const cache = document.body.classList.toggle('no-code');
  bouton.textContent = cache ? 'Afficher le code' : 'Masquer le code';
  bouton.setAttribute('aria-pressed', cache);
};
const liens = new Map([...document.querySelectorAll('.nb-toc a')].map(a => [decodeURIComponent(a.hash.slice(1)), a]));
const titres = [...document.querySelectorAll('main h2[id], main h3[id]')].filter(t => liens.has(t.id));
let actif;
const suivre = () => {
  const t = titres.filter(t => t.getBoundingClientRect().top < 120).pop() || titres[0];
  const a = liens.get(t.id);
  if (a === actif) return;
  if (actif) actif.classList.remove('on');
  a.classList.add('on'); a.scrollIntoView({block: 'nearest'}); actif = a;
};
addEventListener('scroll', suivre, {passive: true}); suivre();
</script>"""

def menu(actif, bouton):
    """Navigation bar shared by every page of the project."""
    racine = 'web/' if actif == 'index.html' else ''
    on = lambda page: ' class=on aria-current=page' if page == actif else ''
    accueil = './' if actif == 'index.html' else '../'
    liens = f'<a href="{accueil}"{on("index.html")}>Présentation</a>' + ''.join(f'<a href="{racine}{f}"{on(f)}>{t}</a>' for _, f, t in PAGES)
    return f'<nav class="nb-bar" aria-label="Navigation"><a class="nom" href="/">Bader B.</a>{liens}<a href="{REPO}">GitHub</a>{bouton}</nav>'


for notebook, sortie, _ in PAGES:
    page, _ = HTMLExporter(template_name='lab').from_filename(str(ROOT / 'notebooks' / f'{notebook}.ipynb'))
    titres = []

    def identifiant(m):
        """Give each heading a simple id, and keep it for the table of contents."""
        niveau, contenu = m.group(1), m.group(2)
        texte = html.unescape(re.sub(r'<[^>]+>', '', re.sub(r'<a class="anchor-link".*?</a>', '', contenu))).strip()
        ident = f's{len(titres) + 1}'
        titres.append((niveau, ident, texte))
        return f'<h{niveau} id="{ident}">{contenu.replace(chr(182), "")}</h{niveau}>'

    page = re.sub(r'<h([23]) id="[^"]*">(.*?)</h\1>', identifiant, page, flags=re.S)
    barre = menu(sortie, '<button id="nb-code" type="button">Masquer le code</button>')
    toc = '<nav class="nb-toc" aria-label="Sommaire">' + ''.join(
        f'<a class="h{n}" href="#{i}">{html.escape(t)}</a>' for n, i, t in titres) + '</nav>'
    titre = dict((f, t) for _, f, t in PAGES)[sortie]
    page = re.sub(r'<title>.*?</title>', f'<title>{titre} | Tendances du streaming musical</title>', page, count=1)
    page = page.replace('<html>', '<html lang="fr">', 1).replace('</head>', CSS + '</head>', 1)
    page = re.sub(r'(<body[^>]*>)', lambda m: m.group(1) + barre + toc, page, count=1)
    debut, fin = page.rsplit('</body>', 1)
    (ROOT / 'web' / sortie).write_text(debut + JS + '</body>' + fin, encoding='utf-8')
    print(sortie, len(titres), 'titres', round((ROOT / 'web' / sortie).stat().st_size / 1e6, 1), 'Mo')

# Presentation page: the slides fill the space left under the navigation bar
plein = '<button id="plein" type="button" hidden>Plein écran</button>'
(ROOT / 'index.html').write_text(f'''<!DOCTYPE html>
<html lang="fr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Présentation | Tendances du streaming musical</title><link rel="icon" href="/favicon.svg" type="image/svg+xml">{CSS}
<style>html, body {{ margin: 0; height: 100%; overflow: hidden; }} iframe {{ position: fixed; top: var(--bar); left: 0; border: 0; width: 100%; height: calc(100% - var(--bar)); }}</style></head>
<body>{menu('index.html', plein)}<iframe id="slides" src="presentation/support_soutenance.html" title="Présentation" allowfullscreen></iframe>
<script>
const slides = document.getElementById('slides'), plein = document.getElementById('plein');
slides.onload = () => slides.contentWindow.focus();
plein.hidden = !document.fullscreenEnabled;
plein.onclick = () => slides.requestFullscreen().then(() => slides.contentWindow.focus());
</script></body></html>''', encoding='utf-8')
