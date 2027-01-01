"""Exercise the button that offers the next stop while scrolling fast."""
from playwright.sync_api import sync_playwright
from common import launch, open_reader, ready, set_day

SHOWN = "document.querySelector('#next').classList.contains('on')"
OPACITY = "Number(getComputedStyle(document.querySelector('#next')).opacity)"
NAME = "document.querySelector('#next b').textContent"
MONDAY = ['ברכות השחר', 'הודו', 'ברוך שאמר', 'אשרי', 'ישתבח', 'ברכו', 'קריאת שמע', 'עמידה',
          'תחנון', 'קריאת התורה', 'אשרי ובא לציון', 'שיר של יום', 'קוה', 'עלינו']

with sync_playwright() as api:
    browser = launch(api)
    for width in (320, 390, 1280):
        page, errors = open_reader(browser, width)
        ready(page)
        go = page.locator('#next button').last
        back = page.locator('#next button').first

        def scroll(step, frames):
            """Scroll by the same step in every frame, as a finger does."""
            page.evaluate("""([step,frames])=>new Promise(done=>{
                const move=()=>{if(!frames--)return done();scrollBy(0,step);requestAnimationFrame(move)};
                requestAnimationFrame(move)})""", [step, frames])

        def flick():
            scroll(170, 10)

        def start(heading):
            """Open a prayer with the button hidden."""
            page.evaluate("""id=>{document.dispatchEvent(new Event('calendar-applied'));
                document.getElementById(id).scrollIntoView()}""", heading)
            page.wait_for_timeout(100)

        def chain():
            """Offer the button at the start of the siddur and press it until nothing is left."""
            start('todayBox')
            flick()
            names = []
            while page.evaluate(SHOWN) and go.is_visible():
                names.append(page.evaluate(NAME))
                go.click()
                page.wait_for_timeout(60)
            return names

        # Ordinary reading, and a jump from the strip, do not offer anything.
        set_day(page, '2026-12-28')  # An ordinary Monday.
        scroll(5, 40)
        assert not page.evaluate(SHOWN)
        page.evaluate("scrollBy(0,400)")
        page.wait_for_timeout(100)
        assert not page.evaluate(SHOWN)
        # A swipe offers the button at its start.
        scroll(60, 6)
        assert page.evaluate(SHOWN)
        start('todayBox')
        page.evaluate("showBar()")
        page.locator('header section a[href="#s5_0"]').click()
        page.wait_for_timeout(100)
        assert not page.evaluate(SHOWN)

        # Consecutive jumps pass every stop of the day, in order.
        assert chain() == MONDAY

        # A jump lands on the heading below the bars and offers the next stop at once.
        start('s5_18')
        before = page.evaluate("scrollY")
        flick()
        assert page.evaluate(NAME) == 'ישתבח'
        box = page.locator('#next').bounding_box()
        assert box['x'] >= 0 and box['x'] + box['width'] <= width
        go.click()
        top = "id=>document.getElementById(id).getBoundingClientRect().top"
        assert 90 <= page.evaluate(top, 's6_0') <= 131
        assert page.evaluate(NAME) == 'ברכו'
        go.click()
        assert 90 <= page.evaluate(top, 's7_0') <= 131

        # Each return undoes one jump. The last one leads to where the fast scrolling began.
        page.wait_for_timeout(100)
        back.click()
        assert 90 <= page.evaluate(top, 's6_0') <= 131
        back.click()
        assert abs(page.evaluate("scrollY") - before) < 844 * .5
        assert back.is_hidden() and go.is_visible()

        # Scrolling back hides the button, and so does time.
        scroll(-30, 4)
        assert not page.evaluate(SHOWN)
        start('s5_0')
        flick()
        assert page.evaluate(SHOWN)
        # It fades in and out, and cannot be pressed while it fades out.
        page.wait_for_function(f"{OPACITY}===1")
        def appearance(step):
            """Milliseconds from the offer to the full button, at a steady scroll."""
            start('s2_1')
            page.wait_for_function(f"{OPACITY}===0")
            return page.evaluate("""step=>new Promise(done=>{
                const box=document.querySelector('#next');let from=0;
                const move=now=>{
                    if(!from&&box.classList.contains('on'))from=now;
                    if(getComputedStyle(box).opacity==='1')return done(now-from);
                    scrollBy(0,step);requestAnimationFrame(move)};
                requestAnimationFrame(move)})""", step)
        gentle, strong = appearance(30), appearance(250)
        assert strong * 1.5 < gentle < 1500, (gentle, strong)
        flick()
        page.wait_for_function(f"!({SHOWN})")
        page.wait_for_function(f"{OPACITY}>0&&{OPACITY}<1")
        assert page.evaluate("getComputedStyle(document.querySelector('#next button:last-child')).pointerEvents") == 'none'
        page.wait_for_function("getComputedStyle(document.querySelector('#next')).visibility==='hidden'")

        # Scrolling inside the Amidah does not offer anything, but a chain continues past it.
        start('s8_7')
        flick()
        assert not page.evaluate(SHOWN)
        start('s7_26')
        flick()
        assert page.evaluate(NAME) == 'עמידה'
        go.click()
        assert page.evaluate(SHOWN) and page.evaluate(NAME) == 'תחנון'

        # The stops follow the day, the leader's mode and hidden prayers.
        set_day(page, '2026-12-29')
        assert not page.evaluate(SHOWN)
        assert chain() == [n for n in MONDAY if n != 'קריאת התורה']
        set_day(page, '2026-09-14')  # A day in the ten days of repentance.
        assert 'אבינו מלכנו' in chain()
        set_day(page, '2026-12-28')
        page.evaluate("document.querySelector('#chazan').click()")
        names = chain()
        assert names[names.index('עמידה') + 1] == 'חזרת הש״ץ'
        assert not errors, errors
        print(width, 'next OK')
        page.close()
    browser.close()
