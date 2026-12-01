"""Read-only UI and presentation navigation checks. Never runs scientific code."""
import json
import sys
import time
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'runtime' / 'qa'
OUT.mkdir(parents=True, exist_ok=True)
url = sys.argv[1] if len(sys.argv)>1 else 'http://127.0.0.1:8421'
routes = ['/', '/journey', '/dataset', '/theory', '/methodology', '/literature', '/experiments', '/results', '/inspector?image=casting_512x512_ok_front_cast_ok_0_5728&condition=brightness_0.60', '/review', '/pages/page_working_thesis_brief', '/live', '/sessions', '/logs', '/resources', '/presentations/pres_supervisor_casting_review_01', '/meetings', '/decisions', '/archives', '/settings']
errors=[]
checks=[]
with sync_playwright() as p:
    browser=p.chromium.launch(channel='msedge', headless=True)
    page=browser.new_page(viewport={'width':1366,'height':768})
    page.on('pageerror', lambda e: errors.append(str(e)))
    page.on('console', lambda m: errors.append(m.text) if m.type=='error' else None)
    for route in routes:
        started=time.perf_counter()
        response=page.goto(url+route)
        page.wait_for_selector('main h1', timeout=30000)
        page.wait_for_timeout(1200 if route not in ['/results','/pages/page_working_thesis_brief'] else 3500)
        text=page.locator('main').inner_text()
        assert 'Could not load this view' not in text, (route,text[:600])
        assert response.status==200
        checks.append({'route':route,'navigation_ms':round((time.perf_counter()-started)*1000),'title':page.title()})
        print('PASS',route,flush=True)
        if route in ['/', '/dataset', '/results', '/pages/page_working_thesis_brief','/live','/presentations/pres_supervisor_casting_review_01']:
            page.screenshot(path=str(OUT/('screen-'+route.strip('/').split('/')[0]+'.png')),full_page=False)
    for width,height in [(1280,720),(1920,1080),(390,844)]:
        page.set_viewport_size({'width':width,'height':height})
        page.goto(url+'/dataset')
        page.wait_for_selector('.gallery img')
        page.wait_for_timeout(500)
        assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth'), width
        page.screenshot(path=str(OUT/f'dataset-{width}.png'))
    page.set_viewport_size({'width':1366,'height':768})
    page.goto(url+'/pages/page_working_thesis_brief')
    page.wait_for_selector('.bn-editor',timeout=30000)
    expect(page.locator('.bn-editor')).to_contain_text('EXP001',timeout=30000)
    page.goto(url+'/presentations/pres_supervisor_casting_review_01')
    page.get_by_role('button',name='Present',exact=True).click()
    page.keyboard.press('ArrowRight')
    assert 'Slide 2 of' in page.locator('.present-overlay').inner_text()
    page.get_by_role('link',name='Drill into results').click()
    page.get_by_role('link',name='Return to presentation at the saved slide').click()
    page.wait_for_selector('.present-overlay')
    assert 'Slide 2 of' in page.locator('.present-overlay').inner_text()
    page.keyboard.press('Escape')
    page.goto(url+'/dataset')
    page.wait_for_selector('main h1')
    page.keyboard.press('Control+k')
    page.get_by_role('dialog').get_by_role('textbox').fill('PatchCore')
    page.wait_for_selector('.search-results button')
    checks.append({'interaction':'global search and presentation drill-down return','status':'passed'})
    browser.close()
report={'checks':checks,'browser_errors':errors}
(OUT/'browser-report.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
print(json.dumps(report,indent=2))
if errors:
    raise SystemExit(1)
