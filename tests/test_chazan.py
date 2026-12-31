"""Exercise the leader's mode: marks, the repetition, and what each mode leaves out."""
from pathlib import Path
import os
import shutil
from playwright.sync_api import sync_playwright

reader = Path(__file__).resolve().parents[1] / 'Shacharit.html'
# Letters of the lines that are shown under a heading, up to the next heading.
WORDS = """id=>{let e=document.getElementById(id),t='';
    if(!e.offsetHeight)return null;
    while((e=e.nextElementSibling)&&!e.dataset.tier)
        for(const n of [e,...e.querySelectorAll('.l,h3,small')])
            if(n.matches('.l,h3,small')&&n.offsetHeight)t+=n.innerText.replace(/[^א-ת]/g,'');
    return t}"""
PRAYERS = 's8_1 s8_7 s8_33 s8_39 s8_41 s8_43 s8_45 s8_53 s8_61 s8_63 s8_69 s8_71 s8_73 s8_75 s8_81 s8_115'.split()

with sync_playwright() as api:
    browser = api.chromium.launch(executable_path=os.getenv('CHROME') or shutil.which('chromium'))
    for width in (320, 390, 1280):
        page = browser.new_page(viewport={'width': width, 'height': 844}, offline=True)
        page.set_default_timeout(5000)
        errors = []
        page.on('pageerror', lambda e: errors.append(str(e)))
        page.route('https://reader.test/', lambda route: route.fulfill(path=reader))

        def ready():
            page.wait_for_function("!document.documentElement.classList.contains('loading')")
            page.evaluate('settle()')

        def day(value):
            page.evaluate("""v=>{const d=document.querySelector('#morningDate');d.value=v;
                d.dispatchEvent(new Event('change'));settle()}""", value)

        def words(id):
            return page.evaluate(WORDS, id)

        def go(id):
            page.evaluate("id=>{settle();document.getElementById(id).scrollIntoView()}", id)

        top = "id=>document.getElementById(id).getBoundingClientRect().top"
        page.goto('https://reader.test/')
        ready()
        day('2026-12-28')  # An ordinary Monday.
        button = page.locator('#chazan')
        tint = "getComputedStyle(document.querySelector('#s6_5~.deep .aloud')).backgroundColor"

        # The ordinary mode keeps the responses and leaves out what only the leader says.
        assert button.get_attribute('aria-pressed') == 'false'
        assert page.evaluate(tint) == 'rgba(0, 0, 0, 0)'
        for id in ('s6_5', 's11_26', 's13_17'):
            assert 'יהאשמהרבא' in words(id) and 'יתגדל' not in words(id), id
        assert words('repeat') is None and 'נקדישך' in words('s8_20')
        assert 'אדירבמרום' in words('kohanim') and 'יברכך' not in words('kohanim')
        assert 'ותגלה' not in words('s12_0') and 'לכונןאתביתחיינו' not in words('s12_17')
        assert 'אחינוכלביתישראל' in words('s12_17')
        # The Kaddish of mourners is not the leader's.
        for id in ('s4_3', 's18_12', 's19_5'):
            assert 'יתגדל' in words(id), id
        assert not page.locator('header a[href="#repeat"]').is_visible()

        # The controls fit in one row without covering one another.
        assert page.evaluate("""()=>{const r=[...document.querySelectorAll('header nav>button')].map(b=>b.getBoundingClientRect());
            return r.length===4&&r.every((x,i)=>x.left>=0&&x.right<=innerWidth&&(!i||x.right<=r[i-1].left+1))}""")

        # Turning the mode on keeps the line in place.
        go('s7_6')
        y = page.evaluate(top, 's7_6')
        button.click()
        assert button.get_attribute('aria-pressed') == 'true'
        assert abs(page.evaluate(top, 's7_6') - y) < 2
        assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
        assert page.evaluate(tint) != 'rgba(0, 0, 0, 0)'
        assert 'יתגדל' in words('s6_5') and 'ותגלה' in words('s12_0') and 'לכונןאתביתחיינו' in words('s12_17')
        assert words('s8_20') is None and words('kohanim') is None

        # The repetition has the text of the silent prayer on every kind of day, in both layouts.
        for classic in (False, True):
            if classic:
                page.evaluate('switchDepth()')
            for date in ('2026-12-28', '2026-09-14', '2026-12-10', '2026-09-28', '2026-06-16'):
                day(date)
                for id in PRAYERS:
                    a, b = words(id), words('r_' + id)
                    if id == 's8_45':
                        # Anenu is a blessing of its own in the repetition, on a public fast only.
                        assert a and b.startswith(a) and 'עננו' not in a, (date, id)
                        assert b.endswith('ברוךאתהיהוההעונהלעמוישראלבעתצרה') == (date == '2026-09-14'), date
                        assert ('ביוםצוםתעניתנו' in b) == (date == '2026-09-14'), date
                    else:
                        assert a and b, (date, id)
                        # Explanations in small letters belong to the silent prayer only.
                        lines = """id=>{let e=document.getElementById(id),t='';while((e=e.nextElementSibling)&&!e.dataset.tier)
                            for(const n of [e,...e.querySelectorAll('.l')])if(n.matches('.l')&&n.offsetHeight)t+=n.innerText.replace(/\\*/g,'');return t}"""
                        assert page.evaluate(lines, id) == page.evaluate(lines, 'r_' + id), (date, id)
                assert 'נקדישך' in words('r_s8_20') and 'יברכך' in words('r_kohanim')
                assert 'אלהיכלבשר' not in words('r_s8_91') and 'אדירבמרום' not in words('r_kohanim')
        page.evaluate('switchDepth()')
        assert page.evaluate("new Set([...document.querySelectorAll('[id]')].map(e=>e.id)).size===document.querySelectorAll('[id]').length")

        # The shortcut and the order menu lead to the repetition.
        day('2026-12-28')
        page.locator('header a[href="#repeat"]').click()
        page.wait_for_function("document.querySelector('header section a.on').hash==='#repeat'")
        page.click('header nav button')
        page.click('.repeatChapter summary')
        page.click('.repeatChapter a[href="#r_s8_39"]')
        assert 90 <= page.evaluate(top, 'r_s8_39') <= 131
        # Turning the mode off there moves to the same blessing of the silent prayer, and back.
        button.click()
        assert 90 <= page.evaluate(top, 's8_39') <= 131
        go('s8_20')
        button.click()
        assert 90 <= page.evaluate(top, 'r_s8_20') <= 131

        # A reading chosen by hand stays, and the mode survives a reload.
        page.evaluate("()=>{portion.value='4';portion.onchange()}")
        button.click()
        assert page.evaluate('portion.value') == '4' and page.locator('#weekly .l').count()
        button.click()
        page.reload()
        ready()
        assert button.get_attribute('aria-pressed') == 'true' and page.locator('#chazanHint').is_visible()

        # The full siddur shows the leader's parts in either mode.
        page.evaluate("document.querySelector('#dayMode').click()")
        assert 'יתגדל' in words('s6_5') and words('repeat')
        button.click()
        assert 'יתגדל' in words('s6_5') and 'יברכך' in words('kohanim') and words('repeat') is None
        assert not errors, errors
        print(width, 'chazan OK')
        page.close()

    # A preview without scripts shows the ordinary siddur, without the repetition.
    context = browser.new_context(java_script_enabled=False, offline=True)
    page = context.new_page()
    page.goto(reader.as_uri())
    page.wait_for_timeout(200)
    for selector in ('#chazan', '#repeat', '#r_s8_1', 'header a[href="#repeat"]'):
        assert not page.locator(selector).is_visible(), selector
    assert page.locator('#s9_0').is_visible() and page.locator('#s8_1').is_visible()
    browser.close()
