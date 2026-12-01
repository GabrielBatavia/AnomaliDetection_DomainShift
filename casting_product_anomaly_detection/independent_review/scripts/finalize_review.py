"""Final preservation, deliverable checks, and evidence inventory. Review writes only."""
import csv,json,hashlib,datetime,ast
from pathlib import Path
R=Path(__file__).resolve().parents[1]; P=R.parent
def sha(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda:f.read(1024*1024),b''): h.update(chunk)
    return h.hexdigest()
def dump(path,obj): path.write_text(json.dumps(obj,indent=2,ensure_ascii=False),encoding='utf-8')
before=json.loads((R/'evidence/historical_hashes_before.json').read_text(encoding='utf-8-sig'))
after=[]; changes=[]; missing=[]
for row in before:
    path=P/row['path']
    if not path.is_file(): missing.append(row['path']); continue
    actual=sha(path); after.append(dict(path=row['path'],bytes=path.stat().st_size,sha256=actual))
    if actual.lower()!=row['sha256'].lower(): changes.append(dict(path=row['path'],before=row['sha256'],after=actual))
known={Path(row['path']).as_posix().lower() for row in before}; added=[]
for path in P.rglob('*'):
    rel=path.relative_to(P)
    if rel.parts[0] in ['.venv','independent_review'] or not path.is_file(): continue
    if rel.as_posix().lower() not in known: added.append(rel.as_posix())
audit=json.loads((P/'outputs/audit002/EXP001_ORIGINAL_ARTIFACT_MANIFEST.json').read_text(encoding='utf-8-sig'))
audit_checks=[]
for path,row in audit['artifacts'].items():
    if row.get('exists') and row.get('sha256'):
        pp=P/path; audit_checks.append(dict(path=path,exists=pp.exists(),matches=pp.is_file() and sha(pp).lower()==row['sha256'].lower()))
integrity=dict(checked_files=len(before),checked_bytes=sum(row['bytes'] for row in before),changed_files=changes,missing_files=missing,new_files_outside_review=added,all_historical_files_unchanged=not(changes or missing or added),audit002_preservation_manifest_checks=audit_checks)
dump(R/'evidence/historical_hashes_after.json',after); dump(R/'evidence/historical_integrity_after.json',integrity)
expected=['INDEPENDENT_SCIENTIFIC_REVIEW_ID.md','TECHNICAL_REVIEW_ID.md','METHODOLOGICAL_REVIEW_ID.md','SCIENTIFIC_INSIGHTS_ID.md','RESEARCH_GAP_REVIEW_ID.md','REVIEWER_QUESTIONS_AND_ANSWERS_ID.md','THESIS_READINESS_ASSESSMENT_ID.md','CLAIM_VERIFICATION_MATRIX.csv','FINDINGS_REGISTER.csv']
checks={f:bool((R/'reports'/f).is_file() and (R/'reports'/f).stat().st_size>100) for f in expected}
with (R/'reports/FINDINGS_REGISTER.csv').open(encoding='utf-8-sig') as f: findings=list(csv.DictReader(f))
with (R/'reports/CLAIM_VERIFICATION_MATRIX.csv').open(encoding='utf-8-sig') as f: claims=list(csv.DictReader(f))
source_errors=[]
for row in findings+claims:
    p=P/row['source_path']; n=int(row['source_line'])
    if not p.exists() or not(1<=n<=len(p.read_text(encoding='utf-8-sig').splitlines())): source_errors.append(row['source_path']+':'+str(n))
syntax_errors=[]
for p in list((R/'scripts').glob('*.py'))+list((R/'tests').glob('*.py')):
    try: ast.parse(p.read_text(encoding='utf-8'))
    except Exception as exc: syntax_errors.append({'file':str(p),'error':str(exc)})
fixtures=json.loads((R/'evidence/pipeline_fixture_results.json').read_text())
image_checks=json.loads((R/'evidence/raw_image_verification.json').read_text())
cart=json.loads((R/'evidence/metric_and_integrity_checks.json').read_text())
delivery=dict(required_outputs=checks,findings=len(findings),claims=len(claims),defense_questions=sum(1 for l in (R/'reports/REVIEWER_QUESTIONS_AND_ANSWERS_ID.md').read_text(encoding='utf-8').splitlines() if l and l[0].isdigit() and '. **' in l),source_reference_errors=source_errors,review_script_syntax_errors=syntax_errors,fixture_failures=fixtures['failed_assertions'],raw_image_errors=image_checks['errors'],cartesian_complete=cart['exp003_cartesian_complete'],historical_integrity_pass=integrity['all_historical_files_unchanged'],original_audit_manifest_pass=all(x['matches'] for x in audit_checks))
delivery['pass']=all(checks.values()) and len(findings)==40 and len(claims)>=20 and delivery['defense_questions']>=20 and not source_errors and not syntax_errors and not fixtures['failed_assertions'] and not image_checks['errors'] and cart['exp003_cartesian_complete'] and integrity['all_historical_files_unchanged'] and delivery['original_audit_manifest_pass']
dump(R/'evidence/delivery_verification.json',delivery)
records=[]
for path in sorted(R.rglob('*')):
    if not path.is_file() or path.name in ['REVIEW_EVIDENCE_MANIFEST.json','finalize_review.log'] or 'matplotlib' in path.relative_to(R).parts: continue
    records.append(dict(path=path.relative_to(R).as_posix(),bytes=path.stat().st_size,sha256=sha(path),role=path.relative_to(R).parts[0]))
manifest=dict(review_started_local='2026-11-30 Asia/Taipei',review_completed_local='2026-12-01 Asia/Taipei',manifest_created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),project_root=str(P),review_scope=['EXP001','AUDIT002','EXP002','EXP003'],forbidden_work_executed=False,historical_sources_manifest='evidence/historical_hashes_before.json',historical_integrity='evidence/historical_integrity_after.json',runtime='evidence/analysis_runtime.json',backbone_hash='evidence/pipeline_fixture_results.json',primary_literature_access='literature/source_access_log.json',calculations=[p['path'] for p in records if p['role']=='tables'],figures=[p['path'] for p in records if p['role']=='figures'],scripts=[p['path'] for p in records if p['role'] in ['scripts','tests']],limitations='REVIEW_EXECUTION_LOG.md',self_hash_policy='Manifest excludes itself, the active finalization stdout log, and disposable matplotlib font cache; historical before/after records hash all non-venv historical files',artifacts=records)
dump(R/'REVIEW_EVIDENCE_MANIFEST.json',manifest)
print(json.dumps({'historical_files':len(before),'historical_changes':len(changes),'missing':len(missing),'new_outside_review':len(added),'audit_original_matches':sum(x['matches'] for x in audit_checks),'audit_original_total':len(audit_checks),'delivery':delivery,'manifest_artifacts':len(records)},indent=2))
if not delivery['pass']: raise SystemExit(1)
