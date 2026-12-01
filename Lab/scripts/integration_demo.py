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
(ROOT/'runtime'/'qa'/'integration-demo.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
print(json.dumps(result))
