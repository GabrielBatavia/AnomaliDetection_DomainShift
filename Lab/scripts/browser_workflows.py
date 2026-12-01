"""Interactive browser checks using clearly identified software fixture pages, archived afterward."""
import json
import re
import time
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'runtime'/'qa'
OUT.mkdir(parents=True,exist_ok=True)
BASE='http://127.0.0.1:8421'
checks=[]
errors=[]
with sync_playwright() as p:
    browser=p.chromium.launch(channel='msedge',headless=True)
    page=browser.new_page(viewport={'width':1366,'height':768})
    page.on('pageerror',lambda error:errors.append(str(error)))
    page.goto(BASE+'/pages')
    page.wait_for_selector('main h1')
    page.once('dialog',lambda dialog:dialog.accept('Software integration fixture (browser only)'))
    page.get_by_role('button',name='Create page',exact=True).click()
    page.wait_for_url(re.compile(r'.*/pages/[^/]+$'))
    page.wait_for_selector('.bn-editor')
    pid=page.url.rsplit('/',1)[1]
    page.get_by_label('Page title',exact=True).fill('Browser autosave fixture')
    page.locator('.bn-editor').click()
    page.keyboard.type('A non-scientific browser persistence check.')
    page.keyboard.press('Control+End')
    page.keyboard.press('Enter')
    page.keyboard.type('/scientific metric')
    page.get_by_text('Scientific metric',exact=True).click()
    page.wait_for_selector('.scientific-editor-block')
    expect(page.locator('.save-status')).to_contain_text('Saved locally')
    page.wait_for_timeout(1000)
    response=page.request.get(BASE+'/api/pages/'+pid).json()
    assert response['title']=='Browser autosave fixture',response
    assert 'browser persistence' in json.dumps(response['blocks'])
    revision=response['current_revision']
    page.reload()
    page.wait_for_selector('.bn-editor')
    assert 'browser persistence' in page.locator('.bn-editor').inner_text()
    checks.append('Page creation, BlockNote typing, autosave and reload persistence')
    expect(page.locator('.scientific-editor-block')).to_contain_text('Source: EXP001, auroc',timeout=20000)
    checks.append('Slash-menu scientific metric resolves a protected experiment reference')
    page.get_by_role('button',name='Revision history',exact=True).click()
    page.wait_for_selector('.revision-list')
    assert 'researcher' in page.locator('.revision-list').inner_text()
    checks.append('Revision history with contributor attribution')
    page.get_by_role('button',name='Close history',exact=True).click()
    update=page.request.patch(BASE+'/api/pages/'+pid,headers={'X-Lab-UI':'1'},data={'expected_revision':revision,'title':'Concurrent server fixture'})
    assert update.status==200,update.text()
    page.get_by_label('Page title',exact=True).fill('Concurrent local fixture')
    page.wait_for_selector('text=Concurrent edit detected.')
    assert page.get_by_label('Page title',exact=True).input_value()=='Concurrent local fixture'
    page.get_by_role('button',name='Preserve mine as a new page',exact=True).click()
    page.wait_for_url(lambda u:u.rsplit('/',1)[-1]!=pid)
    copy_id=page.url.rsplit('/',1)[1]
    page.wait_for_selector('.bn-editor')
    assert page.request.get(BASE+'/api/pages/'+pid).json()['title']=='Concurrent server fixture'
    checks.append('Conflict banner preserves both versions; local copy is saved separately')
    for target in [pid,copy_id]:
        existing=page.request.get(BASE+'/api/pages/'+target).json()
        assert page.request.patch(BASE+'/api/pages/'+target,headers={'X-Lab-UI':'1'},data={'expected_revision':existing['current_revision'],'category':'integration_test'}).status==200
        assert page.request.post(BASE+'/api/pages/'+target+'/archive',headers={'X-Lab-UI':'1'}).status==200
    demo=json.loads((OUT/'integration-demo.json').read_text())
    page.goto(BASE+'/sessions?session='+demo['session_id'])
    page.wait_for_selector('.terminal')
    page.wait_for_timeout(1500)
    page.get_by_label('Search logs',exact=True).fill('connected stdout verified')
    page.wait_for_timeout(1500)
    log=page.request.get(BASE+'/api/live/logs',params={'session_id':demo['session_id'],'q':'connected stdout verified'}).json()
    assert len(log['logs'])==1
    page.get_by_role('button',name='Pause auto-scroll').click()
    assert page.get_by_role('button',name='Resume auto-scroll').count()==1
    page.screenshot(path=str(OUT/'connected-logs.png'))
    checks.append('Connected session selection, terminal rendering, search and auto-scroll toggle')
    page.goto(BASE+'/dataset')
    page.wait_for_selector('.gallery img')
    page.get_by_label('split',exact=True).select_option('validation')
    expect(page.locator('main')).to_contain_text('80 matching images')
    page.locator('.gallery input[type=checkbox]').nth(0).check()
    page.locator('.gallery input[type=checkbox]').nth(1).check()
    assert page.locator('.comparison img').count()==2
    checks.append('Dataset split filter and synchronized two-image selection')
    browser.close()
report={'passed':checks,'browser_errors':errors,'fixtures_archived':True}
(OUT/'browser-workflows.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
print(json.dumps(report,indent=2))
if errors:
    raise SystemExit(1)
