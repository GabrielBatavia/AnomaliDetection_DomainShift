import json
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'runtime'/'qa'
measurements=[]
with sync_playwright() as p:
    browser=p.chromium.launch(channel='msedge',headless=True)
    page=browser.new_page(viewport={'width':1366,'height':768})
    for width,height in [(1366,768),(1280,720)]:
        page.set_viewport_size({'width':width,'height':height})
        page.goto('http://127.0.0.1:8421/presentations/pres_supervisor_casting_review_01?present=1&slide=0')
        page.wait_for_selector('.present-overlay .slide-canvas')
        for index in range(18):
            page.wait_for_timeout(650 if index!=10 else 1800)
            if index==11:
                page.wait_for_selector('.slide-canvas img')
                page.wait_for_function("Array.from(document.querySelectorAll('.slide-canvas img')).length===2 && Array.from(document.querySelectorAll('.slide-canvas img')).every(i=>i.complete&&i.naturalWidth>0)")
            result=page.locator('.slide-canvas').evaluate('(el)=>({scrollHeight:el.scrollHeight,clientHeight:el.clientHeight,scrollWidth:el.scrollWidth,clientWidth:el.clientWidth,title:el.querySelector("h1").textContent})')
            result.update(width=width,height=height,slide=index+1)
            measurements.append(result)
            if width==1366 and index in [0,3,6,10,11,12,17]:
                page.screenshot(path=str(OUT/f'presentation-slide-{index+1}.png'))
            if index<17:
                page.get_by_role('button',name='Next slide',exact=True).click()
    browser.close()
overflow=[m for m in measurements if m['scrollHeight']>m['clientHeight']+2 or m['scrollWidth']>m['clientWidth']+2]
report={'slides_checked':len(measurements),'overflow':overflow,'measurements':measurements}
(OUT/'presentation-layout.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
print(json.dumps({'slides_checked':len(measurements),'overflow':overflow},indent=2))
if overflow:
    raise SystemExit(1)
