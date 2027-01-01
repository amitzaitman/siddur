"""Check the line of the prayer: its shape, the reader's place on it, and that it covers nothing."""
from playwright.sync_api import sync_playwright
from common import launch, open_reader, ready, set_day

DOT = "['cx','cy'].map(a=>Number(document.querySelector('#journey circle').getAttribute(a)))"

with sync_playwright() as api:
    browser = launch(api)
    for width in (320, 390, 1280):
        page, errors = open_reader(browser, width)
        ready(page)
        set_day(page, '2026-12-28')  # An ordinary Monday.

        def dot(heading):
            page.evaluate("id=>document.getElementById(id).scrollIntoView()", heading)
            page.wait_for_timeout(60)
            return page.evaluate(DOT)

        # The dot goes down all the way, and is farthest from the edge in the Amidah.
        places = [dot(h) for h in ('todayBox', 's5_0', 's7_0', 's8_0', 's13_0', 's15_0', 's18_0')]
        xs, ys = zip(*places)
        assert list(ys) == sorted(set(ys)), ys
        assert list(xs[:4]) == sorted(set(xs[:4])) and list(xs[3:]) == sorted(set(xs[3:]), reverse=True), xs
        page.evaluate("scrollTo(0,document.documentElement.scrollHeight)")
        page.wait_for_timeout(60)
        assert abs(page.evaluate(DOT)[1] - page.evaluate("document.querySelector('#journey').clientHeight")) < 1

        # The line stays in the margin, and a tap passes through it.
        assert page.evaluate("""()=>{
            const dot=document.querySelector('#journey circle').getBoundingClientRect();
            const peak=document.querySelector('#journey path').getBoundingClientRect();
            const main=document.querySelector('main');
            const edge=main.getBoundingClientRect().left+parseFloat(getComputedStyle(main).paddingLeft);
            return Math.max(dot.right,peak.right)<=edge&&!document.elementFromPoint(dot.x+4,dot.y-4).closest('#journey')}""")
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")

        # It follows a change of the text.
        shape = "document.querySelector('#journey path').getAttribute('d')"
        monday = page.evaluate(shape)
        set_day(page, '2026-12-29')
        page.wait_for_function(f"before=>{shape}!==before", arg=monday)
        assert not errors, errors
        print(width, 'journey OK')
        page.close()
    browser.close()
