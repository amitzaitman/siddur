"""Exercise the standalone prayer index without network access."""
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
        page.evaluate("document.fonts.ready.then(()=>true)")
        page.evaluate("""() => {
            const date = document.querySelector('#morningDate');
            date.value = '2026-12-29';
            date.dispatchEvent(new Event('change'));
        }""")
        menu = page.locator('header nav button').first
        menu.click()
        query = page.get_by_role('searchbox')
        hits = page.locator('.searchResults > *')
        query.fill('קְרִיאַת   שְׁמַע')
        assert hits.first.get_attribute('href') == '#s7_16'
        assert query.evaluate('e=>e.closest("dialog").scrollWidth<=e.closest("dialog").clientWidth')
        query.fill('יום ראשון')
        assert hits.count() == 0
        assert 'אין התאמות' in page.locator('.prayerSearch [role=status]').inner_text()
        query.fill('יום שלישי')
        assert hits.first.get_attribute('href') == '#day3'
        query.fill('פסוקי דזמרה')
        assert hits.count() > 5
        assert page.locator(".chapter:visible").count() == 0
        page.locator(".searchBar button").click()
        assert page.locator(".chapter:visible").count() > 0
        query.fill('חצי קדיש')
        assert hits.count() >= 2
        assert hits.nth(0).inner_text() != hits.nth(1).inner_text()
        query.press('Escape')
        assert query.is_visible() and not query.input_value()
        page.evaluate("""document.querySelector('dialog a[href="#s7_16"]').nextElementSibling.click()""")
        query.fill('שמע')
        restore = page.locator('.searchResults button')
        assert 'הצגה מחדש' in restore.inner_text()
        restore.click()
        assert page.locator('header a[href="#s7_16"]').is_visible()
        hits.first.click()
        page.wait_for_url('**/#s7_16')
        menu.click()
        assert query.input_value() == ''
        query.fill('אדון עולם')
        query.press('Enter')
        page.wait_for_url('**/#s-1_5')
        assert not errors, errors
        print(width, 'search OK')
        page.close()
    browser.close()
