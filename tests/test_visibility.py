"""Hide prayers from the text itself, undo, and check where the settings live."""
from pathlib import Path
import os
import shutil
from playwright.sync_api import sync_playwright

reader = Path(__file__).resolve().parents[1] / 'Shacharit.html'
with sync_playwright() as api:
    browser = api.chromium.launch(executable_path=os.getenv('CHROME') or shutil.which('chromium'))
    for width in (320, 390, 1280):
        page = browser.new_page(viewport={'width': width, 'height': 844}, offline=True)
        page.set_default_timeout(4000)
        errors = []
        page.on('pageerror', lambda e: errors.append(str(e)))
        page.route('https://reader.test/', lambda route: route.fulfill(path=reader))
        page.goto('https://reader.test/')
        # The text is shown when its fonts are ready and is then laid out in steps. test_loading.py covers that time.
        page.wait_for_function("!document.documentElement.classList.contains('loading')&&!waiting.length")
        top = "id=>document.getElementById(id).getBoundingClientRect().top"
        heading, following = page.locator('#s5_14'), page.locator('#s5_16')
        notice = page.locator('.hideNotice')
        saved = "JSON.parse(localStorage.getItem('siddur-hidden-v1')||'[]')"

        # Secondary headings stay navigable without interrupting the prayer.
        assert page.evaluate("""()=>[...document.querySelectorAll('header section a')]
            .every(a=>!document.querySelector(a.hash).matches('.subheading'))""")
        detail = page.locator('#s7_22')
        assert detail.evaluate('e=>e.offsetHeight') == 1
        assert page.locator('#s8_39').evaluate('e=>e.offsetHeight') == 1
        detail.evaluate('e=>e.scrollIntoView()')
        assert 90 <= page.evaluate(top, 's7_22') <= 131
        detail.locator('button').focus()
        assert detail.evaluate('e=>e.offsetHeight') > 1
        page.click('.displayBtn')
        page.click('[data-layer=structure]')
        assert detail.evaluate('e=>e.offsetHeight') > 1
        page.click('[data-layer=structure]')
        page.click('#options nav button')
        assert detail.evaluate('e=>e.offsetHeight') == 1

        # Every prayer in the order can be hidden from its own heading.
        assert page.evaluate("""()=>[...document.querySelectorAll('#order .prayerRow a')]
            .every(a=>document.querySelector(a.hash).querySelector('.hideHere').textContent===a.textContent
                ||document.querySelector(a.hash).querySelector('.hideHere').textContent.trim())""")

        page.evaluate("document.getElementById('s5_14').scrollIntoView()")
        y = page.evaluate(top, 's5_14')
        heading.locator('button').click()
        assert not heading.is_visible() and following.is_visible() and notice.is_visible()
        assert 'מזמור לתודה' in notice.inner_text()
        assert notice.evaluate("e=>e.getBoundingClientRect().bottom<=innerHeight&&e.scrollWidth<=e.clientWidth")
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        assert page.evaluate(saved) == ['s5_14']
        notice.get_by_role('button', name='ביטול').click()
        assert heading.is_visible() and not notice.is_visible()
        assert abs(page.evaluate(top, 's5_14') - y) < 2
        assert page.evaluate(saved) == []

        # Undoing a whole section keeps what was hidden before.
        page.evaluate("""document.querySelector('#order a[href="#s5_20"]').nextElementSibling.click()""")
        heading.locator('button').click()
        notice.get_by_role('button', name='הסתרת כל המדור').click()
        assert not following.is_visible() and page.locator('#s7_6').is_visible()
        notice.get_by_role('button', name='ביטול').click()
        assert following.is_visible() and page.evaluate(saved) == ['s5_20']

        # The choice survives a reload, and the display menu restores everything.
        heading.locator('button').press('Enter')
        page.reload()
        assert not heading.is_visible() and not notice.is_visible()
        page.click('.displayBtn')
        options = page.locator('#options')
        assert options.locator('#fontFile').count() and options.locator('.looks').count()
        assert not page.locator('#order .looks, #order #fontFile').count()
        assert options.evaluate('e=>e.scrollWidth<=e.clientWidth')
        assert 'הוסתרו 2' in options.inner_text()
        # The groups follow one another without overlapping.
        assert options.evaluate('''e=>{
            const r=[...e.querySelectorAll('.reader,.reader+.groupLabel,.looks')].map(x=>x.getBoundingClientRect());
            return r.length===5&&r.every((x,i)=>!i||x.top>=r[i-1].bottom-1)
        }''')
        assert options.evaluate('''e=>[...e.querySelectorAll('.reader')].every(x=>
            [...x.querySelectorAll('button,summary')].filter(b=>b.offsetHeight).every(b=>{
                const a=x.getBoundingClientRect(),c=b.getBoundingClientRect();
                return c.top>=a.top&&c.bottom<=a.bottom&&c.left>=a.left-1&&c.right<=a.right+1}))''')
        widths = options.evaluate("e=>[...e.querySelectorAll('[data-layer],#depth')].map(b=>b.offsetWidth)")
        assert max(widths) - min(widths) < 2, widths
        options.get_by_role('button', name='ביטול כל ההסתרות').click()
        page.click('#options nav button')
        assert heading.is_visible() and page.locator('#s5_20').is_visible()
        assert not errors, errors
        print(width, 'visibility OK')
        page.close()
    browser.close()
