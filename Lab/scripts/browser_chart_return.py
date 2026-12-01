import json
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'runtime'/'qa'
BASE='http://127.0.0.1:8421'
with sync_playwright() as p:
    browser=p.chromium.launch(channel='msedge',headless=True)
    page=browser.new_page(viewport={'width':1366,'height':768})
    page.goto(BASE+'/presentations/pres_supervisor_casting_review_01?present=1&slide=10')
    page.wait_for_selector('.slide-content .js-plotly-plot .nsewdrag')
    page.locator('.slide-content .toolbar select').nth(0).select_option('contrast')
    page.locator('.slide-content .toolbar select').nth(1).select_option('fpr')
    page.wait_for_timeout(600)
    box=page.locator('.slide-content .nsewdrag').bounding_box()
    page.mouse.move(box['x']+box['width']*.25,box['y']+box['height']*.25)
    page.mouse.down()
    page.mouse.move(box['x']+box['width']*.75,box['y']+box['height']*.75,steps=12)
    page.mouse.up()
    page.wait_for_timeout(500)
    before=page.locator('.slide-content .js-plotly-plot').evaluate('(el)=>({x:el.layout.xaxis.range,y:el.layout.yaxis.range})')
    page.get_by_role('link',name='Drill into results').click()
    page.wait_for_selector('.toolbar select')
    page.locator('main .toolbar select').nth(0).select_option('brightness')
    page.locator('main .toolbar select').nth(1).select_option('auroc')
    page.get_by_role('link',name='Return to presentation at the saved slide').click()
    page.wait_for_selector('.slide-content .js-plotly-plot .nsewdrag')
    page.wait_for_timeout(600)
    after=page.locator('.slide-content .js-plotly-plot').evaluate('(el)=>({x:el.layout.xaxis.range,y:el.layout.yaxis.range})')
    assert page.locator('.slide-content .toolbar select').nth(0).input_value()=='contrast'
    assert page.locator('.slide-content .toolbar select').nth(1).input_value()=='fpr'
    assert before==after,(before,after)
    page.screenshot(path=str(OUT/'presentation-return-state.png'))
    browser.close()
report={'family_restored':'contrast','metric_restored':'fpr','zoom_before':before,'zoom_after':after,'passed':True}
(OUT/'chart-return-state.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
print(json.dumps(report,indent=2))
