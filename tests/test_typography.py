"""Line spacing and the choice of typeface."""
from pathlib import Path
import os
import shutil
from playwright.sync_api import sync_playwright

reader = Path(__file__).resolve().parents[1] / 'Shacharit.html'
# The tallest pointed line of the page, as a share of the letter size, against the line height.
ROOM = """() => {
    const c = document.createElement('canvas').getContext('2d');
    const lines = [...document.querySelectorAll('main .l')].filter(e => e.offsetHeight);
    const s = getComputedStyle(lines[0]);
    c.font = s.fontWeight + ' 100px ' + s.fontFamily;
    let up = 0, down = 0;
    for (const e of lines) {
        const m = c.measureText(e.textContent);
        up = Math.max(up, m.actualBoundingBoxAscent); down = Math.max(down, m.actualBoundingBoxDescent)
    }
    return {ink: (up + down) / 100, line: parseFloat(s.lineHeight) / parseFloat(s.fontSize)}
}"""
FACES = {'hadasim': 'Hadasim', 'keter': 'Keter', 'david': 'TaameyDavid', 'frank': 'TaameyFrank', 'noto': 'prayer', 'shofar': 'Shofar'}
# Every point used in the prayers must leave ink. Compare a letter with and without it.
MARKS = """() => {
    const c = document.createElement('canvas').getContext('2d', {willReadFrequently: true});
    c.canvas.width = c.canvas.height = 160;
    const s = getComputedStyle(document.querySelector('main .l'));
    const draw = text => {
        c.clearRect(0, 0, 160, 160); c.font = s.fontWeight + ' 60px ' + s.fontFamily;
        c.fillText(text, 110, 100); return c.getImageData(0, 0, 160, 160).data.join()
    };
    const used = new Set(document.querySelector('main').textContent.match(/[\u0591-\u05bd\u05bf\u05c1\u05c2\u05c4\u05c5\u05c7]/g));
    return [...used].filter(m => {
        const letter = /[\u05c1\u05c2]/.test(m) ? 'ש' : /[\u05b9\u05ba]/.test(m) ? 'ו' : 'ר';
        return draw(letter) === draw(letter + m)
    }).map(m => m.codePointAt(0).toString(16))
}"""
with sync_playwright() as api:
    browser = api.chromium.launch(executable_path=os.getenv('CHROME') or shutil.which('chromium'))
    for width in (320, 390, 1280):
        page = browser.new_page(viewport={'width': width, 'height': 844}, offline=True)
        page.set_default_timeout(4000)
        errors = []
        page.on('pageerror', lambda e: errors.append(str(e)))
        page.route('https://reader.test/', lambda route: route.fulfill(path=reader))
        page.goto('https://reader.test/')
        ready = "document.fonts.ready.then(()=>document.fonts.check('24px Hadasim','אָ'))"
        assert page.evaluate(ready)
        top = "document.getElementById('s5_18').getBoundingClientRect().top"
        page.evaluate("document.getElementById('s5_18').scrollIntoView()")
        y = page.evaluate(top)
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
            for skin in ('dawn', 'olive', 'night', 'original'):
                page.evaluate('s=>changeLook(s)', skin)
                assert page.evaluate("getComputedStyle(document.querySelector('main')).getPropertyValue('--face')").strip() == FACES[face]
                room = page.evaluate(ROOM)
                assert room['line'] >= room['ink'], (face, skin, room)
                assert page.evaluate(MARKS) == [], (face, skin)
                assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
                page.click('.displayBtn')
                assert page.locator('#options').evaluate('e=>e.scrollWidth<=e.clientWidth')
        page.reload()
        assert page.evaluate("document.body.dataset.face") == 'shofar'
        assert page.evaluate("document.body.style.getPropertyValue('--leading')") == '0.9'
        assert not errors, errors
        print(width, 'typography OK', page.evaluate(ROOM))
        page.close()
    browser.close()
