import http.cookiejar
import json
import urllib.request
from pathlib import Path
from pypdf import PdfReader
import io

ROOT=Path(__file__).resolve().parents[1]
BASE='http://127.0.0.1:8421'
opener=urllib.request.build_opener(urllib.request.ProxyHandler({}),urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
def request(path,body=None):
    req=urllib.request.Request(BASE+'/api'+path,data=json.dumps(body).encode() if body is not None else None,headers={'Content-Type':'application/json','X-Lab-UI':'1'})
    with opener.open(req,timeout=60) as response:
        return json.load(response)
request('/ui-session')
pid='pres_supervisor_casting_review_01'
deck=request('/presentations/'+pid)
snapshot=request('/presentations/'+pid+'/snapshots',{'title':'Software validation snapshot (draft briefing; not supervisor approval)'})
frozen=request('/snapshots/'+snapshot['id'])
exported=request('/presentations/'+pid+'/pdf?snapshot_id='+snapshot['id'],{})
with opener.open(BASE+exported['url'],timeout=60) as response:
    raw=response.read()
reader=PdfReader(io.BytesIO(raw))
text='\n'.join(page.extract_text() for page in reader.pages)
missing=[s['title'] for s in deck['slides'] if s['title'] not in text]
report={'snapshot_id':snapshot['id'],'slide_count':len(deck['slides']),'pdf_page_count':len(reader.pages),'pdf_bytes':len(raw),'pdf_url':exported['url'],'missing_slide_titles':missing,'frozen_image_copies':len(frozen['evidence']['snapshot_images']),'frozen_map_panels':sum('filename' in v for v in frozen['evidence'].get('snapshot_panels',{}).values()),'frozen_experiment_count':len(frozen['evidence']['experiments'])}
(ROOT/'runtime'/'qa'/'academic-report.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
print(json.dumps(report,indent=2))
assert not missing,missing
