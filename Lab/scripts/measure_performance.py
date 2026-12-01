import json
import statistics
import time
import urllib.request
from pathlib import Path
import psutil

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
report={'measured_at_utc':__import__('datetime').datetime.now(__import__('datetime').timezone.utc).isoformat(),'conditions':'Local Edge browser checks finished; backend telemetry enabled; 5 warm reads per endpoint and 10 one-second backend process samples. CPU uses psutil one-core=100% convention. Not an experiment benchmark.','endpoint_timings':timings,'backend_process_samples':samples,'median_cpu_percent_one_core_scale':statistics.median(s['cpu_percent_one_core_scale'] for s in samples),'max_rss_bytes':max(s['rss_bytes'] for s in samples),'db_bytes':read('/api/health')['db_size_bytes']}
(OUT/'performance.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
print(json.dumps(report,indent=2))
