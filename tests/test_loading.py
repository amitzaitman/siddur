"""The page is laid out in steps. Positions must stay exact while the work is not done."""
from playwright.sync_api import sync_playwright
from common import launch, open_reader, reader, SHOWN, URL

book = reader.as_uri()
DONE = SHOWN + "&&!waiting.length&&!document.querySelector('.later')"
TOP = 'i=>document.getElementById(i).getBoundingClientRect().top'
LINE = """()=>{window.testLine=lineAt(102);return testLine.getBoundingClientRect().top}"""
with sync_playwright() as api:
    browser = launch(api)
    for width in (390, 1280):
        page, errors = open_reader(browser, width, timeout=30000, url=book + '#shacharit')
        page.wait_for_function(SHOWN)
        # The fonts are ready before the text is shown.
        assert page.evaluate("document.fonts.check('24px Shofar','אָ')")
        page.wait_for_function(DONE)
        height = page.evaluate("document.querySelector('main').offsetHeight")
        expected = page.evaluate(TOP, 's8_0') + page.evaluate('scrollY')

        # A jump just after a change of size, while most of the text is postponed.
        for target in ('s5_18', 's15_0', 's7_24', 's2_4'):
            state = page.evaluate("""i=>{size(1);const n=waiting.length;
                document.querySelector('#order a[href="#'+i+'"]').click();return [n,waiting.length]}""", target)
            assert state[0] > 50 and state[1] == 0, state
            page.wait_for_function("i=>location.hash==='#'+i", arg=target)
            y = page.evaluate(TOP, target)
            page.wait_for_timeout(300)
            assert 0 < y < 130 and abs(page.evaluate(TOP, target) - y) < 1, (target, y)
            page.evaluate('size(-1)')
        # An address typed or a step back in history also lands exactly.
        page.evaluate("size(1);location.hash='s8_0'")
        page.wait_for_timeout(400)
        assert 0 < page.evaluate(TOP, 's8_0') < 130
        page.evaluate('size(-1)')

        # The line being read stays in place, also when the work runs to its end.
        page.wait_for_function(DONE)
        page.evaluate('scrollBy(0,4000)')
        for change in ('size(1)', 'leading(1)', 'leading(-1)', 'size(-1)'):
            y = page.evaluate(LINE)
            page.evaluate(change)
            page.wait_for_function(DONE)
            assert abs(page.evaluate('testLine.getBoundingClientRect().top') - y) < 2, change
        # Back at the first settings the page is as it was.
        assert abs(page.evaluate("document.querySelector('main').offsetHeight") - height) < 2
        assert abs(page.evaluate(TOP, 's8_0') + page.evaluate('scrollY') - expected) < 2

        # Scrolling up during the work does not stop it.
        page.evaluate('size(1)')
        for _ in range(10):
            page.mouse.wheel(0, -300)
            page.wait_for_timeout(30)
        page.wait_for_function(DONE)

        # An address with a prayer opens on it.
        page.goto('about:blank')
        page.goto(book + '#s7_22')
        page.wait_for_function(SHOWN)
        page.wait_for_timeout(300)
        assert 0 < page.evaluate(TOP, 's7_22') < 130
        assert not errors, errors
        print(width, 'loading OK')
        page.close()

    # The saved design and the color of the status bar are set before the page is painted.
    page = browser.new_page(viewport={'width': 390, 'height': 844})
    page.route(URL, lambda route: route.fulfill(path=reader))
    page.goto(URL + '#shacharit')
    BAR = "document.querySelector('meta[name=theme-color]').content"
    BACK = 'getComputedStyle(document.body).backgroundColor'
    assert page.evaluate(BAR) == '#fffdf8'
    for skin, bar, back in (('night', '#20293c', 'rgb(32, 41, 60)'), ('light', '#fffdf8', 'rgb(255, 253, 248)')):
        page.evaluate('s=>changeLook(s)', skin)
        assert (page.evaluate(BAR), page.evaluate(BACK)) == (bar, back)
    page.evaluate("changeLook('night')")
    page.add_init_script("""new MutationObserver((_,o)=>{if(document.querySelector('header')){
        window.first=[document.body.dataset.skin,document.querySelector('meta[name=theme-color]').content];o.disconnect()
    }}).observe(document,{childList:true,subtree:true})""")
    page.reload()
    assert page.evaluate('first') == ['night', '#20293c']
    print('status bar color OK')
    browser.close()
