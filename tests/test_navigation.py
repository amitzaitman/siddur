"""Exercise the shortcut strip: coverage, marking, and hiding while reading."""
from pathlib import Path
import os
import shutil
from playwright.sync_api import sync_playwright

reader = Path(__file__).resolve().parents[1] / 'Shacharit.html'
MARKED = "[...document.querySelectorAll('header section a.on')].map(a=>a.hash).join()"
TUCKED = "document.querySelector('header').classList.contains('tucked')"
# The marked shortcut is fully inside the strip once its scrolling ends.
CENTERED = """()=>{
    const a=document.querySelector('header section a.on').getBoundingClientRect();
    const s=document.querySelector('header section').getBoundingClientRect();
    return a.left>=s.left-1&&a.right<=s.right+1}"""

with sync_playwright() as api:
    browser = api.chromium.launch(executable_path=os.getenv('CHROME') or shutil.which('chromium'))
    for width in (320, 390, 1280):
        page = browser.new_page(viewport={'width': width, 'height': 844}, offline=True)
        page.set_default_timeout(4000)
        errors = []
        page.on('pageerror', lambda e: errors.append(str(e)))
        page.route('https://reader.test/', lambda route: route.fulfill(path=reader))
        page.goto('https://reader.test/')
        page.wait_for_function("!document.documentElement.classList.contains('loading')")

        def day(value):
            page.evaluate("""value => {
                const date = document.querySelector('#morningDate');
                date.value = value;
                date.dispatchEvent(new Event('change'));
            }""", value)

        def scroll(y):
            page.evaluate("""y=>new Promise(done=>{
                scrollBy(0,y);requestAnimationFrame(()=>requestAnimationFrame(done))})""", y)

        shown = "[...document.querySelectorAll('header section a')].filter(a=>a.offsetWidth).map(a=>a.hash)"
        day('2026-12-28')  # An ordinary Monday.
        monday = page.evaluate(shown)
        assert '#s9_0' in monday and '#s12_0' in monday and '#s10_0' not in monday
        assert page.evaluate(MARKED) == '#todayBox'
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")

        # Every shortcut lands on its heading and is marked and visible in the strip.
        for target in monday:
            page.locator(f'header section a[href="{target}"]').click()
            page.wait_for_function(f"{MARKED}==='{target}'")
            page.wait_for_function(CENTERED)
            assert not page.evaluate(TUCKED)
            if target not in ('#todayBox', monday[-1]):
                top = page.evaluate("id=>document.querySelector(id).getBoundingClientRect().top", target)
                assert 90 <= top <= 131, (target, top)

        # Any heading leaves exactly one shortcut marked, including those between shortcuts.
        for heading, target in {'s5_7': '#s5_0', 's7_24': '#s7_16', 's8_121': '#s8_0', 's9_11': '#s9_0'}.items():
            page.evaluate("id=>document.getElementById(id).scrollIntoView()", heading)
            page.wait_for_function(f"{MARKED}==='{target}'")

        # Reading on hides the whole header without moving the text. Scrolling back shows it.
        page.locator('header section a[href="#s8_0"]').click()
        page.wait_for_function(f"{MARKED}==='#s8_0'")
        scroll(20)
        assert not page.evaluate(TUCKED)
        height = page.evaluate("document.documentElement.scrollHeight")
        scroll(20); scroll(20)
        assert page.evaluate(TUCKED)
        assert page.evaluate("document.documentElement.scrollHeight") == height
        page.wait_for_function("document.querySelector('header').getBoundingClientRect().bottom<=-1")
        # What the header covered can now be tapped.
        assert page.evaluate("[2,24,70].every(y=>!document.elementFromPoint(innerWidth/2,y).closest('header'))")
        scroll(-10)
        assert page.evaluate(TUCKED)
        scroll(-25)
        assert not page.evaluate(TUCKED)
        page.wait_for_function("document.querySelector('header').getBoundingClientRect().top===0")
        page.locator('header nav button').first.click(trial=True)
        scroll(60)
        assert page.evaluate(TUCKED)
        # A keyboard user who reaches the header sees it.
        page.keyboard.press('Tab')
        page.evaluate("document.querySelector('header section a[href=\"#s8_0\"]').focus()")
        page.wait_for_function("document.querySelector('header section').getBoundingClientRect().top>=47")
        page.evaluate("document.activeElement.blur()")
        # Closing a menu from the keyboard does not keep the header in view.
        scroll(-60)
        page.locator('header nav .displayBtn').click()
        page.keyboard.press('Escape')
        scroll(30); scroll(30)
        page.wait_for_function("document.querySelector('header').getBoundingClientRect().bottom<=-1")
        page.evaluate("scrollTo(0,0)")
        page.wait_for_function(f"!({TUCKED})&&{MARKED}==='#todayBox'")

        # Shortcuts follow the day.
        day('2026-12-29')
        assert '#s12_0' not in page.evaluate(shown)
        assert not errors, errors
        print(width, 'navigation OK')
        page.close()
    browser.close()
