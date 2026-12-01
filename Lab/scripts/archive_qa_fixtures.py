"""Remove only the exact software demo decks; archive their pages and meetings."""
import json
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'backend'),str(ROOT/'bridge')]
from app.database.db import db_manager
from lab_bridge import Bridge

bridge=Bridge(agent='codex')
report={'archived_pages':[],'archived_meetings':[],'removed_software_decks':[]}
page_titles={'Software integration fixture (browser only)','Browser autosave fixture','Concurrent server fixture','Concurrent local fixture','Concurrent local fixture (copy)'}
for page in bridge.request('GET','/api/pages')['pages']:
    if page['title'] in page_titles:
        bridge.request('POST','/api/pages/'+page['id']+'/archive',{})
        report['archived_pages'].append(page['id'])
for meeting in bridge.request('GET','/api/meetings')['meetings']:
    if meeting['title']=='Software browser meeting fixture' and meeting['status']!='archived':
        bridge.request('PATCH','/api/meetings/'+meeting['id'],{'expected_revision':meeting['current_revision'],'status':'archived','discussion_notes':'Software fixture only; no meeting took place.'})
        report['archived_meetings'].append(meeting['id'])
backup=db_manager.create_backup(label='before-software-fixture-cleanup')
report['recovery_database']=backup.name
with db_manager.write() as conn:
    for row in conn.execute("SELECT id,title FROM presentations WHERE title IN ('Software browser presentation fixture','Software browser presentation fixture (copy)')").fetchall():
        if row['id']=='pres_supervisor_casting_review_01' or conn.execute('SELECT 1 FROM snapshots WHERE presentation_id=?',(row['id'],)).fetchone():
            continue
        slides=conn.execute('SELECT title FROM slides WHERE presentation_id=?',(row['id'],)).fetchall()
        if all(s['title'] in {'Software editable slide','Software browser presentation fixture','Temporary software slide'} for s in slides):
            conn.execute('DELETE FROM search_index WHERE entity_type=? AND entity_id=?',('presentation',row['id']))
            conn.execute('DELETE FROM presentations WHERE id=?',(row['id'],))
            report['removed_software_decks'].append(row['id'])
(ROOT/'runtime/qa/fixture-cleanup.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
print(json.dumps(report,indent=2))
