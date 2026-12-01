import json
import statistics
import time
import urllib.request
from pathlib import Path
import psutil
import sys
import http.cookiejar
from playwright.sync_api import sync_playwright

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'runtime'/'qa'
BASE='http://127.0.0.1:8421'
opener=urllib.request.build_opener(urllib.request.ProxyHandler({}))
def read(path):
    with opener.open(BASE+path,timeout=10) as response:
        return json.load(response)
health=read('/api/health')
process=psutil.Process(health['server_pid'])
timings={}
for path in ['/api/overview','/api/dataset/images?page_size=24','/api/search?q=PatchCore','/api/results/exp003','/api/live/telemetry']:
    elapsed=[]
    for _ in range(5):
        started=time.perf_counter()
        read(path)
        elapsed.append((time.perf_counter()-started)*1000)
    timings[path]={'median_ms':round(statistics.median(elapsed),2),'max_ms':round(max(elapsed),2),'requests':len(elapsed)}
process.cpu_percent()
samples=[]
for _ in range(10):
    time.sleep(1)
    samples.append({'cpu_percent_one_core_scale':process.cpu_percent(),'rss_bytes':process.memory_info().rss})
report={'measured_at_utc':__import__('datetime').datetime.now(__import__('datetime').timezone.utc).isoformat(),'conditions':'Backend telemetry enabled; 5 warm reads per endpoint and 10 one-second backend process samples. Separate local browser QA or source hash checks may be active; these are development-machine observations, not an isolated idle benchmark. CPU uses psutil one-core=100% convention. No scientific computation.','endpoint_timings':timings,'backend_process_samples':samples,'median_cpu_percent_one_core_scale':statistics.median(s['cpu_percent_one_core_scale'] for s in samples),'max_rss_bytes':max(s['rss_bytes'] for s in samples),'db_bytes':read('/api/health')['db_size_bytes']}
with sync_playwright() as p:
    browser=p.chromium.launch(channel='msedge',headless=True)
    page=browser.new_page(viewport={'width':1366,'height':768})
    initial=[]
    for path,selector in [('/', '.overview-evidence'),('/dataset','.gallery img'),('/results','.js-plotly-plot'),('/live','.resource-grid')]:
        start=time.perf_counter()
        page.goto(BASE+path)
        page.wait_for_selector(selector,timeout=30000)
        initial.append({'route':path,'ready_selector':selector,'navigation_to_content_ms':round((time.perf_counter()-start)*1000,2)})
    report['actual_browser_content_ready']=initial
    observed=[]
    for _ in range(4):
        latest=read('/api/live/telemetry')['telemetry']['recorded_at']
        start=time.perf_counter()
        while read('/api/live/telemetry')['telemetry']['recorded_at']==latest:
            time.sleep(.1)
        observed.append(round((time.perf_counter()-start)*1000,2))
    report['telemetry_new_sample_wait_ms']=observed
    browser.close()
sys.path.insert(0,str(ROOT/'bridge'))
from lab_bridge import LabSession
from lab_bridge.__main__ import monitor
before=read('/api/health')['db_size_bytes']
with LabSession(agent='codex',title='Software performance fixture: actual 1000-line stdout capture (no science)',is_integration_test=True) as session:
    start=time.perf_counter()
    code=monitor(session.bridge,session.id,[sys.executable,'-c',"for i in range(1000): print('software log verification line %04d '%i + 'x'*120)"])
    elapsed=round((time.perf_counter()-start)*1000,2)
    assert code==0
    start=time.perf_counter()
    with opener.open(BASE+'/api/live/logs/export?session_id='+session.id,timeout=30) as response:
        exported=response.read()
    export_ms=round((time.perf_counter()-start)*1000,2)
    assert exported.count(b'software log verification line')==1000
    start=time.perf_counter()
    logs=read('/api/live/logs?session_id='+session.id+'&q=line%200999')
    filter_ms=round((time.perf_counter()-start)*1000,2)
    assert len(logs['logs'])==1
report['connected_log_measurement']={'session_id':session.id,'stdout_lines':1000,'wrapper_and_ingestion_ms':elapsed,'export_bytes':len(exported),'export_ms':export_ms,'filtered_query_ms':filter_ms,'db_growth_bytes_including_telemetry':read('/api/health')['db_size_bytes']-before}
ui=urllib.request.build_opener(urllib.request.ProxyHandler({}),urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
ui.open(BASE+'/api/ui-session').close()
started=time.perf_counter()
req=urllib.request.Request(BASE+'/api/presentations/pres_supervisor_casting_review_01/snapshots',data=json.dumps({'title':'Software performance measurement snapshot'}).encode(),headers={'Content-Type':'application/json','X-Lab-UI':'1'})
with ui.open(req,timeout=60) as response:
    frozen=json.load(response)
report['snapshot_generation']={'elapsed_ms':round((time.perf_counter()-started)*1000,2),'snapshot_id':frozen['id'],'slides':18}
(OUT/'performance.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
print(json.dumps(report,indent=2))
