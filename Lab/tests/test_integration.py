import csv
import hashlib
import json
import uuid
from pathlib import Path

import numpy as np
import pytest
from app.core.config import settings
from app.database.db import db_manager, DatabaseManager
from app.security.paths import resolve_relative_in_root, PathSecurityError, canonicalize_path
from app.security.auth import ensure_local_tokens
from app.services.event_processor import ingest_raw_event, sync_outbox_directory
from app.services.migration import run_migration
from lab_bridge import Bridge


def event(kind="session.started", payload=None, session=None, sequence=0, occurred="2026-12-01T06:00:00Z"):
    return dict(schema_version="1.0",event_id=uuid.uuid4().hex,session_id=session or uuid.uuid4().hex,producer_id="test-producer",sequence=sequence,occurred_at=occurred,agent="codex",event_type=kind,payload=payload if payload is not None else {"title":"Non-scientific integration fixture","is_integration_test":True})


@pytest.mark.parametrize("path", ["health","overview","dataset/summary","dataset/images","dataset/similarity","results/exp001","results/exp002","results/exp003","journey","theory","methodology","literature","experiments","review","pages","decisions","presentations","meetings","settings","live/sessions","live/telemetry","evidence","artifacts"])
def test_read_routes(client,path):
    assert client.get('/api/'+path).status_code==200


def test_dataset_matches_source(client):
    with (settings.casting_root/'data/manifests/dataset_manifest.csv').open(encoding='utf-8-sig',newline='') as stream:
        expected=[r for r in csv.DictReader(stream) if r['dataset_collection']=='casting_512x512']
    actual=client.get('/api/dataset/images?page_size=120').json()
    assert actual['total']==len(expected)==1300
    for split,count in [('train',350),('validation',80),('test',870)]:
        assert client.get('/api/dataset/images',params={'split':split}).json()['total']==count
    assert client.get('/api/dataset/images?ground_truth_class=normal').json()['total']==519
    image=actual['items'][0]
    content=client.get(f"/api/dataset/images/{image['image_id']}/file").content
    assert hashlib.sha256(content).hexdigest()==image['sha256']


def test_scientific_metrics_and_condition_rows(client):
    source=json.loads((settings.casting_root/'experiments/001_patchcore_baseline/metrics.json').read_text())
    assert client.get('/api/results/exp001').json()['metrics']==source
    result=client.get('/api/results/exp003').json()
    assert result['unique_condition_count']==15 and result['total_inferences']==13050
    assert sum(c['is_reference'] for c in result['conditions'])==1
    with db_manager.read() as conn:
        for condition in result['conditions']:
            rows=conn.execute('SELECT * FROM exp003_per_image_predictions WHERE condition_id=?',(condition['condition_id'],)).fetchall()
            assert len(rows)==870
            counts={(a,p):sum(r['numeric_label']==a and r['shifted_pred']==p for r in rows) for a in (0,1) for p in (0,1)}
            assert [condition[k] for k in ('tn','fp','fn','tp')]==[counts[0,0],counts[0,1],counts[1,0],counts[1,1]]
            assert all(r['prediction_flipped']==(r['original_pred']!=r['shifted_pred']) for r in rows)
            assert condition['fpr']==pytest.approx(counts[0,1]/89,abs=1e-5)
    review=client.get('/api/review').json()
    assert len(review['findings'])==40 and len(review['claims'])==60
    assert len(review['insights'])==8 and len(review['questions'])==25


def test_npz_identity_shape_and_missing_condition(client):
    with db_manager.read() as conn:
        ref=dict(conn.execute('SELECT * FROM raw_anomaly_map_refs LIMIT 1').fetchone())
    result=client.get('/api/inspector/images/'+ref['image_id'],params={'condition_id':ref['condition_id']}).json()
    stored=result['stored_map']
    with np.load(settings.casting_root/ref['npz_relative_path'],allow_pickle=False) as source:
        assert np.array(stored['raw_patch_shifted']).shape==(32,32)
        assert np.array(stored['smoothed_shifted']).shape==(256,256)
        assert np.allclose(stored['raw_patch_shifted'],source['raw_patch_shifted'],atol=1e-5)
    assert client.get('/api/inspector/images/'+ref['image_id']+'?condition_id=EXP004').status_code==404


def test_page_conflict_restore_hierarchy_and_search(client):
    p=client.post('/api/pages',json={'title':'Integration fixture page','blocks':[{'type':'paragraph','content':'Durable research note fixture'}]}).json()
    assert p['current_revision']==1
    updated=client.patch('/api/pages/'+p['id'],json={'expected_revision':1,'title':'Fixture revision two'}).json()
    assert updated['current_revision']==2
    assert client.patch('/api/pages/'+p['id'],json={'expected_revision':1,'title':'Must not overwrite'}).status_code==409
    restored=client.post('/api/pages/'+p['id']+'/restore',json={'expected_revision':2,'revision_number':1}).json()
    assert restored['current_revision']==3 and restored['title']==p['title']
    assert client.patch('/api/pages/'+p['id'],json={'expected_revision':3,'parent_id':p['id']}).status_code==422
    assert any(r['entity_id']==p['id'] for r in client.get('/api/search?q=Durable').json()['results'])
    assert client.patch('/api/pages/'+p['id'],json={'expected_revision':3,'blocks':[{'type':'scientific','props':{'kind':'metric','experimentId':'EXP001','metricKey':'invented'}}]}).status_code==422
    backup=db_manager.create_backup(label='integration-test')
    restored_db=DatabaseManager(settings.runtime_dir/'tests'/f'restore-{uuid.uuid4().hex}.db')
    restored_db.restore_backup(backup)
    with restored_db.read() as conn:
        assert conn.execute('SELECT title FROM research_pages WHERE id=?',(p['id'],)).fetchone()[0]==p['title']


def test_security_host_origin_tokens_paths_and_agent_approval(client):
    assert client.get('/api/health').headers['cross-origin-resource-policy']=='same-origin'
    assert client.get('/api/health',headers={'host':'evil.example'}).status_code==403
    assert client.post('/api/pages',headers={'origin':'http://localhost:9999'},json={'title':'No'}).status_code==403
    tokens=ensure_local_tokens()['tokens']
    headers={'Authorization':'Bearer '+tokens['codex']['token']}
    assert client.post('/api/decisions/DEC_PENDING_01/action',headers=headers,json={'status':'approved'}).status_code==403
    for root,path in [('casting_active','../../Lab/config/tokens.json'),('lab_root','config/tokens.json'),('lab_root','runtime/bridge.db'),('casting_active','F:\\secret.txt')]:
        assert client.get('/api/artifacts/read',params={'root_id':root,'path':path}).status_code==403
    for path in ['/api/execute','/api/kill','/api/train','/api/experiments/start']:
        assert client.post(path,json={}).status_code in {404,405}
    assert canonicalize_path('D:/SkripsiIndo/casting_product_anomaly_detection')==canonicalize_path(settings.casting_root)


def test_durable_outbox_duplicate_and_late_delivery(client):
    root=settings.runtime_dir/'tests'/uuid.uuid4().hex
    bridge=Bridge(root=root,url='http://127.0.0.1:1')
    sid=uuid.uuid4().hex
    raw=bridge.emit(sid,'session.started',{'title':'Offline non-scientific fixture','is_integration_test':True})
    assert len(list(bridge.outbox.glob('*.event.json')))==1
    counts=sync_outbox_directory(bridge.outbox,bridge.outbox/'quarantine')
    assert counts['accepted']==1
    assert ingest_raw_event(raw).status=='duplicate'
    newer=event('experiment.progress',{'stage':'newer','processed':20,'total':100},sid,5,'2026-12-01T06:05:00Z')
    older=event('experiment.progress',{'stage':'older','processed':10,'total':100},sid,2,'2026-12-01T14:02:00+08:00')
    assert ingest_raw_event(newer).status=='accepted'
    assert ingest_raw_event(older).status=='accepted'
    assert client.get('/api/live/sessions/'+sid).json()['session']['progress_processed']==20
    bad=event('experiment.progress',{'stage':'bad','processed':-1},sid)
    assert ingest_raw_event(bad).status=='rejected'
    (bridge.outbox/'invalid.event.json').write_text('{incomplete',encoding='utf-8')
    (bridge.outbox/'partial.tmp').write_text('{',encoding='utf-8')
    assert sync_outbox_directory(bridge.outbox,bridge.outbox/'quarantine')['quarantined']==1
    assert (bridge.outbox/'partial.tmp').exists()


def test_offline_page_conflict_and_review_preserved_on_refresh(client):
    page=client.post('/api/pages',json={'title':'Conflict integration fixture'}).json()
    raw=event('page.updated',{'page_id':page['id'],'title':'Late update','expected_revision':1,'blocks':[]})
    client.patch('/api/pages/'+page['id'],json={'expected_revision':1,'title':'Researcher version'})
    assert ingest_raw_event(raw).status=='conflict'
    assert client.get('/api/pages/'+page['id']).json()['title']=='Researcher version'
    response=client.post('/api/review/findings/F01/responses',json={'response_text':'Non-scientific test response','proposed_resolution_status':'in_progress'})
    assert response.status_code==200
    run_migration(force_refresh=True)
    assert any(r['response_text']=='Non-scientific test response' for r in client.get('/api/review').json()['responses'])
    assert client.get('/api/pages/'+page['id']).json()['title']=='Researcher version'


def test_snapshot_frozen_after_live_evidence_change_and_pdf(client):
    deck=client.post('/api/presentations',json={'title':'Integration fixture deck','slides':[{'title':'Verified evidence','subtitle':'Non-scientific software fixture','blocks':[{'type':'metric_card','experimentId':'EXP001','metricKey':'auroc','label':'AUROC'},{'type':'image_comparison_block','imageId':'casting_512x512_ok_front_cast_ok_0_5728'}]}]}).json()
    snap=client.post('/api/presentations/'+deck['id']+'/snapshots',json={'title':'Integration fixture snapshot'}).json()
    frozen=client.get('/api/snapshots/'+snap['id']).json()
    assert frozen['slides'][0]['title']=='Verified evidence'
    image=next(iter(frozen['evidence']['snapshot_images'].values()))
    image_bytes=client.get(image['url']).content
    assert hashlib.sha256(image_bytes).hexdigest()==image['sha256']
    changed=client.patch('/api/presentations/'+deck['id'],json={'expected_revision':1,'title':'Updated live title'})
    assert changed.status_code==200
    restored=client.post('/api/presentations/'+deck['id']+'/restore',json={'expected_revision':2,'revision_number':1})
    assert restored.status_code==200 and restored.json()['current_revision']==3
    assert client.get('/api/snapshots/'+snap['id']).json()==frozen
    exported=client.post('/api/presentations/'+deck['id']+'/pdf',params={'snapshot_id':snap['id']},json={})
    assert exported.status_code==200,exported.text
    pdf=client.get(exported.json()['url'])
    from pypdf import PdfReader
    import io
    reader=PdfReader(io.BytesIO(pdf.content))
    assert len(reader.pages)>=1 and 'AUROC' in reader.pages[0].extract_text()


def test_contribution_projection_and_bad_spool_shape(client):
    started=event()
    sid=started['session_id']
    assert ingest_raw_event(started).status=='accepted'
    task=event('task.created',{'task_id':'fixture_task','title':'Software fixture','status':'pending'},sid,1)
    claim=event('claim.proposed',{'claim_id':'TEST_'+uuid.uuid4().hex,'statement':'Non-scientific proposal fixture','evidence':'Software integration test only'},sid,2)
    assert ingest_raw_event(task).status=='accepted'
    assert ingest_raw_event(claim).status=='accepted'
    finding=event('finding.created',{'finding_id':'AG_TEST_'+uuid.uuid4().hex,'title':'Non-scientific proposal fixture','severity':'INFORMATIONAL','evidence':'Application integration fixture only'},sid,3)
    assert ingest_raw_event(finding).status=='accepted'
    projected=client.get('/api/live/sessions/'+sid).json()
    assert projected['tasks'][0]['status']=='pending'
    assert any(c['claim_id']==claim['payload']['claim_id'] for c in client.get('/api/review').json()['proposed_claims'])
    reviewed=client.get('/api/review').json()
    assert len(reviewed['findings'])==40 and any(r['finding_id']==finding['payload']['finding_id'] for r in reviewed['proposed_findings'])
    assert ingest_raw_event([]).status=='rejected'
    duplicate_sequence=event('session.heartbeat',{},sid,1)
    assert ingest_raw_event(duplicate_sequence).status=='rejected'


def test_migration_failure_is_atomic(client):
    directory=settings.runtime_dir/'tests'/uuid.uuid4().hex
    directory.mkdir(parents=True)
    (directory/'001_bad.sql').write_text('CREATE TABLE must_rollback (id INTEGER); INVALID SQL;',encoding='utf-8')
    database=DatabaseManager(directory/'migration.db',directory)
    with pytest.raises(__import__('sqlite3').OperationalError):
        database.apply_migrations()
    with database.read() as conn:
        assert conn.execute("SELECT 1 FROM sqlite_master WHERE name='must_rollback'").fetchone() is None


def test_owner_workflow_and_unauthenticated_write(client):
    from fastapi.testclient import TestClient
    from app.main import app
    unauthenticated=TestClient(app)
    assert unauthenticated.post('/api/pages',json={'title':'Must be denied'}).status_code==403
    proposed=client.post('/api/decisions',json={'title':'Software-only decision fixture','category':'integration_test','proposed_statement':'Verify governance transitions','reason':'Non-scientific test'}).json()
    did=proposed['decision_id']
    assert client.post(f'/api/decisions/{did}/action',json={'status':'approved'}).status_code==409
    assert client.post(f'/api/decisions/{did}/action',json={'status':'under_review'}).status_code==200
    assert client.post(f'/api/decisions/{did}/action',json={'status':'approved','decision_notes':'Software test only'}).status_code==200
    with db_manager.read() as conn:
        exp=conn.execute("SELECT * FROM experiments WHERE experiment_id='EXP004'").fetchone()
    assert exp['is_authorized']==0 and not json.loads(exp['metrics_summary_json'])


def test_theory_revisions_and_candidate_graph(client):
    concept=client.get('/api/theory').json()['concepts'][0]
    updated=client.patch('/api/theory/'+concept['id'],json={'expected_revision':concept['current_revision'],'level1_conceptual':'Software fixture explanation; no scientific conclusion.'})
    assert updated.status_code==200
    assert client.patch('/api/theory/'+concept['id'],json={'expected_revision':concept['current_revision'],'level1_conceptual':'Stale'}).status_code==409
    run_migration(force_refresh=True)
    concepts=client.get('/api/theory').json()['concepts']
    assert len(concepts)>=29
    assert next(c for c in concepts if c['id']==concept['id'])['level1_conceptual'].startswith('Software fixture')
    assert len(client.get('/api/theory/'+concept['id']+'/revisions').json()['revisions'])==2
    graph=client.get('/api/dataset/candidate-graph?min_ssim=0').json()
    assert graph['candidate_edge_count']==772
    assert sum(len(c['edges']) for c in graph['components'])==772


def test_meeting_structured_fields_and_execution_dates(client):
    created=client.post('/api/meetings',json={'title':'Software-only academic fixture','agenda':[{'topic':'Application verification','confirmed':False}]}).json()
    updated=client.patch('/api/meetings/'+created['id'],json={'expected_revision':1,'action_items':[{'title':'Check application export','owner':'','due_date':'','status':'pending'}],'requested_revisions':['Software test only'],'supervisor_feedback':'No supervisor feedback; software fixture.'})
    assert updated.status_code==200 and updated.json()['action_items'][0]['status']=='pending'
    assert len(client.get('/api/meetings/'+created['id']+'/revisions').json()['revisions'])==2
    exp=client.get('/api/experiments/EXP003').json()
    assert exp['executed_at']=='2026-11-30T14:56:56.038051+00:00'
    assert exp['config']['lab_execution_date_source'].endswith('experiment_log.md')


def test_page_reorder_conflicts_and_revision_history(client):
    page=client.post('/api/pages',json={'title':'Reorder software fixture'}).json()
    endpoint='/api/pages/reorder'
    assert client.post(endpoint,json={'items':[{'id':page['id'],'expected_revision':1,'parent_id':None,'sort_order':10}]}).status_code==200
    assert client.post(endpoint,json={'items':[{'id':page['id'],'expected_revision':1,'parent_id':None,'sort_order':20}]}).status_code==409
    assert len(client.get('/api/pages/'+page['id']+'/revisions').json()['revisions'])==2


def test_live_metric_single_class_is_rejected(client):
    started=event()
    assert ingest_raw_event(started).status=='accepted'
    invalid=event('metric.recorded',{'name':'auroc','value':.9,'class_counts':{'normal':10}},started['session_id'],1)
    assert ingest_raw_event(invalid).status=='rejected'
    valid=event('metric.recorded',{'name':'auroc','value':.9,'class_counts':{'normal':10,'defective':3},'sample_count':13},started['session_id'],2)
    assert ingest_raw_event(valid).status=='accepted'


def test_native_watcher_on_lab_owned_fixture(client):
    import time
    from watchdog.observers import Observer
    from app.monitoring.file_watcher import _ResearchReadOnlyWatchHandler
    path=settings.lab_root/'docs'/('watcher_software_fixture_'+uuid.uuid4().hex+'.txt')
    handler=_ResearchReadOnlyWatchHandler('lab_root',settings.lab_root,debounce_sec=.05)
    observer=Observer()
    observer.schedule(handler,str(path.parent),recursive=False)
    observer.start()
    try:
        path.write_text('Non-scientific application watcher fixture.',encoding='utf-8')
        rel=path.relative_to(settings.lab_root).as_posix()
        row=None
        for _ in range(40):
            with db_manager.read() as conn:
                row=conn.execute('SELECT * FROM artifacts WHERE root_id=? AND relative_path=?',('lab_root',rel)).fetchone()
            if row:
                break
            time.sleep(.05)
        assert row is not None and row['state']=='discovered'
        assert path.read_text(encoding='utf-8')=='Non-scientific application watcher fixture.'
    finally:
        observer.stop()
        observer.join(timeout=2)
        if handler._timer:
            handler._timer.cancel()
        path.unlink(missing_ok=True)


def test_incomplete_source_read_cannot_replace_valid_cache(client,monkeypatch):
    from app.services import migration
    original=migration.safe_read_csv
    def truncated(root,path,*args,**kwargs):
        rows,error=original(root,path,*args,**kwargs)
        if path.endswith('per_image_predictions.csv'):
            return rows[:-1],error
        return rows,error
    monkeypatch.setattr(migration,'safe_read_csv',truncated)
    with pytest.raises(ValueError,match='Cartesian coverage'):
        migration.run_migration(force_refresh=True)
    with db_manager.read() as conn:
        assert conn.execute('SELECT COUNT(*) FROM exp003_per_image_predictions').fetchone()[0]==13050
