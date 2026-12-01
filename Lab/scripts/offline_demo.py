import json
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'bridge'))
from lab_bridge import LabSession

session=LabSession(agent='codex',title='Offline recovery integration test (software only)',is_integration_test=True)
session.start()
session.log('Persisted while the Lab backend was stopped; no scientific task executed.')
session.finish('Offline producer completed; awaiting synchronization')
files=list(session.bridge.outbox.glob('*.event.json'))
result={'session_id':session.id,'pending_after_offline_production':len(files),'is_integration_test':True}
(ROOT/'runtime'/'qa'/'offline-demo.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
print(json.dumps(result))
