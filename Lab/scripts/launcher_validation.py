"""Software-only launcher fault injection on Lab's owned loopback port."""
import json
import socket
import subprocess
import time
import urllib.request
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
command=['powershell.exe','-NoProfile','-ExecutionPolicy','Bypass','-File',str(ROOT/'scripts/launcher.ps1')]
def launch(*args):
    # Start-Process descendants can retain a pipe handle on Windows; files let
    # the launcher exit independently of the background service's lifetime.
    stdout=ROOT/'runtime/qa/launcher-call.stdout.log'
    stderr=ROOT/'runtime/qa/launcher-call.stderr.log'
    with stdout.open('w',encoding='utf-8') as out, stderr.open('w',encoding='utf-8') as err:
        result=subprocess.run(command+list(args),cwd=ROOT,text=True,stdout=out,stderr=err,timeout=60)
    result.stdout=stdout.read_text(encoding='utf-8',errors='replace')
    result.stderr=stderr.read_text(encoding='utf-8',errors='replace')
    return result
assert launch('-Stop').returncode==0
with socket.socket() as fixture:
    fixture.bind(('127.0.0.1',8421))
    fixture.listen(1)
    refused=launch('-NoBrowser')
    assert refused.returncode!=0 and 'occupied by another service' in refused.stderr,refused
started=time.perf_counter()
ready=launch('-NoBrowser')
assert ready.returncode==0,ready.stderr
elapsed=round((time.perf_counter()-started)*1000)
opener=urllib.request.build_opener(urllib.request.ProxyHandler({}))
with opener.open('http://127.0.0.1:8421/api/health') as response:
    first=json.load(response)
assert launch('-NoBrowser').returncode==0
with opener.open('http://127.0.0.1:8421/api/health') as response:
    second=json.load(response)
assert first['server_pid']==second['server_pid']
report={'occupied_port_rejected':True,'unrelated_listener_not_stopped':True,'owned_stop_passed':True,'ready_pid_reused':True,'cold_launch_including_powershell_wmi_readiness_ms':elapsed,'server_pid':first['server_pid']}
(ROOT/'runtime/qa/startup-performance.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
print(json.dumps(report,indent=2))
