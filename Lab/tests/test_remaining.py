import hashlib
import json
import sqlite3
import uuid
import zipfile
from pathlib import Path
import pytest
from app.core.config import settings
from app.database.db import DatabaseManager, db_manager
from app.security.auth import ensure_local_tokens
from app.services.backup import create_bundle, restore_bundle, safe_path
from app.services.event_processor import ingest_raw_event, sync_outbox_directory
from lab_bridge import Bridge


def test_proposal_approval_protocol_freeze_and_history(client):
    proposal_id = "LABTEST" + str(uuid.uuid4().int % 900000 + 100000)
    body = {"experiment_id": proposal_id, "title": "Software-only protocol fixture", "evaluation_protocol": "No scientific execution; metadata tests."}
    created = client.post('/api/experiment-proposals', json=body)
    assert created.status_code == 200
    assert created.json()['lifecycle_state'] == 'proposed'
    assert client.post('/api/experiment-proposals', json={**body, 'experiment_id': 'EXP004'}).status_code == 409
    endpoint = '/api/experiment-proposals/' + proposal_id
    assert client.patch(endpoint, json={'title':'edited', 'expected_revision':1}).status_code == 200
    assert client.patch(endpoint, json={'title':'stale', 'expected_revision':1}).status_code == 409
    tokens=ensure_local_tokens()['tokens']
    agent={'Authorization':'Bearer '+tokens['codex']['token']}
    action={'expected_revision':2,'state':'awaiting_approval','notes':'Software metadata test.'}
    assert client.post(endpoint+'/lifecycle',json=action,headers=agent).status_code == 403
    assert client.post(endpoint+'/lifecycle',json=action).status_code == 200
    assert client.post(endpoint+'/lifecycle',json={**action,'expected_revision':3,'state':'authorized'}).status_code == 404
    decision=client.post('/api/decisions',json={'title':'Software-only fixture authorization','category':'research_scope','proposed_statement':'Metadata test; authorize no science.','reason':'Test API gates.','affected_records':[proposal_id]}).json()['decision_id']
    for state in ('under_review','approved'):
        assert client.post('/api/decisions/'+decision+'/action',json={'status':state}).status_code == 200
    assert client.post(endpoint+'/lifecycle',json={**action,'expected_revision':3,'state':'authorized','decision_id':decision}).status_code == 200
    assert client.patch(endpoint,json={'title':'changed after approval','expected_revision':4}).status_code == 409
    assert client.post(endpoint+'/lifecycle',json={**action,'expected_revision':4,'state':'reviewed'}).status_code == 409
    assert client.post(endpoint+'/lifecycle',json={**action,'expected_revision':4,'state':'running'}).status_code == 200
    assert client.post(endpoint+'/lifecycle',json={**action,'expected_revision':5,'state':'execution_completed'}).status_code == 422
    assert client.post(endpoint+'/lifecycle',json={**action,'expected_revision':5,'state':'execution_completed','evidence_refs':['software_fixture_only']}).status_code == 200
    history=client.get(endpoint+'/revisions').json()['revisions']
    assert len(history)==6 and history[0]['lifecycle_state']=='execution_completed'
    assert client.get('/api/experiments/EXP004').json()['is_authorized']==0


def isolated_root():
    root = settings.runtime_dir/'tests'/('bundle-'+uuid.uuid4().hex)
    root.mkdir(parents=True)
    db = DatabaseManager(root/'workspace/database/lab.db')
    db.apply_migrations()
    with db.write() as conn:
        conn.execute("CREATE TABLE bundle_test (value TEXT)")
        conn.execute("INSERT INTO bundle_test VALUES ('original')")
    for directory in ('workspace/attachments','snapshots/test','exports'):
        path=root/directory/'software-test.txt'
        path.parent.mkdir(parents=True,exist_ok=True)
        path.write_text('Application fixture; no scientific data.',encoding='utf-8')
    return root,db


def test_bundle_recovers_database_files_and_validates_before_writes(client):
    root,db=isolated_root()
    backups=root/'backups'
    archive=create_bundle(db,root,backups)
    with zipfile.ZipFile(archive) as z:
        manifest=json.loads(z.read('manifest.json'))
        assert all(hashlib.sha256(z.read(name)).hexdigest()==row['sha256'] for name,row in manifest['files'].items())
        assert 'workspace/database/lab.db' in manifest['files']
    target=root/'workspace/attachments/software-test.txt'
    target.write_text('changed',encoding='utf-8')
    with db.write() as conn:
        conn.execute("UPDATE bundle_test SET value='changed'")
    restored=restore_bundle(archive.name,db,root,backups)
    assert restored['files_restored']==3
    assert (backups/restored['recovery_bundle']).exists()
    assert target.read_text()=='Application fixture; no scientific data.'
    with db.read() as conn:
        assert conn.execute('SELECT value FROM bundle_test').fetchone()[0]=='original'
    invalid=backups/'lab_bundle_damaged.zip'
    with zipfile.ZipFile(archive) as original, zipfile.ZipFile(invalid,'w') as damaged:
        for name in original.namelist():
            damaged.writestr(name, b'damaged' if name.endswith('software-test.txt') else original.read(name))
    with pytest.raises(ValueError,match='digest mismatch'):
        restore_bundle(invalid.name,db,root,backups)
    assert target.read_text()=='Application fixture; no scientific data.'


@pytest.mark.parametrize('path',['../outside','snapshots/../../outside','snapshots/file:stream','C:/outside','/outside','snapshots\\escape','snapshots/bad.'])
def test_bundle_rejects_unsafe_paths(path):
    with pytest.raises(ValueError):
        safe_path(settings.runtime_dir,path)


def test_capacity_deferral_preserves_pending_and_duplicate_ack(client,monkeypatch):
    root=settings.runtime_dir/'tests'/('capacity-'+uuid.uuid4().hex)
    bridge=Bridge(root=root)
    session=uuid.uuid4().hex
    event=bridge.emit(session,'session.started',{'title':'Software capacity fixture','is_integration_test':True},sync=False)
    assert ingest_raw_event(event).status=='accepted'
    monkeypatch.setattr(settings,'event_database_budget_bytes',1)
    assert ingest_raw_event(event).status=='duplicate'
    pending=bridge.emit(session,'session.heartbeat',{},sync=False)
    assert ingest_raw_event(pending).status=='deferred'
    counts=sync_outbox_directory(bridge.outbox,bridge.outbox/'quarantine')
    assert counts['duplicate']==1 and counts['deferred']==1
    assert len(list(bridge.outbox.glob('*.event.json')))==1
    assert not list((bridge.outbox/'quarantine').glob('*'))
    monkeypatch.setenv('LAB_OUTBOX_BUDGET_BYTES','1')
    with pytest.raises(OSError,match='capacity'):
        bridge.emit(session,'session.heartbeat',{},sync=False)
    assert len(list(bridge.outbox.glob('*.event.json')))==1


def test_contrast_filter_reads_saved_statistics(client):
    result=client.get('/api/dataset/images?min_contrast=30&max_contrast=60&page_size=120').json()
    assert result['total']>0 and all(30<=r['std_intensity']<=60 for r in result['items'])


def test_bundle_download_and_restore_are_owner_only(client):
    tokens=ensure_local_tokens()['tokens']
    agent={'Authorization':'Bearer '+tokens['codex']['token']}
    assert client.post('/api/bundles',headers=agent).status_code==403
    assert client.get('/api/bundles/lab_bundle_test.zip',headers=agent).status_code==403
    assert client.post('/api/bundles/lab_bundle_test.zip/restore',headers=agent).status_code==403


def test_nested_editor_links_and_malformed_children(client):
    unsafe={'type':'paragraph','content':[{'type':'link','href':' javascript:alert(1)','content':[{'type':'text','text':'Unsafe link'}]}]}
    assert client.post('/api/pages',json={'title':'Unsafe software fixture','blocks':[unsafe]}).status_code==422
    safe={**unsafe,'content':[{'type':'link','href':'/pages/example','content':[{'type':'text','text':'Internal reference'}]}]}
    assert client.post('/api/pages',json={'title':'Internal reference software fixture','blocks':[safe]}).status_code==200
    assert client.post('/api/pages',json={'title':'Malformed software fixture','blocks':[{'type':'paragraph','children':{}}]}).status_code==422


def test_connected_log_chunks_preserve_lines_and_utf8(client):
    import sys
    from lab_bridge.__main__ import monitor
    root=settings.runtime_dir/'tests'/('stream-'+uuid.uuid4().hex)
    bridge=Bridge(root=root)
    bridge.request=lambda method,path,body=None: ingest_raw_event(body).to_dict()
    sid=uuid.uuid4().hex
    bridge.emit(sid,'session.started',{'title':'Software Unicode stream fixture','is_integration_test':True})
    command="import sys;sys.stdout.reconfigure(encoding='utf-8');sys.stderr.reconfigure(encoding='utf-8');[print('software Unicode café 漢字 line %04d'%i) for i in range(1000)];print('stderr café 漢字',file=sys.stderr)"
    assert monitor(bridge,sid,[sys.executable,'-c',command])==0
    with db_manager.read() as conn:
        rows=conn.execute('SELECT stream,message FROM log_entries WHERE session_id=? ORDER BY id',(sid,)).fetchall()
    stdout=''.join(r['message'] for r in rows if r['stream']=='stdout').replace('\r\n','\n')
    assert stdout==''.join('software Unicode café 漢字 line %04d\n'%i for i in range(1000))
    assert 'stderr café 漢字' in ''.join(r['message'] for r in rows if r['stream']=='stderr')


def test_busy_ack_move_retains_event_for_idempotent_retry(client,monkeypatch):
    root=settings.runtime_dir/'tests'/('busy-spool-'+uuid.uuid4().hex)
    bridge=Bridge(root=root)
    bridge.request=lambda method,path,body=None: ingest_raw_event(body).to_dict()
    bridge.emit(uuid.uuid4().hex,'session.started',{'title':'Software busy-file fixture','is_integration_test':True},sync=False)
    original=Path.replace
    busy=[True]
    def replace(path,target):
        if path.parent==bridge.outbox and busy[0]:
            busy[0]=False
            raise PermissionError('Simulated Windows sharing lock during acknowledgement')
        return original(path,target)
    monkeypatch.setattr(Path,'replace',replace)
    first=bridge.sync()
    assert first['accepted']==1 and first['pending']==1
    second=bridge.sync()
    assert second['duplicate']==1 and second['pending']==0
    assert not list((bridge.outbox/'quarantine').glob('*'))


def test_attachment_roundtrip_extension_and_size_guards(client,monkeypatch):
    content=b'Non-scientific application attachment fixture.\n'
    uploaded=client.post('/api/pages/attachments',files={'file':('software-fixture.txt',content,'text/plain')})
    assert uploaded.status_code==200
    assert client.get(uploaded.json()['url']).content==content
    assert client.post('/api/pages/attachments',files={'file':('unsafe.exe',b'not an executable','application/octet-stream')}).status_code==422
    monkeypatch.setattr(settings,'max_upload_bytes',16)
    assert client.post('/api/pages/attachments',files={'file':('oversize.txt',content,'text/plain')}).status_code==413


def test_process_discovery_does_not_query_unrelated_resource_details(client,monkeypatch):
    from app.monitoring.telemetry import TelemetryCollector
    import psutil
    class Unrelated:
        pid=987654321
        info={'pid':987654321,'name':'unrelated-personal-application.exe','create_time':1.0}
        def create_time(self): return 1.0
        def memory_info(self): raise AssertionError('Unrelated process RAM must not be queried')
        def cpu_percent(self,*args,**kwargs): raise AssertionError('Unrelated process CPU must not be queried')
        def cmdline(self): raise AssertionError('Unrelated command must not be inspected')
    def process_iter(attrs):
        assert 'cpu_percent' not in attrs and 'memory_info' not in attrs
        return [Unrelated()]
    monkeypatch.setattr(psutil,'process_iter',process_iter)
    assert TelemetryCollector().discover_research_processes()==[]


def test_api_reference_is_available_without_external_scripts(client):
    response=client.get('/docs')
    assert response.status_code==200 and 'Lab local API reference' in response.text
    assert '/api/experiment-proposals' in response.text and '/openapi.json' in response.text
    assert '<script' not in response.text and 'cdn.' not in response.text


def test_extended_slides_duplicate_and_frozen_panel(client):
    with db_manager.read() as conn:
        panel=dict(conn.execute('SELECT image_id,condition_id FROM raw_anomaly_map_refs LIMIT 1').fetchone())
        literature=conn.execute('SELECT id FROM literature_entries LIMIT 1').fetchone()[0]
        session=conn.execute('SELECT session_id FROM agent_sessions LIMIT 1').fetchone()[0]
    blocks=[{'type':'anomaly_heatmap','imageId':panel['image_id'],'conditionId':panel['condition_id']}, {'type':'literature_reference','literatureId':literature}, {'type':'session_summary','sessionId':session}, {'type':'equation','latex':'s(x)=1'}, {'type':'research_timeline'}, {'type':'dataset_sample_grid','split':'validation','limit':'2'}]
    deck=client.post('/api/presentations',json={'title':'Software slide types fixture','slides':[{'title':'Frozen stored map','blocks':blocks}]}).json()
    copy=client.post('/api/presentations/'+deck['id']+'/duplicate').json()
    assert copy['id']!=deck['id'] and copy['slides'][0]['id']!=deck['slides'][0]['id']
    snap=client.post('/api/presentations/'+deck['id']+'/snapshots',json={'title':'Software snapshot fixture'}).json()
    frozen=client.get('/api/snapshots/'+snap['id']).json()
    key=panel['image_id']+'|'+panel['condition_id']
    saved=frozen['evidence']['snapshot_panels'][key]
    content=client.get(saved['url'])
    assert content.status_code==200 and hashlib.sha256(content.content).hexdigest()==saved['sha256']
    assert len(frozen['evidence']['snapshot_galleries']['validation||2'])==2
    assert frozen['evidence']['agent_sessions']
