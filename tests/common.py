"""Shared setup for the browser tests."""
from pathlib import Path
import os
import shutil

reader = Path(__file__).resolve().parents[1] / 'Shacharit.html'
URL = 'https://reader.test/'
SHACHARIT = '#shacharit'  # The address of a service. Without it the home screen opens.
SHOWN = "!document.documentElement.classList.contains('loading')"
# The text is shown when its fonts are ready and is then laid out in steps. test_loading.py covers that time.
LAID_OUT = SHOWN + '&&!waiting.length'

def launch(api):
    """Start Chromium, or the browser named by ENGINE."""
    engine = os.getenv('ENGINE', 'chromium')
    path = os.getenv('CHROME') or shutil.which('chromium') if engine == 'chromium' else os.getenv('WEBKIT')
    return getattr(api, engine).launch(executable_path=path)

def open_reader(browser, width=390, timeout=4000, url=URL + SHACHARIT, **options):
    """Open the built page offline. Returns the page and a list that collects its script errors."""
    page = browser.new_page(viewport={'width': width, 'height': 844}, **{'offline': True, **options})
    page.set_default_timeout(timeout)
    errors = []
    page.on('pageerror', lambda e: errors.append(str(e)))
    page.route(URL, lambda route: route.fulfill(path=reader))
    page.goto(url)
    return page, errors

def ready(page):
    """Wait for the text and complete its layout."""
    page.wait_for_function(SHOWN)
    page.evaluate('settle()')

def set_day(page, date):
    page.evaluate("""d=>{const field=document.querySelector('#morningDate');
        field.value=d;field.dispatchEvent(new Event('change'))}""", date)
