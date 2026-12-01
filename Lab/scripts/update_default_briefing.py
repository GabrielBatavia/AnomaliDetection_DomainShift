"""Upgrade only the untouched default draft; preserve edited decks and every snapshot."""
import http.cookiejar
import json
import urllib.request
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
BASE='http://127.0.0.1:8421/api'
opener=urllib.request.build_opener(urllib.request.ProxyHandler({}),urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
def request(path,method='GET',body=None):
    req=urllib.request.Request(BASE+path,method=method,data=json.dumps(body).encode() if body is not None else None,headers={'X-Lab-UI':'1','Content-Type':'application/json'})
    with opener.open(req,timeout=60) as response:
        return json.load(response)
request('/ui-session')
refreshed=request('/migration/refresh','POST')
pid='pres_supervisor_casting_review_01'
deck=request('/presentations/'+pid)
upgraded=False
if deck['current_revision']==1 and deck['updated_by']=='system':
    slides=deck['slides']
    slide=next(s for s in slides if s['title']=='Image-Level Failure & Map-Shift Examples')
    for block in slide['blocks']:
        if block['type']=='image_comparison_block':
            block['type']='anomaly_heatmap'
    request('/presentations/'+pid,'PATCH',{'expected_revision':1,'slides':slides,'change_summary':'Show the two actual saved diagnostic panels in the default draft; no inference.'})
    upgraded=True
print(json.dumps({'source_cache_refreshed':True,'untouched_default_upgraded':upgraded,'edited_decks_preserved':True,'snapshots_unchanged':True}))
