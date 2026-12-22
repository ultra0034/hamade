"""Write the public pages as static HTML for a look-only preview on GitHub Pages.

python3 tools/export.py [--base /hamade]   ->   preview/, plus a root index.html that opens it
Pictures and styles are not copied: pages use the repository's own static/ folder.
"""
import argparse
import html
import os
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from urllib.parse import unquote
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / 'preview'
ORIGIN = 'https://preview.invalid'
SAVE = "<script>document.addEventListener('click',e=>{const a=e.target.closest('a.lang');if(a)try{localStorage.site=a.lang}catch(e){}})</script>"
DETECT = """<!doctype html><meta charset="utf-8"><meta name="robots" content="noindex"><title>HAMADE</title><script>
let s='';try{s=localStorage.site||''}catch(e){}
location.replace('%s/'+((s||navigator.language||'').toLowerCase().startsWith('ja')?'':'en/'));
</script><a href="%s/">日本語</a> <a href="%s/en/">English</a>
"""


def convert(page, base):
    home = base + '/preview'

    def link(m):
        attr, url = m[1], html.unescape(m[2])
        if url.startswith('/lang/'):
            url = unquote(url.split('next=', 1)[1])
        return '%s="%s"' % (attr, html.escape(base + url if url.startswith('/static/') else home + url))
    page = re.sub(r'\b(href|src|poster|data-src|data|action)="(/[^"]*)"', link, page)
    # test copy: keep it out of search, and do not pretend to accept messages
    page = re.sub(r'<link rel="(?:canonical|alternate)"[^>]*>|<meta property="og:(?:url|image)"[^>]*>|<script type="application/ld\+json">.*?</script>', '', page, flags=re.S)
    page = page.replace('<head>', '<head><meta name="robots" content="noindex">', 1)
    lang = re.search(r'<html lang="(\w+)"', page)[1]
    page = re.sub(r'(<form class="contact"[^>]*>)(.*?)</form>', lambda m: '<p><b>%s</b></p><form class="contact"><fieldset disabled style="border:0;padding:0;margin:0;min-width:0">%s</fieldset></form>' % (
        'プレビュー版のため、送信はできません。' if lang == 'ja' else 'This is a preview, so messages can’t be sent.', m[2]), page, flags=re.S)
    return page.replace('</body>', SAVE + '</body>')


def main():
    a = argparse.ArgumentParser()
    a.add_argument('--base', default='/hamade', help='path the repository is served under')
    base = a.parse_args().base.rstrip('/')
    with socket.socket() as s:
        s.bind(('127.0.0.1', 0))
        port = s.getsockname()[1]
    with tempfile.TemporaryDirectory() as tmp:
        srv = subprocess.Popen([sys.executable, str(ROOT / 'server.py'), '--port', str(port)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                               env={**os.environ, 'HAMADE_DATA': tmp, 'HAMADE_ORIGIN': ORIGIN, 'HAMADE_ADMIN_PASSWORD': 'export-only-unused'})
        try:
            def get(path):
                with urlopen(Request('http://127.0.0.1:%d%s' % (port, path)), timeout=20) as r:
                    return r.read().decode()
            for _ in range(100):
                try:
                    urls = [html.unescape(u) for u in re.findall('<loc>%s([^<]+)' % ORIGIN, get('/sitemap.xml'))]
                    break
                except OSError:
                    time.sleep(.1)
            shutil.rmtree(OUT, ignore_errors=True)
            for u in urls:
                f = OUT / unquote(u).strip('/') / 'index.html'
                f.parent.mkdir(parents=True, exist_ok=True)
                f.write_text(convert(get(u), base), 'utf-8')
        finally:
            srv.terminate()
            srv.wait()
    home = base + '/preview'
    (ROOT / 'index.html').write_text(DETECT % (home, home, home), 'utf-8')
    (ROOT / '.nojekyll').touch()
    print(len(urls), 'pages ->', OUT)


if __name__ == '__main__':
    main()
