"""Exercise a manual reading bookmark offline across sessions and layouts."""
from pathlib import Path
import os
import shutil
from playwright.sync_api import sync_playwright

reader = Path(__file__).resolve().parents[1] / 'Shacharit.html'
engine = os.getenv('ENGINE', 'chromium')
with sync_playwright() as api:
    path = (os.getenv('CHROME') or shutil.which('chromium')) if engine == 'chromium' else os.getenv('WEBKIT')
    browser = getattr(api, engine).launch(executable_path=path)
    for width in (320, 390, 1280):
        page = browser.new_page(viewport={'width':width, 'height':844}, offline=engine=='chromium')
        errors = []
        page.on('pageerror', lambda e: errors.append(str(e)))
        page.set_default_timeout(5000)
        page.route('https://reader.test/', lambda route: route.fulfill(path=reader))
        page.goto(reader.as_uri() if engine=='webkit' else 'https://reader.test/')
        menu = page.locator('header nav button').first
        save = page.locator('.saveMark')
        resume = page.locator('.resume')
        edit = page.locator('.editMark')
        clear = page.locator('.clearMark')
        close = page.locator('#order nav button')

        def ready():
            page.wait_for_function("!document.documentElement.classList.contains('loading')")
            page.evaluate('settle()')

        def day(date):
            page.evaluate("""d=>{
                const field=document.querySelector('#morningDate');
                field.value=d;field.dispatchEvent(new Event('change'))
            }""",date)

        ready()
        menu.click()
        assert not page.locator('.bookmark').is_visible()
        close.click()
        # A bookmark from the former layout starts on the last word of
        # "honor your father and mother" and continues across eight new rows.
        if width == 390:
            list_rows = page.locator('#s1_0 ~ .deep').nth(6).locator('.l')
            parent = list_rows.nth(9)
            parent.evaluate('e=>scrollBy(0,e.getBoundingClientRect().top-102)')
            menu.click()
            save.click()
            close.click()
            previous = list_rows.all_text_contents()
            phrase = ' '.join([previous[9].split()[-1], *previous[10:18]])
            page.evaluate('''text=>{
                const key='siddur-bookmark-v1',data=JSON.parse(localStorage.getItem(key));
                localStorage.setItem(key,JSON.stringify({...data,row:5,text}))
            }''',phrase)
            page.reload()
            ready()
            menu.click()
            resume.click()
            assert abs(parent.bounding_box()['y']-102)<2
            menu.click()
            edit.click()
            assert not save.is_visible()
            clear.click()
            close.click()

        # Save well inside a prayer, then open the book again from the top.
        row = page.locator('#s8_1 + aside + .deep .l').nth(5)
        row.evaluate('e=>scrollBy(0,e.getBoundingClientRect().top-102)')
        menu.click()
        save.click()
        assert not save.is_visible() and not clear.is_visible()
        assert edit.is_visible() and resume.is_visible()
        edit.click()
        assert clear.is_visible() and not save.is_visible()
        edit.click()
        assert not clear.is_visible()
        assert row.text_content().strip() in resume.text_content(), resume.text_content()
        assert page.locator('#order').evaluate('e=>e.scrollWidth<=e.clientWidth')
        page.get_by_role('searchbox').fill('אשרי')
        assert not resume.is_visible()
        close.click()
        page.evaluate('scrollTo(0,0)')
        page.reload()
        ready()
        page.evaluate('size(1)')
        menu.click()
        resume.click()
        assert abs(row.bounding_box()['y']-102)<2
        page.evaluate('switchDepth();scrollTo(0,0)')
        menu.click()
        resume.click()
        assert page.evaluate("Math.abs(layoutLine(document.querySelectorAll('#s8_1 + aside + .deep .l')[5]).getBoundingClientRect().top-102)<2")

        # Replacing the mark must not change the user's date or hidden sections.
        day('2026-12-28')
        page.locator('#day2').evaluate('e=>e.scrollIntoView()')
        menu.click()
        assert not save.is_visible()
        edit.click()
        save.click()
        assert not clear.is_visible()
        assert 'יום שני' in resume.text_content(), resume.text_content()
        close.click()
        day('2026-12-29')
        menu.click()
        assert resume.is_disabled()
        close.click()
        day('2026-12-28')
        menu.click()
        eye = page.locator('#order a[href="#day2"] + button')
        eye.evaluate('e=>e.click()')
        assert resume.is_disabled()
        eye.evaluate('e=>e.click()')
        assert resume.is_enabled()
        edit.click()
        clear.click()
        assert not resume.is_visible()
        assert page.evaluate("localStorage.getItem('siddur-bookmark-v1')") is None
        close.click()

        # A blocked write still leaves a usable mark for this session.
        page.evaluate("()=>{Storage.prototype.setItem=()=>{throw Error('quota')}}")
        page.locator('#s5_18').evaluate('e=>e.scrollIntoView()')
        menu.click()
        save.click()
        assert 'עד לרענון' in page.locator('.bookmark').inner_text()
        close.click()
        page.evaluate('scrollTo(0,0)')
        menu.click()
        resume.click()
        assert abs(page.locator('#s5_18').bounding_box()['y']-102)<2
        assert not errors, errors
        print(width, engine, 'bookmark OK')
        page.close()
    browser.close()
