"""Check the layers that show the structure of the text, and that they add no text."""
from playwright.sync_api import sync_playwright
from common import launch, open_reader, reader
from pathlib import Path
import sys

root = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root))
import build

plain = build.plain
sections = build.load_sections()
assert len({s['id'] for s in sections}) == len(sections)
analysed = [s for s in sections if any(b['type']=='line' for b in s['blocks'])]
# The repetition of the Amidah is built from the silent one. The daily psalm chooser is a menu. Each of its six psalms has its own analysis.
assert {s['id'] for s in sections if s not in analysed} == {'s15_0','repeat','m_repeat'}
assert {s['id'] for s in analysed if not s.get('leadWords')} == {'s8_0','m_s8_0','a_s8_0'}
readings = [b for s in sections for b in s['blocks'] if b['type']=='reading']
assert len(readings)==56 and all(b.get('leadWords') for b in readings)
for section in analysed:
    # The analysis only adds classes and spans: the words stay exactly as written.
    assert ''.join(map(plain,map(build.render,build.analyse(section)))) == ''.join(map(plain,map(build.render,section['blocks']))), section['id']
    parts = [b['part'] for b in section['blocks'] if 'part' in b]
    assert parts or section.get('leadWords') or any('parallel' in b for b in section['blocks']), section['id']
    if any(b.get('role')=='closing' for b in section['blocks']):
        assert 'seal' in parts, section['id']
    if 's8_' not in section['id']:
        assert any(b['type']=='aside' for b in section['blocks']), section['id']
    # Moving a line break must preserve even the vowels, cantillation and maqaf.
    mode = None
    lines = {}
    for i,b in enumerate(section['blocks']):
        if b['type']=='layout':
            mode = b['mode']
            lines[mode] = []
        elif mode and b['type']=='line':
            lines[mode].extend(plain(b['text']).split())
        elif mode and '</div>' in b.get('html',''):
            if mode=='old':
                assert lines['deep']==lines['old'], (section['id'],i)
                lines.clear()
            mode = None
        if mode=='old':
            assert 'parallel' not in b and 'part' not in b, section['id']

line = lambda text, **extra: {'type':'line','text':text,**extra}
# A reader can swap passages without borrowing motifs from the surrounding blessings.
template = {'type':'reading','id':'reading1','leadWords':[{'root':'ב','forms':['ב']}]}
end = {'type':'readingEnd'}
section = {'leadWords':[{'root':'א','forms':['א']}],
           'blocks':[line('א ב'),template,line('א ב'),end,line('א ב')]}
before,_,during,_,after = build.analyse(section)
assert before['text']==after['text']=='<span class="lead lead1">א</span> ב'
assert during['text']=='א <span class="lead lead1">ב</span>'
for bad in ({'blocks':[template,line('א'),end,line('ב')]},
            {'blocks':[line('א',part='other')]}, {'blocks':[line('א',parallel='next')]},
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
    browser = launch(api)
    for width in (320,390,1280):
        page, errors = open_reader(browser,width,3000,reader.as_uri()+'#shacharit')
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
        # Reach the new layers on both sides of the Amidah and inside a selected reading.
        assert page.evaluate('''()=>{
            const first=document.querySelector('#s0_1 ~ .deep');
            const hymn=document.querySelector('.litany');
            const reading=document.querySelector('#reading106').content;
            return first.querySelector('.part-seal') && first.querySelector('.par-next') &&
              first.querySelector('.lead2') && hymn.querySelectorAll('.par-first').length>=5 &&
              document.querySelectorAll('.confession strong').length===48 &&
              !!reading.querySelector('.par-next') && !!reading.querySelector('.lead1')
        }''')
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
