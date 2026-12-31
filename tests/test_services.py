"""The home screen, the way between the services, and what each service says on special days."""
from playwright.sync_api import sync_playwright
from common import launch, open_reader, reader, ready, set_day, SHOWN, URL

# The letters that are shown in the open service, or under one heading.
WORDS = """id=>{settle();let nodes=[...document.querySelector('main').children];
    if(id){const h=document.getElementById(id);if(!h.offsetHeight)return '';
        nodes=nodes.slice(nodes.indexOf(h)+1);const end=nodes.findIndex(n=>n.dataset.tier);if(end>=0)nodes=nodes.slice(0,end)}
    return nodes.flatMap(n=>n.matches('.l')?[n]:[...n.querySelectorAll('.l')]).filter(n=>n.offsetHeight)
        .map(n=>n.innerText.replace(/[^א-ת]/g,'')).join('')}"""
SERVICE = "[...new Set([...document.querySelectorAll('main>[data-service]')].filter(h=>h.offsetHeight).map(h=>h.dataset.service))].join()"
TOP = 'id=>document.getElementById(id).getBoundingClientRect().top'

# service, date (for Maariv the date on which the evening falls), words that are said, words that are not
DAYS = [
    ('mincha', '2026-12-28', 'כישםיהוהאקרא נקדישך אשמנובגדנו שמעקולנו', 'עננויהוה נחםיהוה ובאלציון יברכך אתהחוננתנו לדודיהוהאורי'),
    ('mincha', '2026-12-31', 'אשמנובגדנו', 'אבינומלכנוחטאנו'),
    ('mincha', '2027-01-01', '', 'אשמנובגדנו'),                                  # Friday
    ('mincha', '2026-12-04', 'שמעקולנו', 'אשמנובגדנו'),                         # the eve of Shabbat and Chanukah
    ('mincha', '2026-12-10', 'יעלהויבא בימימתתיהו', 'אשמנובגדנו'),               # Rosh Chodesh Tevet
    ('mincha', '2027-01-26', 'אשמנובגדנו', ''),
    ('mincha', '2024-01-24', '', 'אשמנובגדנו'),                                  # the eve of 15 Shevat
    ('mincha', '2024-10-01', 'אשמנובגדנו לדודיהוהאורי', ''),                     # 28 Elul
    ('mincha', '2024-10-06', 'עננויהוה אבינומלכנוחטאנו המלךהקדוש', 'נחםיהוה'),  # Fast of Gedaliah
    ('mincha', '2027-08-12', 'נחםיהוה מנחםציוןובונהירושלים עננויהוה', 'אשמנובגדנו אבינומלכנוחטאנו'),  # 9 Av
    ('maariv', '2026-12-28', 'והוארחום אמתואמונה השכיבנו עלינולשבח', 'אתהחוננתנו נקדישך עננויהוה ויהינעם ברוךיהוהלעולם וספרתם אשמנובגדנו'),
    ('maariv', '2026-12-26', 'אתהחוננתנו וחננומאתך ויהינעם ואתהקדוש', 'ובאלציון'),  # after Shabbat
    ('maariv', '2026-09-19', 'אתהחוננתנו המלךהקדוש', 'ויהינעם ואתהקדוש'),    # Yom Kippur is in the week
    ('maariv', '2025-08-02', 'אתהחוננתנו ואתהקדוש', 'ויהינעם'),             # 9 Av after Shabbat
    ('maariv', '2026-12-05', 'בימימתתיהו אתהחוננתנו', ''),
    ('maariv', '2026-12-09', 'יעלהויבא בימימתתיהו', 'אתהחוננתנו'),          # the evening of Rosh Chodesh
    ('maariv', '2027-03-22', 'בימימרדכי', ''),                              # the evening of Purim
    ('maariv', '2027-04-22', 'אתהחוננתנו היוםיוםאחדלעמר יעלהויבא', 'היוםשניימים'),  # after the first day of Pesach
    ('maariv', '2027-05-24', 'היוםשלשהושלשיםיום', 'היוםשניםושלשים'),
    ('maariv', '2027-06-09', 'היוםתשעהוארבעיםיום', ''),
    ('maariv', '2027-06-11', '', 'היוםתשעהוארבעים'),
    ('mazon', '2026-12-28', 'עלנהרותבבל נברך הזןאתהעולם נודהלך רחםיהוה הטובוהמטיב מגדילישועות', 'בשוביהוה רצהוהחליצנו יעלהויבא עלהנסים מגדול'),
    ('mazon', '2027-01-02', 'בשוביהוה רצהוהחליצנו מגדולישועות יוםשכלושבת', 'עלנהרות יעלהויבא מגדיל'),
    ('mazon', '2026-12-12', 'בימימתתיהו רצהוהחליצנו', 'בימימרדכי'),          # Shabbat of Chanukah
    ('mazon', '2027-04-22', 'יעלהויבא חגהמצותהזה יוםשכלוטוב', 'חגהסכות רצהוהחליצנו'),
    ('mazon', '2027-04-24', 'רצהוהחליצנו חגהמצותהזה', 'יוםשכלוטוב'),         # Shabbat during Pesach
    ('mazon', '2027-06-11', 'חגהשבעותהזה', 'חגהמצות'),
    ('mazon', '2026-09-12', 'הזכרוןהזה אתהשנההזאת רצהוהחליצנו', 'ראשהחדשהזה יוםשכלוטוב'),
    ('mazon', '2026-09-28', 'חגהסכותהזה סכתדודהנופלת', 'חגהעצרת'),
    ('mazon', '2026-10-03', 'שמיניעצרת', 'חגהסכותהזה'),
    ('mazon', '2026-11-10', 'ראשהחדשהזה יחדשעלינואתהחדש מגדולישועות', 'אתהשנה'),
]

with sync_playwright() as api:
    browser = launch(api)
    for width in (320, 390, 1280):
        # A plain address opens the home screen, and nothing else is shown.
        page, errors = open_reader(browser, width, url=URL)
        page.wait_for_function(SHOWN)
        tiles = page.locator('.services a')
        assert tiles.locator('b').all_inner_texts() == ['שחרית', 'מנחה', 'ערבית', 'ברכת המזון']
        assert page.locator('.services a.now').count() == 1 and page.locator('#homeDate').inner_text()
        assert not page.locator('main').is_visible() and not page.locator('body>header').is_visible()
        for skin in ('night', 'light'):
            page.evaluate('s=>changeLook(s)', skin)
            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
        assert tiles.evaluate_all("e=>e.every(a=>{const r=a.getBoundingClientRect(),h=document.getElementById('homeDate').getBoundingClientRect();return Math.abs(r.width-h.width)<2&&r.bottom<=innerHeight&&r.height>=80})")

        # Each tile opens its service from the start, with its own shortcuts and order.
        for name, title in {'shacharit': 'שחרית', 'mincha': 'מנחה', 'maariv': 'ערבית', 'mazon': 'ברכת המזון'}.items():
            page.click(f'.services a[data-open={name}]')
            page.wait_for_function(f"location.hash==='#{name}'&&document.querySelector('main').offsetHeight>0")
            assert page.evaluate(SERVICE) == name and not page.locator('#home').is_visible()
            page.evaluate('settle()')
            assert 90 <= page.evaluate(TOP, 'todayBox') <= 131
            assert page.locator('.brand b').inner_text() == title
            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth"), name
            assert page.evaluate("""()=>[...document.querySelectorAll('body>header nav>button')].map(b=>b.getBoundingClientRect())
                .every((x,i,r)=>x.left>=0&&x.right<=innerWidth&&(!i||x.right<=r[i-1].left+1))"""), name
            shown = page.evaluate("[...document.querySelectorAll('header section a')].filter(a=>a.offsetWidth).map(a=>a.hash.slice(1))")
            assert len(shown) > 4 and shown[0] == 'todayBox'
            assert page.evaluate("ids=>ids.every(id=>id==='todayBox'||document.getElementById(id).dataset.service===service)", shown)
            page.click('header nav button')
            assert title in page.locator('.serviceTitle').inner_text()
            assert page.evaluate("""()=>{const rows=[...document.querySelectorAll('#order .prayerRow')].filter(r=>!r.hidden&&!r.parentElement.hidden);
                return rows.length>5&&rows.every(r=>document.querySelector(r.querySelector('a').hash).offsetHeight)}"""), name
            page.click('#order nav button')
            page.click('.brand')
            page.wait_for_function("document.documentElement.classList.contains('home')")
            assert page.locator('#home').is_visible() and page.evaluate('location.hash') == ''

        # Back from the home screen returns to the place, and a tile starts again from the top.
        page.click('.services a[data-open=mincha]')
        page.click('header section a[href="#m_s8_0"]')
        page.wait_for_function("location.hash==='#m_s8_0'")
        page.evaluate("()=>{settle();scrollBy(0,900)}")
        page.wait_for_timeout(100)
        y = page.evaluate('scrollY')
        page.evaluate('goHome()')
        page.wait_for_function("document.documentElement.classList.contains('home')")
        page.go_back()
        page.wait_for_function("y=>Math.abs(scrollY-y)<3", arg=y)
        page.wait_for_timeout(200)
        assert abs(page.evaluate('scrollY') - y) < 3 and page.evaluate(SERVICE) == 'mincha'
        page.evaluate('goHome()')
        page.wait_for_function("document.documentElement.classList.contains('home')")
        page.click('.services a[data-open=mincha]')
        page.wait_for_function("location.hash==='#mincha'")
        page.wait_for_timeout(200)
        assert 90 <= page.evaluate(TOP, 'todayBox') <= 131

        # The address of a prayer opens its service there, also when it is typed.
        for id, name in {'a_s8_0': 'maariv', 's7_16': 'shacharit', 'hatov': 'mazon'}.items():
            page.evaluate("id=>{location.hash=id}", id)
            page.wait_for_function("name=>service===name", arg=name)
            page.evaluate('settle()')
            page.wait_for_timeout(100)
            assert page.evaluate(SERVICE) == name and 90 <= page.evaluate(TOP, id) <= 131, id
        page.reload()
        ready(page)
        page.wait_for_timeout(200)
        assert page.evaluate(SERVICE) == 'mazon' and 0 < page.evaluate(TOP, 'hatov') <= 131
        # The day box belongs to every service: a reload there keeps the open one.
        page.click('header a[href="#todayBox"]', force=True)
        page.wait_for_function("location.hash==='#todayBox'")
        page.reload()
        ready(page)
        assert page.evaluate(SERVICE) == 'mazon'
        assert not errors, errors
        print(width, 'home OK')
        page.close()

    page, errors = open_reader(browser)
    ready(page)
    assert page.evaluate("new Set([...document.querySelectorAll('[id]')].map(e=>e.id)).size===document.querySelectorAll('[id]').length")
    for classic in (False, True):
        if classic:
            page.evaluate('switchDepth()')
        for name, date, said, unsaid in DAYS:
            page.evaluate("name=>{location.hash=name}", name)
            page.wait_for_function("name=>service===name&&opened===name", arg=name)
            page.evaluate("document.getElementById('afterSunset').checked=false")
            set_day(page, date)
            words = page.evaluate(WORDS, None)
            for phrase in said.split():
                assert phrase in words, (name, date, phrase)
            for phrase in unsaid.split():
                assert phrase not in words, (name, date, 'not', phrase)

    # A meal that began after sunset belongs to the next day.
    set_day(page, '2027-01-01')
    assert 'רצהוהחליצנו' not in page.evaluate(WORDS, 'rachem')
    page.evaluate("()=>{const e=document.getElementById('afterSunset');e.checked=true;e.onchange()}")
    assert 'רצהוהחליצנו' in page.evaluate(WORDS, 'rachem') and 'אור לשבת' in page.locator('#dateLine').inner_text()

    # Every day of the Omer has one count, and there is none outside it.
    counts = page.evaluate("""()=>{const out=[];for(let i=0;i<60;i++){const date=daysAfter('2027-04-20',i),c=dayContext('maariv',serviceDay('maariv',date));
        out.push([...Array(50).keys()].filter(n=>n&&c['omer'+n]).join()+(c.omer?'':'-'))}return out}""")
    assert counts[:2] == ['-', '-'] and counts[2:51] == [str(n) for n in range(1, 50)] and set(counts[51:]) == {'-'}, counts

    # Sunset in Jerusalem, against the published times.
    for date, want in {'2026-12-21': '14:39', '2026-06-21': '16:47', '2026-03-20': '15:52', '2026-09-23': '15:37'}.items():
        got = page.evaluate("d=>new Date(sunset(d)).toISOString().slice(11,16)", date)
        minutes = lambda t: int(t[:2]) * 60 + int(t[3:])
        assert abs(minutes(got) - minutes(want)) <= 4, (date, got, want)

    # The leader's repetition in Mincha, with Aneinu as a blessing and the priestly blessing on a fast.
    page.evaluate("location.hash='mincha'")
    page.wait_for_function("opened==='mincha'")
    set_day(page, '2027-07-22')
    page.click('#chazan')
    repeated = page.evaluate(WORDS, 'r_m_s8_45')
    assert repeated.endswith('ברוךאתהיהוההעונהלעמוישראלבעתצרה')
    assert 'עננויהוה' not in page.evaluate(WORDS, 'r_m_s8_77') and 'עננויהוה' in page.evaluate(WORDS, 'm_s8_77')
    assert 'יברכך' in page.evaluate(WORDS, 'r_m_kohanim')
    set_day(page, '2026-12-28')
    assert page.evaluate(WORDS, 'r_m_s8_39') == page.evaluate(WORDS, 'm_s8_39') and not page.evaluate(WORDS, 'r_m_kohanim')
    # Maariv has no repetition.
    page.evaluate("location.hash='maariv'")
    page.wait_for_function("opened==='maariv'")
    assert 'יתגדל' in page.evaluate(WORDS, 'a_s6_5') and not page.locator('#repeatHint').is_visible()
    assert not errors, errors
    print(len(DAYS), 'days OK')

    # The tiles follow the hour in Israel, and the evening has the date of the next day.
    for now, tile, text in (('2026-12-28T06:00:00Z', 'shacharit', 'יום שני'), ('2026-12-28T11:30:00Z', 'mincha', 'יום שני'),
                            ('2026-12-28T17:00:00Z', 'maariv', 'אור ליום שלישי'), ('2026-12-28T23:30:00Z', 'maariv', 'יום שלישי')):
        context = browser.new_context(viewport={'width': 390, 'height': 844})
        clock = context.new_page()
        clock.clock.set_fixed_time(now)
        clock.route(URL, lambda route: route.fulfill(path=reader))
        clock.goto(URL)
        clock.wait_for_function(SHOWN)
        assert clock.locator('.services a.now').get_attribute('data-open') == tile, now
        assert clock.locator('#homeDate').inner_text().startswith(text), now
        if tile == 'maariv':
            # After midnight it is still the prayer of the evening that began on Monday.
            clock.click('.services a.now')
            assert 'אור ליום שלישי' in clock.locator('#dateLine').inner_text(), now
        context.close()
    print('hours OK')
    browser.close()
