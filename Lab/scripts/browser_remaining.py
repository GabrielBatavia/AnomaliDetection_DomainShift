"""Actual Edge interaction checks for continuation work; fixtures are explicitly software-only."""
import json
import re
import time
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'runtime/qa'
BASE='http://127.0.0.1:8421'
checks=[]
errors=[]
with sync_playwright() as p:
    browser=p.chromium.launch(channel='msedge',headless=True)
    page=browser.new_page(viewport={'width':1366,'height':768})
    page.on('pageerror',lambda error:errors.append(str(error)))
    page.goto(BASE+'/dataset')
    page.wait_for_selector('.gallery img')
    page.get_by_label('Minimum contrast (intensity SD)').fill('30')
    page.get_by_label('Maximum contrast (intensity SD)').fill('60')
    page.wait_for_url('**max_contrast=60')
    expected=page.request.get(BASE+'/api/dataset/images?min_contrast=30&max_contrast=60').json()['total']
    expect(page.locator('main')).to_contain_text(f'{expected:,} matching images')
    checks.append('Contrast range UI matches actual saved intensity standard deviations')
    def post(path,body):
        response=page.request.post(BASE+'/api'+path,headers={'X-Lab-UI':'1'},data=body)
        assert response.ok,response.text()
        return response.json()
    a=post('/pages',{'title':'Software tree fixture A','category':'integration_test'})
    b=post('/pages',{'title':'Software tree fixture B','category':'integration_test'})
    child=post('/pages',{'title':'Software tree fixture child','parent_id':a['id'],'category':'integration_test'})
    grand=post('/pages',{'title':'Software tree fixture grandchild','parent_id':child['id'],'category':'integration_test'})
    page.goto(BASE+'/pages')
    page.wait_for_selector('[data-page-id="'+grand['id']+'"]')
    row=lambda pid:page.locator('[data-page-id="'+pid+'"]')
    assert '32px' in row(grand['id']).get_attribute('style')
    row(b['id']).drag_to(row(a['id']))
    expect(page.locator('main')).to_contain_text('Page order saved')
    ids=page.locator('.page-tree [data-page-id]').evaluate_all('(rows)=>rows.map(r=>r.dataset.pageId)')
    assert ids.index(b['id'])<ids.index(a['id'])<ids.index(child['id'])<ids.index(grand['id'])
    for item in (grand,child,a,b):
        post('/pages/'+item['id']+'/archive',{})
    checks.append('Three-level page tree and native drag/drop persist order, fixtures archived')
    page.goto(BASE+'/experiments')
    page.get_by_role('button',name='Create experiment proposal',exact=True).click()
    proposal='LABTEST'+str(int(time.time())%900000+100000)
    page.get_by_label('Stable experiment ID').fill(proposal)
    page.get_by_label('Proposal title',exact=True).fill('Software-only browser proposal fixture')
    page.get_by_label('Proposal objective',exact=True).fill('Verify workspace metadata without scientific computation.')
    page.get_by_role('button',name='Save proposed protocol',exact=True).click()
    expect(page.locator('main')).to_contain_text('Proposal saved')
    detail=page.locator('details').filter(has=page.locator('summary',has_text=proposal))
    detail.locator('summary').click()
    detail.get_by_role('button',name='Record lifecycle status').click()
    detail.get_by_label('Reported lifecycle state').select_option('archived')
    detail.get_by_label('Lifecycle notes').fill('Software browser check complete; no research is proposed or authorized.')
    detail.get_by_role('button',name='Save human status record').click()
    expect(page.locator('main')).to_contain_text('Human lifecycle record saved')
    checks.append('Proposal form and explicit human metadata transition; software proposal archived')
    page.goto(BASE+'/presentations')
    page.once('dialog',lambda dialog:dialog.accept('Software browser presentation fixture'))
    page.get_by_role('button',name='Create presentation',exact=True).click()
    page.wait_for_url(re.compile(r'.*/presentations/[^/]+$'))
    pid=page.url.rsplit('/',1)[1]
    page.get_by_label('Slide title',exact=True).fill('Software editable slide')
    page.get_by_label('Speaker notes',exact=True).fill('Application test; no supervisor feedback or approval.')
    page.get_by_label('Slide layout',exact=True).select_option('two_column')
    page.get_by_label('Slide text',exact=True).fill('Persistent slide narrative from a software test.')
    page.get_by_label('Scientific slide block',exact=True).select_option('equation')
    page.get_by_role('button',name='Add selected block',exact=True).click()
    expect(page.locator('.slide-canvas .katex')).to_be_visible()
    page.get_by_role('button',name='Add slide',exact=True).click()
    page.get_by_label('Slide title',exact=True).fill('Temporary software slide')
    page.get_by_role('button',name='Delete selected slide',exact=True).click()
    page.get_by_role('button',name='Save presentation',exact=True).click()
    expect(page.locator('main')).to_contain_text('Presentation saved')
    page.reload()
    expect(page.get_by_label('Slide title',exact=True)).to_have_value('Software editable slide')
    assert page.get_by_label('Slide layout',exact=True).input_value()=='two_column'
    page.get_by_role('button',name='Duplicate presentation',exact=True).click()
    page.wait_for_url(lambda u:u.rsplit('/',1)[-1]!=pid)
    copy_id=page.url.rsplit('/',1)[1]
    expect(page.get_by_label('Presentation title',exact=True)).to_have_value('Software browser presentation fixture (copy)')
    checks.append('Presentation narrative/equation/layout/notes, slide deletion, save/reload and duplication')
    page.goto(BASE+'/meetings')
    page.once('dialog',lambda dialog:dialog.accept('Software browser meeting fixture'))
    page.get_by_role('button',name='Create meeting record',exact=True).click()
    page.wait_for_selector('.meeting-editor')
    editor=page.locator('.meeting-editor')
    editor.get_by_label('discussion notes',exact=True).fill('Software application test; no meeting took place.')
    editor.get_by_role('button',name='Add agenda topic').click()
    editor.get_by_label('Agenda topic',exact=True).fill('Review software test evidence')
    editor.get_by_role('button',name='Add action item').click()
    editor.get_by_label('title',exact=True).nth(1).fill('Archive software fixture')
    editor.get_by_label('owner',exact=True).fill('Software QA')
    editor.get_by_label('Meeting status',exact=True).select_option('archived')
    editor.get_by_label('Linked presentation').select_option(pid)
    editor.get_by_role('button',name='Save meeting record').click()
    page.wait_for_timeout(500)
    expect(page.get_by_role('textbox',name='discussion notes',exact=True)).to_have_value('Software application test; no meeting took place.',timeout=15000)
    assert editor.get_by_label('Meeting status',exact=True).input_value()=='archived'
    checks.append('Meeting notes/agenda/actions/presentation link round trip, software record archived')
    page.goto(BASE+'/settings')
    page.get_by_role('button',name='Create complete state bundle',exact=True).click()
    expect(page.locator('main')).to_contain_text('Verified state bundle created',timeout=60000)
    assert page.get_by_role('button',name='Download private bundle').count()>=1
    checks.append('Private checksummed state bundle created from the actual Settings UI')
    browser.close()
report={'passed':checks,'browser_errors':errors,'fixture_presentation_ids':[pid,copy_id],'fixture_proposal_id':proposal,'scientific_execution':False}
(OUT/'browser-remaining.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
print(json.dumps(report,indent=2))
assert not errors,errors
