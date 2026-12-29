"""Check which prayers the calendar shows on ordinary, festive and disputed days."""
from playwright.sync_api import sync_playwright
from pathlib import Path
import shutil, os

# date: (tachanun, varies, lamnatzeach, avinu malkeinu, mizmor letodah, long tachanun)
DAYS = {
    '2024-01-01': (1,0,1,0,1,1),  # ordinary Monday
    '2024-01-02': (1,0,1,0,1,0),  # ordinary Tuesday
    '2024-01-11': (0,0,0,0,1,0),  # Rosh Chodesh
    '2024-01-25': (0,0,1,0,1,0),  # 15 Shevat
    '2024-02-23': (0,0,0,0,1,0),  # 14 Adar I
    '2024-03-21': (1,0,1,1,1,1),  # Fast of Esther
    '2024-03-24': (0,0,0,0,1,0),  # Purim
    '2024-04-10': (0,0,1,0,1,0),  # 2 Nisan
    '2024-04-22': (0,0,0,0,0,0),  # eve of Pesach
    '2024-04-25': (0,0,0,0,0,0),  # Pesach, intermediate day
    '2024-05-13': (1,0,1,0,1,1),  # 5 Iyar on Monday, Independence Day postponed
    '2024-05-14': (0,0,1,0,1,0),  # Independence Day on 6 Iyar
    '2025-05-01': (0,0,1,0,1,0),  # Independence Day brought forward to 3 Iyar
    '2026-04-22': (0,0,1,0,1,0),  # Independence Day on 5 Iyar
    '2025-05-02': (1,0,1,0,1,0),  # 4 Iyar, the day after it was brought forward
    '2024-06-05': (0,0,1,0,1,0),  # Jerusalem Day
    '2024-05-22': (1,1,1,0,1,0),  # Pesach Sheni
    '2024-05-26': (0,0,1,0,1,0),  # Lag BaOmer
    '2024-06-13': (0,0,1,0,1,0),  # day after Shavuot
    '2024-06-14': (1,1,1,0,1,0),  # 8 Sivan
    '2024-08-13': (0,0,0,0,1,0),  # 9 Av
    '2025-08-03': (0,0,0,0,1,0),  # 9 Av
    '2029-07-22': (0,0,0,0,1,0),  # 9 Av observed on 10 Av
    '2024-10-02': (0,0,1,0,1,0),  # eve of Rosh Hashanah
    '2024-10-06': (1,0,1,1,1,0),  # Fast of Gedaliah
    '2024-10-11': (0,0,0,1,1,0),  # eve of Yom Kippur on Friday
    '2025-10-01': (0,0,0,0,1,0),  # eve of Yom Kippur midweek
    '2024-10-15': (0,0,1,0,1,0),  # between Yom Kippur and Sukkot
    '2024-12-26': (0,0,0,0,1,0),  # Chanukah
    '2025-01-10': (1,0,1,1,1,0),  # 10 Tevet on Friday
}
STATE = """() => {
 const on = id => !document.getElementById(id).classList.contains('omitted');
 const plain = n => n.textContent.normalize('NFD').replace(/[^א-ת]/g,'');
 const shown = t => [...document.querySelectorAll('main>*')].some(n => !n.classList.contains('omitted') && plain(n).startsWith(t));
 const desc = document.getElementById('todayDesc').textContent;
 return {tachanun:on('s9_0'), fall:on('s9_11'), shomer:on('s11_20'), kaddish:on('s11_26'),
  varies:desc.includes('חלוקים'), lamnatzeach:on('s13_3'), yaakov:on('s14_0'), avinu:on('s10_0'),
  todah:on('s5_14'), long:on('s11_0'), uva:on('s13_5'), reading:on('s12_0'), erech:shown('אלארךאפיםומלארחמים'),
  tefilah:shown('תפלהלדודהטה'), m49:shown('למנצחלבניקרחמזמורשמעו'), m16:shown('מכתםלדוד'),
  ten:shown('אבינומלכנוכתבנו'), fast:shown('אבינומלכנוזכרנולחיים')};
}"""
SET = "d=>{const i=document.getElementById('morningDate');i.value=d;i.onchange()}"

with sync_playwright() as api:
    browser = api.chromium.launch(executable_path=os.getenv('CHROME') or shutil.which('chromium'))
    page = browser.new_page(viewport={'width':390,'height':844},offline=True)
    page.set_default_timeout(3000)
    errors = []
    page.on('pageerror',lambda e:errors.append(str(e)))
    page.goto((Path(__file__).resolve().parents[1] / 'Shacharit.html').resolve().as_uri())

    for date, want in DAYS.items():
        page.evaluate(SET,date)
        assert page.locator('#songLink').is_visible(), date
        s = page.evaluate(STATE)
        got = tuple(int(s[k]) for k in ('tachanun','varies','lamnatzeach','avinu','todah','long'))
        assert got == want, (date,got,want)
        assert s['tachanun'] == s['fall'] == s['shomer'] == s['tefilah'] == s['m49'] == (not s['m16']), (date,s)
        assert s['lamnatzeach'] == s['yaakov'], (date,s)
        assert s['erech'] == (s['reading'] and s['lamnatzeach']), (date,s)
        assert s['kaddish'] and s['uva'], (date,s)
        assert not (s['ten'] and s['fast']) and (s['ten'] or s['fast']) == s['avinu'], (date,s)
    page.evaluate(SET,'2024-10-06')
    assert page.evaluate(STATE)['ten']
    page.evaluate(SET,'2025-01-10')
    assert page.evaluate(STATE)['fast']

    # A manual choice overrides the calendar for the displayed date only.
    choice = page.locator('#tachanunChoice')
    page.evaluate(SET,'2024-01-01')
    page.click('header a[href="#todayBox"]')
    choice.select_option('no')
    s = page.evaluate(STATE)
    assert not s['tachanun'] and not s['long'] and s['lamnatzeach'] and s['m16'], s
    assert 'בחירה ידנית' in page.locator('#todayDesc').inner_text()
    assert choice.is_visible()
    page.evaluate(SET,'2024-01-02')
    assert choice.input_value() == '' and page.evaluate(STATE)['tachanun']

    # The full siddur and Shabbat show everything.
    page.evaluate(SET,'2024-01-06')
    assert not page.locator('main>h2.omitted').count() and choice.is_disabled()
    page.evaluate(SET,'2024-01-11')
    page.click('header a[href="#todayBox"]')
    page.click('#dayMode')
    assert not page.locator('main>h2.omitted').count() and choice.is_disabled()
    assert not errors, errors
    print(len(DAYS),'days OK')
    browser.close()
