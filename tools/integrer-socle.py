#!/usr/bin/env python3
"""Recopie le socle (app/socle/*) DANS app/index.html (entre les repères SOCLE), puis
copie app/index.html en Gabarit.html et régénère version.json.
Gabarit reste ainsi un seul fichier HTML qui s'ouvre d'un double-clic.
Usage : python3 tools/integrer-socle.py"""
import pathlib, re, subprocess, sys
R = pathlib.Path(__file__).resolve().parent.parent
A = R / 'app'
idx = A / 'index.html'
s = idx.read_text(encoding='utf-8')
css = (A / 'socle' / 'socle.css').read_text(encoding='utf-8')
js = (A / 'socle' / 'socle.js').read_text(encoding='utf-8') + '\n' + (A / 'socle' / 'hote-gabarit.js').read_text(encoding='utf-8')
js = js.replace('</script', '<\\/script')
bloc_css = '<!-- SOCLE:CSS -->\n<style>\n' + css + '\n</style>\n<!-- /SOCLE:CSS -->'
bloc_js = '<!-- SOCLE:JS -->\n<script>\n' + js + '\n</script>\n<!-- /SOCLE:JS -->'
if '<!-- SOCLE:CSS -->' in s:
    s = re.sub(r'<!-- SOCLE:CSS -->.*?<!-- /SOCLE:CSS -->', lambda m: bloc_css, s, flags=re.S)
    s = re.sub(r'<!-- SOCLE:JS -->.*?<!-- /SOCLE:JS -->', lambda m: bloc_js, s, flags=re.S)
else:
    s = s.replace('</head>', bloc_css + '\n</head>', 1)
    i = s.rindex('</body>'); s = s[:i] + bloc_js + '\n' + s[i:]
idx.write_text(s, encoding='utf-8')
(R / 'Gabarit.html').write_text(s, encoding='utf-8')
subprocess.run([sys.executable, str(R / 'gabarit.py'), '--manifest'], check=True, cwd=R)
print('Socle intégré dans app/index.html et Gabarit.html')
