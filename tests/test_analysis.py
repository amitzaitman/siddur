"""Check the layers that show the structure of the text, and that they add no text."""
from playwright.sync_api import sync_playwright
from pathlib import Path
import os, re, shutil, sys

root = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root))
import build

plain = lambda html: re.sub(r'<[^>]+>','',html)
analysed = [s for s in build.load_sections() if s.get('leadWords')]
assert len(analysed) == 40
for section in analysed:
    # The analysis only adds classes and spans: the words stay exactly as written.
    assert ''.join(map(plain,map(build.render,build.analyse(section)))) == ''.join(map(plain,map(build.render,section['blocks']))), section['id']
    parts = [b['part'] for b in section['blocks'] if 'part' in b]
    assert not parts or 'seal' in parts, section['id']

line = lambda text, **extra: {'type':'line','text':text,**extra}
for bad in ({'blocks':[line('א',part='other')]}, {'blocks':[line('א',parallel='next')]},
            {'blocks':[line('א',parallel='first'),line('ב')]},
            {'blocks':[line('א')],'leadWords':[{'root':'ב','forms':['ב']}]},
            {'blocks':[{'type':'note','text':'א','part':'seal'}]}):
    try:
        build.analyse(bad)
    except ValueError:
        continue
    raise AssertionError(bad)

LAYERS = ('structure','parallels','leads')
STYLE = """()=>{const css=(s,p,e)=>getComputedStyle(document.querySelector(s),e)[p];return {
 seal:css('main .deep .part-seal','color'),reason:css('main .deep .part-reason','color'),plain:css('main .deep .l:not([class*=part])','color'),
 bracket:css('main .par-first','content',':after'),lead:css('main .deep .lead1','backgroundColor')}}"""
with sync_playwright() as api:
    browser = api.chromium.launch(executable_path=os.getenv('CHROME') or shutil.which('chromium'))
    for width in (320,390,1280):
        page = browser.new_page(viewport={'width':width,'height':844},offline=True)
        page.set_default_timeout(3000)
        errors = []
        page.on('pageerror',lambda e:errors.append(str(e)))
        page.goto((root/'Shacharit.html').as_uri())
        text = page.evaluate("document.querySelector('main').textContent")
        off = page.evaluate(STYLE)
        assert off['bracket'] == 'none' and off['reason'] == off['plain'], off
        page.click('.displayBtn')
        for name in LAYERS:
            assert page.get_attribute(f'[data-layer={name}]','aria-pressed') == 'false'
            page.click(f'[data-layer={name}]')
        on = page.evaluate(STYLE)
        assert on['bracket'] != 'none' and on['reason'] != on['plain'] and on['lead'] != off['lead'], on
        assert page.evaluate("document.querySelector('main').textContent") == text
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        assert page.evaluate("[...document.querySelectorAll('.toggles button')].every(b=>b.scrollWidth<=b.clientWidth)"), width
        # Without the deep layout only the leading words can be shown.
        page.click('#depth')
        assert page.is_disabled('[data-layer=structure]') and page.is_disabled('[data-layer=parallels]')
        assert page.is_enabled('[data-layer=leads]') and page.evaluate(STYLE)['bracket'] == 'none'
        page.click('#depth')
        page.reload()
        assert page.evaluate(STYLE) == on
        assert not errors, errors
        print(width,'analysis OK')
        page.close()
    browser.close()
