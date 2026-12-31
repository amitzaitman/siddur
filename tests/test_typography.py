"""Line spacing and the choice of typeface."""
from pathlib import Path
import os
import shutil
from playwright.sync_api import sync_playwright

reader = Path(__file__).resolve().parents[1] / 'Shacharit.html'
# The tallest pointed line of the page, as a share of the letter size, against the line height.
ROOM = """() => {
    const c = document.createElement('canvas').getContext('2d');
    const lines = [...document.querySelectorAll('main .l:not(.taam)')].filter(e => !e.closest('#weekly')).filter(e => e.offsetHeight);
    const s = getComputedStyle(lines[0]);
    c.font = s.fontWeight + ' 100px ' + s.fontFamily;
    let up = 0, down = 0;
    for (const e of lines) {
        const m = c.measureText(e.textContent);
        up = Math.max(up, m.actualBoundingBoxAscent); down = Math.max(down, m.actualBoundingBoxDescent)
    }
    return {ink: (up + down) / 100, line: parseFloat(s.lineHeight) / parseFloat(s.fontSize)}
}"""
# The peaks: their size against the prayer, and room for their points and accents.
PEAKS = """() => {
    const c = document.createElement('canvas').getContext('2d');
    const base = parseFloat(getComputedStyle(document.querySelector('main')).fontSize);
    return [...document.querySelectorAll('main .peak')].filter(e => e.offsetHeight).map(e => {
        const s = getComputedStyle(e);
        c.font = s.fontWeight + ' 100px ' + s.fontFamily;
        const m = c.measureText(e.textContent);
        return {ratio: parseFloat(s.fontSize) / base, line: parseFloat(s.lineHeight) / parseFloat(s.fontSize),
                ink: (m.actualBoundingBoxAscent + m.actualBoundingBoxDescent) / 100}
    })
}"""
FACES = {'shofar': 'Shofar', 'david': 'TaameyDavid', 'hadasim': 'Hadasim', 'frank': 'TaameyFrank'}
# Every point used in the prayers must leave ink. Compare a letter with and without it.
MARKS = """() => {
    const c = document.createElement('canvas').getContext('2d', {willReadFrequently: true});
    c.canvas.width = c.canvas.height = 160;
    const s = getComputedStyle(document.querySelector('main .l:not(.taam)'));
    const draw = text => {
        c.clearRect(0, 0, 160, 160); c.font = s.fontWeight + ' 60px ' + s.fontFamily;
        c.fillText(text, 110, 100); return c.getImageData(0, 0, 160, 160).data.join()
    };
    const text = [...document.querySelectorAll('main .l:not(.taam)')].filter(e => !e.closest('#weekly')).map(e => e.textContent).join('');
    const used = new Set(text.match(/[\u0591-\u05bd\u05bf\u05c1\u05c2\u05c4\u05c5\u05c7]/g));
    return [...used].filter(m => {
        const letter = /[\u05c1\u05c2]/.test(m) ? 'ש' : /[\u05b9\u05ba]/.test(m) ? 'ו' : 'ר';
        return draw(letter) === draw(letter + m)
    }).map(m => m.codePointAt(0).toString(16))
}"""
# The same two checks for the Torah passages with cantillation, which have their own face and spacing.
# Load every Torah reading, as a choice in the menu does, and mark its lines for the checks.
READINGS = """() => {
    const box = document.getElementById('weekly');
    for (const t of document.querySelectorAll('template[id^=reading]')) box.append(t.content.cloneNode(true));
    return box.querySelectorAll('.l').length
}"""
CANTILLATED = ('main .l:not(.taam)', ':is(main .l.taam,#weekly .l)')
def cantillated(script):
    return script.replace(*CANTILLATED).replace(".filter(e => !e.closest('#weekly'))", '').replace('.filter(e => e.offsetHeight)', '')
with sync_playwright() as api:
    browser = api.chromium.launch(executable_path=os.getenv('CHROME') or shutil.which('chromium'))
    for width in (320, 390, 1280):
        page = browser.new_page(viewport={'width': width, 'height': 844}, offline=True)
        page.set_default_timeout(4000)
        errors = []
        page.on('pageerror', lambda e: errors.append(str(e)))
        page.route('https://reader.test/', lambda route: route.fulfill(path=reader))
        page.goto('https://reader.test/')
        ready = "document.fonts.ready.then(()=>document.fonts.check('24px Shofar','אָ'))"
        assert page.evaluate(ready)
        # The text is shown when its fonts are ready and is then laid out in steps. test_loading.py covers that time.
        page.wait_for_function("!document.documentElement.classList.contains('loading')&&!waiting.length")
        top = "document.getElementById('s5_18').getBoundingClientRect().top"
        page.evaluate("document.getElementById('s5_18').scrollIntoView()")
        y = page.evaluate(top)
        assert page.locator('button[data-face]').evaluate_all('e=>e.map(b=>b.dataset.face)') == list(FACES)
        assert page.evaluate('document.body.dataset.face') == 'shofar'
        page.click('.displayBtn')
        less, more = page.locator('#leading button').all()
        assert page.locator('#leading output').inner_text() == '100%'
        before = page.evaluate(ROOM)['line']
        more.click()
        more.click()
        assert abs(page.evaluate(ROOM)['line'] / before - 1.2) < .01
        assert abs(page.evaluate(top) - y) < 3
        while less.is_enabled():
            less.click()
        assert page.locator('#leading output').inner_text() == '90%'
        # At the tightest setting the points clear the line above in every face.
        for face in FACES:
            page.click(f'button[data-face={face}]')
            for skin in ('light', 'night'):
                page.evaluate('s=>changeLook(s)', skin)
                assert page.evaluate("getComputedStyle(document.querySelector('main')).getPropertyValue('--face')").strip() == FACES[face]
                room = page.evaluate(ROOM)
                assert room['line'] >= room['ink'], (face, skin, room)
                assert page.evaluate(MARKS) == [], (face, skin)
                assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
                page.click('.displayBtn')
                assert page.locator('#options').evaluate('e=>e.scrollWidth<=e.clientWidth')
        # The Torah passages: every accent is drawn and clears the line above, also where the face has none.
        assert page.evaluate(READINGS) > 3000
        for face in FACES:
            page.evaluate('f=>{document.body.dataset.face=f}', face)
            page.evaluate("Promise.all([...document.fonts].map(f=>f.load().catch(()=>0))).then(()=>1)")
            room = page.evaluate(cantillated(ROOM))
            assert room['line'] >= room['ink'], ('cantillation', face, room)
            assert page.evaluate(cantillated(MARKS)) == [], ('cantillation', face)
            peaks = page.evaluate(PEAKS)
            assert len(peaks) >= 7, peaks
            assert all(1.3 < p['ratio'] < 1.5 and p['line'] >= p['ink'] for p in peaks), (face, peaks)
            assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        # A recurring word has no color of its own. The Name, a request and a seal do.
        color = "q=>{const e=document.querySelector(q);return getComputedStyle(e).color===getComputedStyle(e.closest('.l')).color}"
        assert page.evaluate(color, 'main .l:not(.seal-end) em')
        assert not page.evaluate(color, 'main .l .name')
        assert not page.evaluate(color, 'main .l .request')
        page.reload()
        assert page.evaluate("document.body.dataset.face") == 'frank'
        # A typeface that is no longer offered gives way to the default.
        for old in ('keter', 'noto'):
            page.evaluate("f=>localStorage.setItem('siddur-face-v1',f)", old)
            page.reload()
            assert page.evaluate("document.body.dataset.face") == 'shofar'
        assert page.evaluate("document.body.style.getPropertyValue('--leading')") == '0.9'
        assert not errors, errors
        print(width, 'typography OK', page.evaluate(ROOM))
        page.close()
    browser.close()
