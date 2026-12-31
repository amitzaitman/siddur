"""Hide prayers from the text itself, undo, and check where the settings live."""
from pathlib import Path
import os
import shutil
from playwright.sync_api import sync_playwright

# Contrast of a faint heading, with its opacity, against the page.
CONTRAST = """()=>{
    const c=document.createElement('canvas').getContext('2d',{willReadFrequently:true}),h=getComputedStyle(document.getElementById('s8_39'));
    const paint=(color,alpha)=>{c.globalAlpha=alpha;c.fillStyle=color;c.fillRect(0,0,1,1);
        const [r,g,b]=[...c.getImageData(0,0,1,1).data].map(v=>(v/=255)<=.04045?v/12.92:((v+.055)/1.055)**2.4);
        return .2126*r+.7152*g+.0722*b};
    const page=paint(getComputedStyle(document.querySelector('main')).backgroundColor,1),ink=paint(h.color,Number(h.opacity));
    return (Math.max(page,ink)+.05)/(Math.min(page,ink)+.05)
}"""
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
        notice, menu = page.locator('.notice'), page.locator('.headingMenu')
        hide = menu.get_by_role('button', name='הסתרת התפילה')
        saved = "JSON.parse(localStorage.getItem('siddur-hidden-v1')||'[]')"

        # Every heading is shown, and its look follows its role.
        assert page.evaluate("""()=>[...document.querySelectorAll('main>[data-tier]')]
            .every(h=>h.matches('.omitted')||h.offsetHeight>10)""")
        assert page.evaluate("""()=>[...document.querySelectorAll('header section a')]
            .every(a=>a.hash==='#todayBox'||document.querySelector(a.hash).dataset.tier!=='part')""")
        for skin in ('light', 'night'):
            page.evaluate('s=>changeLook(s)', skin)
            sizes = page.evaluate("""()=>['s8_0','s0_1','s8_39'].map(id=>parseFloat(getComputedStyle(document.getElementById(id)).fontSize))""")
            assert sizes[0] > sizes[1] > sizes[2] >= 13, (skin, sizes)
            # The faint headings keep a readable contrast against the page.
            assert page.evaluate(CONTRAST) >= 4.5, (skin, page.evaluate(CONTRAST))
        # Two designs are offered, and a choice from an earlier version gives way to the light one.
        assert page.locator('.looks button').evaluate_all('e=>e.map(b=>b.dataset.skin)') == ['light', 'night']
        for old in ('dawn', 'olive', 'original'):
            page.evaluate("k=>localStorage.setItem('siddur-layout',k)", old)
            page.reload()
            assert page.locator('body').get_attribute('data-skin') == 'light'
        page.wait_for_function("!document.documentElement.classList.contains('loading')&&!waiting.length")
        detail = page.locator('#s7_22')
        detail.evaluate('e=>e.scrollIntoView()')
        assert 90 <= page.evaluate(top, 's7_22') <= 131

        # Every prayer in the order has a menu on its own heading.
        assert page.evaluate("""()=>[...document.querySelectorAll('#order .prayerRow a')]
            .every(a=>document.querySelector(a.hash).querySelector('.headingButton').textContent.trim())""")

        # A stray touch on a heading only opens the menu, next to it and inside the screen.
        for id in ('s5_14', 's8_39', 's8_115', 'kohanim', 's8_0'):
            page.evaluate("id=>document.getElementById(id).scrollIntoView({block:id==='s8_115'?'end':'start'})", id)
            y = page.evaluate(top, id)
            button = page.locator('#' + id + ' button')
            button.click()
            assert menu.is_visible() and button.get_attribute('aria-expanded') == 'true'
            assert page.evaluate(saved) == [] and abs(page.evaluate(top, id) - y) < 1
            assert menu.evaluate("""e=>{const r=e.getBoundingClientRect();
                return r.left>=0&&r.right<=innerWidth&&r.top>=0&&r.bottom<=innerHeight}"""), id
            button.click()
            assert not menu.is_visible() and button.get_attribute('aria-expanded') == 'false'
        button.press('Enter')
        page.keyboard.press('Escape')
        assert not menu.is_visible() and button.evaluate('e=>e===document.activeElement')
        button.click()
        page.mouse.click(width / 2, 600)
        assert not menu.is_visible()

        # The bookmark is saved at the heading, moved with an undo, and removed.
        mark = "JSON.parse(localStorage.getItem('siddur-bookmark-v1'))?.id"
        for id, action, result in (('s8_39', 'שמירת סימנייה כאן', 's8_39'), ('s0_1', 'העברת הסימנייה לכאן', 's0_1')):
            page.evaluate("id=>document.getElementById(id).scrollIntoView()", id)
            page.click('#' + id + ' button')
            menu.get_by_role('button', name=action).click()
            assert page.evaluate(mark) == result and 'הסימנייה נשמרה' in notice.inner_text()
        notice.get_by_role('button', name='ביטול').click()
        assert page.evaluate(mark) == 's8_39'
        page.click('header button[aria-controls=order]')
        page.click('.resume')
        assert abs(page.evaluate(top, 's8_39') - 102) < 3
        page.click('#s8_39 button')
        menu.get_by_role('button', name='מחיקת הסימנייה מכאן').click()
        assert page.evaluate(mark) is None
        # Opening another heading replaces the notice.
        page.click('#s8_39 button')
        assert not notice.is_visible()
        page.keyboard.press('Escape')

        page.evaluate("document.getElementById('s5_14').scrollIntoView()")
        y = page.evaluate(top, 's5_14')
        heading.locator('button').click()
        hide.click()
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
        hide.click()
        notice.get_by_role('button', name='הסתרת כל המדור').click()
        assert not following.is_visible() and page.locator('#s7_6').is_visible()
        notice.get_by_role('button', name='ביטול').click()
        assert following.is_visible() and page.evaluate(saved) == ['s5_20']

        # The choice survives a reload, and the display menu restores everything.
        heading.locator('button').press('Enter')
        page.keyboard.press('Enter')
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
