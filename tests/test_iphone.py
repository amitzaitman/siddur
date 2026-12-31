"""Verify the deliverable and exercise the bundled reader with WebKit on Linux or macOS."""
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile
from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parents[1]
ios = root / 'ios'
with TemporaryDirectory() as temp, ZipFile(ios / 'Shacharit-iPhone.zip') as archive:
    assert archive.testzip() is None
    expected = {
        'Shacharit.xcodeproj/project.pbxproj', 'Shacharit/ShacharitApp.swift',
        'Shacharit/Assets.xcassets/Contents.json',
        'Shacharit/Assets.xcassets/AppIcon.appiconset/Contents.json',
        'Shacharit/Assets.xcassets/AppIcon.appiconset/Sunrise.png',
        'Shacharit/Reader/Shacharit.html', 'Shacharit/Reader/culmus.txt',
        'Shacharit/Reader/frankruhllibre.txt'
    }
    assert sorted(archive.namelist()) == sorted('Shacharit/' + path for path in expected)
    archive.extractall(temp)
    project = Path(temp) / 'Shacharit'
    for path in expected:
        assert (project / path).read_bytes() == (ios / path).read_bytes()
    book = project / 'Shacharit/Reader/Shacharit.html'
    assert book.read_bytes() == (root / 'Shacharit.html').read_bytes()
    for name in ['culmus.txt', 'frankruhllibre.txt']:
        assert (book.parent / name).read_bytes() == (root / 'fonts' / name).read_bytes()

    with sync_playwright() as api:
        browser = api.webkit.launch(executable_path=os.getenv('WEBKIT'))
        page = browser.new_page(**api.devices['iPhone 14'])
        errors = []
        page.set_default_timeout(7000)
        page.on('pageerror', lambda exc: errors.append(str(exc)))
        # Playwright's WebKit offline mode blocks file: itself. Abort all network requests.
        def reject(route):
            errors.append(route.request.url[:100])
            route.abort()
        page.route('http{,s}://**/*', reject)
        page.goto(book.as_uri())
        page.evaluate('document.fonts.ready.then(()=>true)')
        assert page.locator('#dateLine').inner_text() != 'לוח התפילה'
        assert not page.locator('#basicDisplay').is_visible()
        page.tap('.displayBtn')
        page.tap('#options nav button')
        page.tap('header nav button')
        page.get_by_role('searchbox').fill('קריאת שמע')
        page.locator('.searchResults a').first.tap()
        page.wait_for_url('**#s7_16')
        page.tap('.displayBtn')
        page.tap('#options [data-skin="night"]')
        page.reload()
        assert page.locator('body').get_attribute('data-skin') == 'night'
        for w, h in [(375, 667), (430, 932), (844, 390)]:
            page.set_viewport_size(dict(width=w, height=h))
            assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        # Some iPhone file viewers render local HTML with scripts disabled.
        preview = browser.new_page(**api.devices['iPhone 14'], java_script_enabled=False)
        preview.set_default_timeout(10000)
        preview.route('http{,s}://**/*', reject)
        preview.goto(book.as_uri())
        assert preview.locator('#todayBox .basic').is_visible()
        assert not preview.locator('.displayBtn').is_visible()
        preview.tap('#basicDisplay summary')
        assert preview.locator('.basicPanel').is_visible()
        preview.tap('label:has([value=large])')
        preview.tap('label:has([value=shofar])')
        preview.tap('#basicSpace')
        preview.tap('#basicNight')
        preview.tap('#basicDisplay summary')
        assert not preview.locator('.basicPanel').is_visible()
        assert preview.evaluate("""()=>{
            const s=getComputedStyle(document.querySelector('main'));
            return parseFloat(s.fontSize)>26 && s.fontFamily.includes('Shofar') &&
                parseFloat(s.lineHeight)>55 && s.backgroundColor==='rgb(32, 41, 60)'
        }""")
        preview.tap('header a[href="#s7_16"]')
        preview.tap('#basicDisplay summary')
        assert preview.locator('#basicNight').is_checked()
        preview.tap('#basicDisplay summary')
        preview.tap('header a[href="#order"]')
        assert preview.locator('#order').is_visible()
        preview.tap('#order nav a')
        assert not preview.locator('#order').is_visible()
        assert not errors, errors
        browser.close()
    print('iPhone project contents and local reader in WebKit OK')
