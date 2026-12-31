from playwright.sync_api import sync_playwright
from pathlib import Path
import shutil, os
with sync_playwright() as api:
    browser = api.chromium.launch(executable_path=os.getenv('CHROME') or shutil.which('chromium'))
    for width in (320,390,1280):
        phone = width < 600
        page = browser.new_page(viewport={'width':width,'height':844},offline=True,
                                is_mobile=phone,has_touch=phone)
        page.set_default_timeout(3000)
        errors = []
        page.on('pageerror',lambda e:errors.append(str(e)))
        page.on('request',lambda r:errors.append(r.url) if not r.url.startswith(('file:','data:')) else None)
        page.goto((Path(__file__).resolve().parents[1] / 'Shacharit.html').resolve().as_uri())
        page.evaluate('document.fonts.ready.then(()=>true)')
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        page.click('.displayBtn',timeout=3000)
        page.click('.stepper button:last-child')
        page.click('#options nav button')
        page.click('header nav button')
        page.evaluate("""document.querySelector('dialog a[href="#s7_16"]').nextElementSibling.click()""")
        page.reload()
        # Opening the page scrolls to its start, so wait for that before moving to a line.
        page.wait_for_function("!document.documentElement.classList.contains('loading')&&!waiting.length")
        assert page.evaluate("localStorage.getItem('siddur-size-v2')") == ('20' if phone else '25')
        assert page.locator('header a[href="#s7_16"].userHidden').count()
        # A size chosen before phones opened at 19 keeps its proportion to the default.
        page.evaluate("localStorage.removeItem('siddur-size-v2');localStorage.setItem('siddur-size','24')")
        page.reload()
        page.wait_for_function("!document.documentElement.classList.contains('loading')&&!waiting.length")
        assert page.evaluate('displaySize()') == (19 if phone else 24)
        assert page.evaluate("Array.from(document.querySelectorAll('header section a')).every(a=>document.querySelector(a.hash))")
        assert page.locator('#dateLine').inner_text()!='לוח התפילה'
        if phone:
            page.click('header nav button')
            query = page.get_by_role('searchbox')
            top = query.bounding_box()['y']
            query.fill('מודה אני')
            assert query.bounding_box()['y'] == top
            page.click('#order nav button')

            # Switching between long blocks should keep the current verse visible.
            page.evaluate("""()=>{
                const lines=document.querySelector('#s2_1 ~ .deep').querySelectorAll('.l');
                const line=lines[Math.floor(lines.length*.6)];
                line.dataset.testAnchor='true';
                scrollBy(0,line.getBoundingClientRect().top-102);
            }""")
            line = page.locator('[data-test-anchor]')
            assert abs(line.bounding_box()['y']-102) < 2
            page.click('.displayBtn')
            page.click('#depth')
            page.click('#depth')
            assert 90 < line.bounding_box()['y'] < 180
            page.click('#options nav button')
            page.evaluate("document.body.style.setProperty('--size','39px')")
            for w,h in ((width,844),(844,width)):
                page.set_viewport_size({'width':w,'height':h})
                assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        assert not errors,errors
        print(width,'OK')
        page.close()
    browser.close()
