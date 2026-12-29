from playwright.sync_api import sync_playwright
from pathlib import Path
import shutil, os
with sync_playwright() as api:
    browser = api.chromium.launch(executable_path=os.getenv('CHROME') or shutil.which('chromium'))
    for width in (390,1280):
        page = browser.new_page(viewport={'width':width,'height':844},offline=True)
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
        assert page.evaluate("localStorage.getItem('siddur-size')==='25'")
        assert page.locator('header a[href="#s7_16"].userHidden').count()
        assert page.evaluate("Array.from(document.querySelectorAll('header section a')).every(a=>document.querySelector(a.hash))")
        assert page.locator('#dateLine').inner_text()!='לוח התפילה'
        assert not errors,errors
        print(width,'OK')
        page.close()
    browser.close()
