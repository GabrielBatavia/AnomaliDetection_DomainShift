"""Harmless Bridge demonstration. Reports software checks only; no research commands."""
import json
import sys
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'bridge'))
from lab_bridge import LabSession
from lab_bridge.__main__ import monitor

with LabSession(agent='codex',title='Lab Bridge integration test (no scientific computation)',is_integration_test=True) as session:
    session.log('Harmless integration check: connected stdout and stderr, process identity, progress, and durable synchronization.')
    session.progress(stage='software_integration_check',processed=1,total=2,unit='checks')
    code=monitor(session.bridge,session.id,[sys.executable,'-c',"import sys; print('Lab connected stdout verified'); print('Lab connected stderr verified', file=sys.stderr)"])
    assert code==0
    session.progress(stage='software_integration_check',processed=2,total=2,unit='checks')
    session.record_metric(name='software_checks_passed',value=2,status='diagnostic')
    result={'session_id':session.id,'exit_code':code,'is_integration_test':True}
captured=session.bridge.request('GET','/api/live/sessions/'+session.id)
assert captured['session']['status']=='completed'
process=captured['processes'][0]
assert process['exit_code']==0 and process['parent_pid'] and process['parent_create_time']
logs=session.bridge.request('GET','/api/live/logs?session_id='+session.id)['logs']
assert any(r['stream']=='stdout' and 'connected stdout verified' in r['message'] for r in logs)
assert any(r['stream']=='stderr' and 'connected stderr verified' in r['message'] for r in logs)
result.update(parent_pid=process['parent_pid'],parent_create_time=process['parent_create_time'],connected_pid=process['pid'],parent_metadata_verified=True,stdout_stderr_verified=True)
(ROOT/'runtime'/'qa'/'integration-demo.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
print(json.dumps(result))
